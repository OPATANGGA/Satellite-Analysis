"""แหล่งข้อมูลตัวอย่าง (Sample) - สร้างสนามอุณหภูมิ IR สังเคราะห์ที่สมจริง.

ใช้เป็น fallback เมื่อไม่สามารถเชื่อมต่อ API จริงได้ (เช่น เครือข่ายถูกจำกัด)
หรือใช้สำหรับสาธิต/ทดสอบระบบโดยไม่ต้องพึ่งบริการภายนอก
ลักษณะข้อมูลจำลองกลุ่มเมฆฝนเขตร้อนพร้อมแกนพายุที่ยอดเมฆเย็นจัด
"""

from __future__ import annotations

from datetime import datetime, timezone

import numpy as np

from .base import SatelliteProvider, SatelliteScene


class SampleProvider(SatelliteProvider):
    """สร้างกริดอุณหภูมิความสว่าง IR สังเคราะห์."""

    name = "sample"

    async def fetch_latest(self, grid_size: int) -> SatelliteScene:
        grid = self._synthesize(grid_size)
        return SatelliteScene(
            temp_grid_k=grid,
            provider="SAMPLE",
            satellite="ข้อมูลจำลอง (Synthetic IR)",
            channel="IR ~10.4 µm (จำลอง)",
            region="อ่าวไทย/เอเชียตะวันออกเฉียงใต้ (จำลอง)",
            is_live=False,
            source_url=None,
            observed_at=datetime.now(timezone.utc),
        )

    @staticmethod
    def _synthesize(n: int) -> np.ndarray:
        """สร้างสนามอุณหภูมิความสว่าง (K) เลียนแบบกลุ่มเมฆฝน.

        - พื้นหลังอุ่น ~300 K (พื้นผิว/ทะเลเขตร้อน ~27 °C)
        - กลุ่มเมฆเย็นแบบเกาส์เซียนหลายก้อน
        - แกนพายุก่อตัวแนวตั้งที่อุณหภูมิยอดเมฆเย็นจัด ~200 K (-73 °C)
        """
        # ใช้ seed ตามนาทีปัจจุบัน เพื่อให้ภาพเปลี่ยนแปลงเมื่อรีเฟรช แต่ทำซ้ำได้ในนาทีเดียวกัน
        seed = int(datetime.now(timezone.utc).timestamp() // 60)
        rng = np.random.default_rng(seed)

        ys, xs = np.mgrid[0:n, 0:n].astype(np.float64)
        ys /= n
        xs /= n

        # พื้นหลังอุ่น มีการไล่ระดับเล็กน้อยตามละติจูด
        field = 300.0 - 4.0 * ys + rng.normal(0.0, 0.8, size=(n, n))

        # ฟังก์ชันเพิ่มก้อนเมฆเย็นแบบเกาส์เซียน
        def add_blob(cy: float, cx: float, radius: float, depth: float) -> None:
            dist2 = (ys - cy) ** 2 + (xs - cx) ** 2
            field[:] -= depth * np.exp(-dist2 / (2.0 * radius ** 2))

        # กลุ่มเมฆชั้นสูง/ก่อตัวแนวตั้งกระจายตามพื้นที่
        add_blob(0.35, 0.40, 0.16, 70.0)   # กลุ่มพายุหลัก -> ยอดเมฆเย็นจัด
        add_blob(0.32, 0.44, 0.05, 40.0)   # แกนพายุซ้อน (overshooting top)
        add_blob(0.65, 0.68, 0.12, 45.0)   # เมฆฝนกลุ่มรอง
        add_blob(0.70, 0.25, 0.10, 30.0)   # เมฆชั้นกลาง
        add_blob(0.15, 0.75, 0.08, 22.0)   # เมฆชั้นสูงบาง

        # เพิ่มลายเส้นเมฆบางคล้ายเซอร์รัส
        cirrus = 6.0 * np.sin(8.0 * np.pi * xs) * np.exp(-((ys - 0.5) ** 2) / 0.05)
        field -= np.clip(cirrus, 0, None)

        # จำกัดช่วงอุณหภูมิให้สมจริง (180 K ถึง 310 K)
        return np.clip(field, 180.0, 310.0)
