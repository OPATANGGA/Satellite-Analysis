"""แหล่งข้อมูล NOAA - ดาวเทียม GOES ช่อง IR (Band 13, Clean IR ~10.3 µm).

ดึงภาพ IR ล่าสุดจากบริการภาพสาธารณะของ NOAA STAR (GOES Image Viewer)
แล้วประมาณค่าอุณหภูมิความสว่าง หากล้มเหลวจะโยนข้อยกเว้นให้ชั้นบน fallback
"""

from __future__ import annotations

from datetime import datetime, timezone

import httpx

from ..config import settings
from ._imagery import grayscale_image_to_temp_k
from .base import SatelliteProvider, SatelliteScene


class NOAAGoesProvider(SatelliteProvider):
    """ดึงภาพ IR ล่าสุดจาก NOAA GOES (Band 13)."""

    name = "noaa"

    # ภาพ Band 13 ล่าสุดของ GOES-East (ฝั่งอเมริกา) ขนาดย่อ
    LATEST_IR_URL = (
        "https://cdn.star.nesdis.noaa.gov/GOES16/ABI/CONUS/13/"
        "1000x600.jpg"
    )

    async def fetch_latest(self, grid_size: int) -> SatelliteScene:
        async with httpx.AsyncClient(
            timeout=settings.http_timeout, follow_redirects=True
        ) as client:
            resp = await client.get(self.LATEST_IR_URL)
            resp.raise_for_status()

            # ภาพ Band 13 แบบ grayscale: สว่าง = เมฆเย็น
            temp_grid_k = grayscale_image_to_temp_k(
                resp.content,
                grid_size,
                bright_is_cold=True,
            )

            return SatelliteScene(
                temp_grid_k=temp_grid_k,
                provider="NOAA",
                satellite="GOES-16 (GOES-East)",
                channel="Band 13 Clean IR (~10.3 µm)",
                region="ทวีปอเมริกาเหนือ (CONUS)",
                is_live=True,
                source_url=self.LATEST_IR_URL,
                observed_at=datetime.now(timezone.utc),
            )
