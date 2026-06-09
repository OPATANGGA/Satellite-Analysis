"""แอปพลิเคชันหลัก (FastAPI) ของระบบวิเคราะห์ข้อมูลเมฆจากดาวเทียม.

เส้นทาง API
- GET /api/health           ตรวจสอบสถานะระบบ
- GET /api/analysis         ดึงภาพ IR ล่าสุดและวิเคราะห์เมฆ
- GET /api/image            ภาพ IR ที่ลงสีแล้ว (PNG)
- GET /                     หน้าเว็บแสดงผล (Responsive)
"""

from __future__ import annotations

import logging
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from . import __version__
from .analysis.cloud_analysis import analyze_grid
from .config import settings
from .models import AnalysisResponse, HealthResponse
from .providers import get_provider
from .providers.base import SatelliteScene
from .providers.sample import SampleProvider
from .rendering import render_ir_png

logger = logging.getLogger("satellite.analysis")
logging.basicConfig(level=logging.INFO)

app = FastAPI(
    title="ระบบวิเคราะห์ข้อมูลเมฆจากดาวเทียม",
    description="วิเคราะห์ภาพถ่ายดาวเทียมอินฟราเรด (IR) เพื่อจำแนกประเภทเมฆ "
    "ประมาณความสูงยอดเมฆ (ฟุต) และอุณหภูมิยอดเมฆ (°C)",
    version=__version__,
)

# อนุญาต CORS เพื่อให้ frontend เรียกใช้งานได้สะดวก
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET"],
    allow_headers=["*"],
)

# แคชภาพล่าสุดในหน่วยความจำ (ต่อแหล่งข้อมูล) เพื่อไม่ต้องดึงซ้ำตอนขอภาพ
_SCENE_CACHE: dict[str, SatelliteScene] = {}


async def _load_scene(provider_name: str) -> SatelliteScene:
    """ดึงภาพ IR ล่าสุดจากแหล่งข้อมูล พร้อมระบบ fallback เป็นข้อมูลตัวอย่าง."""
    provider = get_provider(provider_name)
    try:
        scene = await provider.fetch_latest(settings.grid_size)
    except Exception as exc:  # noqa: BLE001 - จับทุกข้อผิดพลาดเพื่อ fallback
        if not settings.fallback_to_sample:
            raise HTTPException(
                status_code=502,
                detail=f"เชื่อมต่อแหล่งข้อมูล {provider_name} ไม่สำเร็จ: {exc}",
            ) from exc
        # บันทึกเฉพาะชนิดข้อผิดพลาด ไม่บันทึกข้อมูลภายในเพื่อความปลอดภัย
        logger.warning(
            "ดึงข้อมูลจาก %s ไม่สำเร็จ (%s) สลับไปใช้ข้อมูลตัวอย่าง",
            provider_name,
            type(exc).__name__,
        )
        scene = await SampleProvider().fetch_latest(settings.grid_size)

    _SCENE_CACHE[provider_name] = scene
    return scene


@app.get("/api/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    """ตรวจสอบสถานะระบบ."""
    return HealthResponse(
        status="ok",
        version=__version__,
        default_provider=settings.default_provider,
    )


@app.get("/api/analysis", response_model=AnalysisResponse)
async def analysis(
    provider: str = Query(
        default=None,
        description="แหล่งข้อมูล: jma | noaa | sample",
    ),
    surface_temp_c: float = Query(
        default=None,
        description="อุณหภูมิพื้นผิวอ้างอิงสำหรับคำนวณความสูงยอดเมฆ (°C)",
    ),
) -> AnalysisResponse:
    """ดึงภาพ IR ล่าสุด วิเคราะห์เมฆ และคืนผลลัพธ์ทั้งหมด."""
    provider_name = (provider or settings.default_provider).lower()
    surface = surface_temp_c if surface_temp_c is not None else settings.surface_temp_c

    scene = await _load_scene(provider_name)
    result = analyze_grid(scene.temp_grid_k, surface_temp_c=surface)

    return AnalysisResponse(
        metadata=scene.metadata(),
        image_url=f"/api/image?provider={provider_name}",
        **result,
    )


@app.get("/api/image")
async def image(
    provider: str = Query(default=None, description="แหล่งข้อมูล: jma | noaa | sample"),
) -> Response:
    """คืนภาพ IR ที่ลงสีแล้ว (PNG) ของภาพล่าสุดที่วิเคราะห์."""
    provider_name = (provider or settings.default_provider).lower()
    scene = _SCENE_CACHE.get(provider_name)
    if scene is None:
        scene = await _load_scene(provider_name)

    png_bytes = render_ir_png(scene.temp_grid_k)
    return Response(content=png_bytes, media_type="image/png")


# เสิร์ฟไฟล์หน้าเว็บ (Responsive) จากโฟลเดอร์ frontend
_FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"
if _FRONTEND_DIR.is_dir():
    app.mount("/", StaticFiles(directory=str(_FRONTEND_DIR), html=True), name="frontend")
