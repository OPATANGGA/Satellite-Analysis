"""ลงสีกริดอุณหภูมิ IR เป็นภาพ PNG ตามแบบ "IR Enhancement" ของอุตุนิยมวิทยา.

โทนสี: พื้นที่อุ่น (ท้องฟ้าโปร่ง) เป็นโทนดำ-เทา ส่วนยอดเมฆยิ่งเย็นยิ่งไล่สีเป็น
ฟ้า-เขียว-เหลือง-แดง-ม่วง-ขาว เพื่อให้แยกความรุนแรงของกลุ่มเมฆได้ชัดเจน
"""

from __future__ import annotations

import io

import numpy as np
from PIL import Image

# จุดควบคุมสี (อุณหภูมิ °C, R, G, B) ไล่จากอุ่นไปเย็น
_COLOR_STOPS = [
    (40.0,  0,   0,   0),     # อุ่นมาก -> ดำ
    (15.0,  60,  60,  60),    # พื้นผิว/ท้องฟ้าโปร่ง -> เทาเข้ม
    (0.0,   20,  90,  170),   # เมฆชั้นกลาง -> น้ำเงิน
    (-20.0, 30,  160, 120),   # เมฆชั้นสูง -> เขียว
    (-40.0, 240, 220, 60),    # ก่อตัวแนวตั้ง -> เหลือง
    (-55.0, 230, 90,  40),    # คิวมูโลนิมบัส -> แดงส้ม
    (-65.0, 150, 40,  160),   # พายุรุนแรง -> ม่วง
    (-80.0, 255, 255, 255),   # ยอดเมฆเย็นจัด -> ขาว
]


def _build_lookup() -> np.ndarray:
    """สร้างตารางสี (LUT) ขนาด 256 ระดับ ครอบคลุมช่วง -80 ถึง 40 °C."""
    temps = np.array([s[0] for s in _COLOR_STOPS])
    colors = np.array([[s[1], s[2], s[3]] for s in _COLOR_STOPS], dtype=np.float64)

    # ไล่สเกลอุณหภูมิจากเย็น(-80) ไปอุ่น(40) ให้ index 0..255
    grid_t = np.linspace(-80.0, 40.0, 256)
    # ต้องเรียงจากน้อยไปมากเพื่อ interpolate
    order = np.argsort(temps)
    temps_sorted = temps[order]
    colors_sorted = colors[order]

    lut = np.zeros((256, 3), dtype=np.uint8)
    for ch in range(3):
        lut[:, ch] = np.interp(grid_t, temps_sorted, colors_sorted[:, ch]).astype(
            np.uint8
        )
    return lut


_LUT = _build_lookup()


def render_ir_png(temp_grid_k: np.ndarray, upscale: int = 2) -> bytes:
    """แปลงกริดอุณหภูมิ (K) เป็นภาพ PNG ที่ลงสีแล้ว และคืนเป็น bytes."""
    temp_c = temp_grid_k - 273.15

    # แมปอุณหภูมิ -80..40 °C ไปยัง index 0..255 ของตารางสี
    idx = np.clip((temp_c + 80.0) / 120.0 * 255.0, 0, 255).astype(np.uint8)
    rgb = _LUT[idx]  # (H, W, 3)

    img = Image.fromarray(rgb, mode="RGB")
    if upscale > 1:
        img = img.resize(
            (img.width * upscale, img.height * upscale), Image.NEAREST
        )

    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    return buffer.getvalue()
