"""ฟังก์ชันช่วยเหลือสำหรับแปลงภาพ IR ระดับเทา เป็นกริดอุณหภูมิความสว่าง.

หมายเหตุ: ภาพ IR สาธารณะมักผ่านการปรับแต่ง (enhancement) แล้ว การแปลงกลับ
เป็นอุณหภูมิจึงเป็น "การประมาณ" ด้วยความสัมพันธ์เชิงเส้นที่ตั้งค่าได้
หากต้องการความแม่นยำสูงควรใช้ข้อมูลดิบ (NetCDF/TBB) ของแต่ละหน่วยงาน
"""

from __future__ import annotations

import io

import numpy as np
from PIL import Image


def grayscale_image_to_temp_k(
    image_bytes: bytes,
    grid_size: int,
    *,
    bright_is_cold: bool = True,
    temp_cold_k: float = 190.0,
    temp_warm_k: float = 305.0,
) -> np.ndarray:
    """แปลงภาพ IR (bytes) เป็นกริดอุณหภูมิความสว่างหน่วยเคลวิน.

    พารามิเตอร์
    - bright_is_cold: True หากพิกเซลสว่าง = เมฆเย็น (ค่ามาตรฐานของภาพ IR ส่วนใหญ่)
    - temp_cold_k / temp_warm_k: ช่วงอุณหภูมิที่ใช้เทียบสเกลความสว่าง 0-255
    """
    img = Image.open(io.BytesIO(image_bytes)).convert("L")
    img = img.resize((grid_size, grid_size), Image.BILINEAR)
    gray = np.asarray(img, dtype=np.float64) / 255.0  # ปรับเป็นช่วง 0..1

    if bright_is_cold:
        # สว่าง (1.0) -> เย็น, มืด (0.0) -> อุ่น
        temp_k = temp_warm_k + (temp_cold_k - temp_warm_k) * gray
    else:
        # มืด (0.0) -> เย็น, สว่าง (1.0) -> อุ่น
        temp_k = temp_cold_k + (temp_warm_k - temp_cold_k) * gray

    return temp_k
