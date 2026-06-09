"""แหล่งข้อมูล JMA (สำนักงานอุตุนิยมวิทยาญี่ปุ่น) - ดาวเทียม Himawari ช่อง IR (B13).

ขั้นตอน
1. อ่านรายการเวลาล่าสุดจาก targetTimes JSON
2. ประกอบ URL ภาพไทล์ช่อง IR (B13) ของเวลาล่าสุด
3. ดาวน์โหลดภาพแล้วประมาณค่าอุณหภูมิความสว่าง

หากขั้นตอนใดล้มเหลว (เครือข่าย/รูปแบบข้อมูลเปลี่ยน) จะโยนข้อยกเว้นให้ชั้นบน
ตัดสินใจ fallback ไปใช้ข้อมูลตัวอย่าง
"""

from __future__ import annotations

from datetime import datetime, timezone

import httpx

from ..config import settings
from ._imagery import grayscale_image_to_temp_k
from .base import SatelliteProvider, SatelliteScene


class JMAHimawariProvider(SatelliteProvider):
    """ดึงภาพ IR ล่าสุดจากบริการสาธารณะของ JMA Himawari."""

    name = "jma"

    async def fetch_latest(self, grid_size: int) -> SatelliteScene:
        base = settings.jma_himawari_url.rstrip("/")
        async with httpx.AsyncClient(timeout=settings.http_timeout) as client:
            # 1) ขอรายการเวลาล่าสุด
            times_url = f"{base}/targetTimes_jp.json"
            resp = await client.get(times_url)
            resp.raise_for_status()
            times = resp.json()
            if not times:
                raise RuntimeError("JMA: ไม่พบรายการเวลาภาพล่าสุด")

            latest = times[-1]
            basetime = latest["basetime"]
            validtime = latest["validtime"]

            # 2) ภาพไทล์ช่อง IR (B13/TBB) ที่ระดับซูมต่ำสุด (ครอบคลุมกว้าง)
            #    โครงสร้าง: /{basetime}/jp/{validtime}/{z}/{band}/{x}/{y}.jpg
            tile_url = f"{base}/{basetime}/jp/{validtime}/3/B13/TBB/4/2.jpg"
            img_resp = await client.get(tile_url)
            img_resp.raise_for_status()

            temp_grid_k = grayscale_image_to_temp_k(
                img_resp.content,
                grid_size,
                bright_is_cold=True,
            )

            observed = self._parse_time(validtime)
            return SatelliteScene(
                temp_grid_k=temp_grid_k,
                provider="JMA",
                satellite="Himawari-9",
                channel="Band 13 IR (~10.4 µm)",
                region="เอเชียตะวันออก/แปซิฟิกตะวันตก",
                is_live=True,
                source_url=tile_url,
                observed_at=observed,
            )

    @staticmethod
    def _parse_time(validtime: str) -> datetime:
        """แปลงสตริงเวลา (YYYYMMDDHHMMSS) เป็น datetime แบบ UTC."""
        try:
            return datetime.strptime(validtime, "%Y%m%d%H%M%S").replace(
                tzinfo=timezone.utc
            )
        except ValueError:
            return datetime.now(timezone.utc)
