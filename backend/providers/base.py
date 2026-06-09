"""นิยามฐาน (Abstract Base) ของแหล่งข้อมูลดาวเทียม.

แต่ละแหล่งข้อมูลต้องคืนค่าเป็น `SatelliteScene` ที่มีกริดอุณหภูมิความสว่าง
(Brightness Temperature) หน่วยเคลวิน เพื่อให้เครื่องมือวิเคราะห์ประมวลผลต่อได้
"""

from __future__ import annotations

import abc
from dataclasses import dataclass, field
from datetime import datetime, timezone

import numpy as np


@dataclass
class SatelliteScene:
    """ภาพถ่ายดาวเทียม IR หนึ่งภาพ พร้อมข้อมูลกำกับ."""

    temp_grid_k: np.ndarray            # กริดอุณหภูมิความสว่าง หน่วยเคลวิน
    provider: str                       # แหล่งข้อมูล
    satellite: str                      # ชื่อดาวเทียม
    channel: str                        # ช่อง IR
    region: str                         # พื้นที่ครอบคลุม
    is_live: bool                       # ข้อมูลจริงหรือข้อมูลตัวอย่าง
    source_url: str | None = None       # ที่อยู่ต้นทาง
    observed_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def metadata(self) -> dict:
        """คืนข้อมูลกำกับในรูปแบบ dict สำหรับส่งให้ API."""
        return {
            "provider": self.provider,
            "satellite": self.satellite,
            "channel": self.channel,
            "region": self.region,
            "observed_at": self.observed_at.isoformat(),
            "source_url": self.source_url,
            "is_live": self.is_live,
        }


class SatelliteProvider(abc.ABC):
    """ฐานของแหล่งข้อมูลดาวเทียม - กำหนดให้ทุกแหล่งต้องมีเมธอด fetch_latest."""

    name: str = "base"

    @abc.abstractmethod
    async def fetch_latest(self, grid_size: int) -> SatelliteScene:
        """ดึงภาพ IR ชุดล่าสุดและคืนเป็น SatelliteScene."""
        raise NotImplementedError
