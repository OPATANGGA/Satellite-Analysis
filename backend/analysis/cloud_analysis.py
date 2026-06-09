"""เครื่องมือวิเคราะห์เมฆ: แปลงค่าอุณหภูมิความสว่าง (IR) เป็นข้อมูลเมฆที่อ่านเข้าใจง่าย.

ผลลัพธ์หลักประกอบด้วย
1. ประเภทเมฆ (Cloud Type)
2. ความสูงยอดเมฆ หน่วยฟุต (Cloud Top Height in feet)
3. อุณหภูมิยอดเมฆ หน่วยองศาเซลเซียส (Cloud Top Temperature in °C)
"""

from __future__ import annotations

from collections import Counter
from typing import Any

import numpy as np

from . import constants as C


def kelvin_to_celsius(temp_k: float | np.ndarray) -> float | np.ndarray:
    """แปลงอุณหภูมิจากเคลวิน (K) เป็นองศาเซลเซียส (°C)."""
    return temp_k - C.KELVIN_OFFSET


def classify_cloud(top_temp_c: float) -> dict[str, str]:
    """จำแนกประเภทเมฆจากอุณหภูมิยอดเมฆ (°C).

    ยิ่งอุณหภูมิยอดเมฆต่ำ (เย็น) ยอดเมฆยิ่งสูงและมีแนวโน้มเป็นพายุรุนแรง
    """
    selected = C.CLOUD_CATEGORIES[0]
    for max_temp, code, name_th, name_intl, level, color in C.CLOUD_CATEGORIES:
        if top_temp_c <= max_temp:
            selected = (max_temp, code, name_th, name_intl, level, color)
    _, code, name_th, name_intl, level, color = selected
    return {
        "code": code,
        "name_th": name_th,
        "name_intl": name_intl,
        "level": level,
        "color": color,
    }


def estimate_cloud_top_height_ft(
    top_temp_c: float,
    surface_temp_c: float = C.STANDARD_SURFACE_TEMP_C,
) -> float:
    """ประมาณความสูงยอดเมฆเป็นฟุต จากอุณหภูมิยอดเมฆและอุณหภูมิพื้นผิว.

    สูตร: ความสูง (กม.) = (อุณหภูมิพื้นผิว - อุณหภูมิยอดเมฆ) / อัตราลดอุณหภูมิตามความสูง
    แล้วแปลงเป็นฟุต และจำกัดไม่ให้เกินเพดานโทรโพพอส
    """
    delta_t = surface_temp_c - top_temp_c
    if delta_t <= 0:
        return 0.0
    height_km = delta_t / C.ENV_LAPSE_RATE_C_PER_KM
    height_ft = height_km * 1000.0 * C.METERS_TO_FEET
    return float(min(height_ft, C.TROPOPAUSE_HEIGHT_FT))


def analyze_grid(
    temp_grid_k: np.ndarray,
    surface_temp_c: float = C.STANDARD_SURFACE_TEMP_C,
) -> dict[str, Any]:
    """วิเคราะห์ภาพ IR ทั้งภาพ (กริดอุณหภูมิความสว่างหน่วยเคลวิน).

    คืนค่าสถิติสรุปของทั้งพื้นที่ พร้อมสัดส่วนประเภทเมฆและจุดที่ยอดเมฆสูงสุด
    """
    temp_grid_c = kelvin_to_celsius(temp_grid_k.astype(np.float64))

    flat = temp_grid_c.ravel()
    total_pixels = int(flat.size)

    # นับสัดส่วนประเภทเมฆแต่ละจุดภาพ
    category_counter: Counter[str] = Counter()
    category_meta: dict[str, dict[str, str]] = {}
    for value in flat:
        info = classify_cloud(float(value))
        category_counter[info["code"]] += 1
        category_meta.setdefault(info["code"], info)

    distribution = []
    for code, count in category_counter.most_common():
        meta = category_meta[code]
        distribution.append(
            {
                **meta,
                "pixels": int(count),
                "percent": round(count / total_pixels * 100.0, 2),
            }
        )

    # หาจุดยอดเมฆสูงสุด = จุดที่อุณหภูมิต่ำสุด (เย็นสุด)
    min_idx = int(np.argmin(flat))
    coldest_temp_c = float(flat[min_idx])
    coldest_info = classify_cloud(coldest_temp_c)
    max_height_ft = estimate_cloud_top_height_ft(coldest_temp_c, surface_temp_c)

    # สัดส่วนพื้นที่ที่มีเมฆปกคลุม (ไม่นับจุดท้องฟ้าโปร่ง)
    clear_pixels = category_counter.get("CLEAR", 0)
    cloud_cover_percent = round((total_pixels - clear_pixels) / total_pixels * 100.0, 2)

    # ประเภทเมฆเด่นที่สุด (ไม่นับท้องฟ้าโปร่ง ถ้ามีเมฆ)
    dominant = None
    for item in distribution:
        if item["code"] != "CLEAR":
            dominant = item
            break
    if dominant is None and distribution:
        dominant = distribution[0]

    return {
        "grid_shape": list(temp_grid_c.shape),
        "total_pixels": total_pixels,
        "cloud_cover_percent": cloud_cover_percent,
        "temperature": {
            "min_c": round(float(np.min(temp_grid_c)), 2),
            "max_c": round(float(np.max(temp_grid_c)), 2),
            "mean_c": round(float(np.mean(temp_grid_c)), 2),
        },
        "coldest_point": {
            "row": int(min_idx // temp_grid_c.shape[1]),
            "col": int(min_idx % temp_grid_c.shape[1]),
            "temp_c": round(coldest_temp_c, 2),
            "estimated_height_ft": round(max_height_ft, 0),
            "cloud_type": coldest_info,
        },
        "dominant_cloud": dominant,
        "distribution": distribution,
        "surface_temp_c": surface_temp_c,
    }
