"""ชุดทดสอบเครื่องมือวิเคราะห์เมฆ."""

import numpy as np

from backend.analysis import constants as C
from backend.analysis.cloud_analysis import (
    analyze_grid,
    classify_cloud,
    estimate_cloud_top_height_ft,
    kelvin_to_celsius,
)


def test_kelvin_to_celsius():
    assert kelvin_to_celsius(273.15) == 0.0
    assert round(kelvin_to_celsius(300.0), 2) == 26.85


def test_classify_cloud_levels():
    # เมฆอุ่น = ชั้นต่ำ, เย็นจัด = พายุ
    assert classify_cloud(10.0)["code"] == "LOW"
    assert classify_cloud(-10.0)["code"] == "MID"
    assert classify_cloud(-30.0)["code"] == "HIGH"
    assert classify_cloud(-50.0)["code"] == "TOWER"
    assert classify_cloud(-70.0)["code"] == "STORM"
    assert classify_cloud(25.0)["code"] == "CLEAR"


def test_height_increases_as_cloud_gets_colder():
    warm = estimate_cloud_top_height_ft(0.0, surface_temp_c=30.0)
    cold = estimate_cloud_top_height_ft(-60.0, surface_temp_c=30.0)
    assert cold > warm > 0


def test_height_capped_at_tropopause():
    h = estimate_cloud_top_height_ft(-200.0, surface_temp_c=30.0)
    assert h <= C.TROPOPAUSE_HEIGHT_FT


def test_height_zero_when_warmer_than_surface():
    assert estimate_cloud_top_height_ft(35.0, surface_temp_c=30.0) == 0.0


def test_analyze_grid_structure():
    # สร้างกริด: ครึ่งอุ่น ครึ่งเย็นจัด
    grid = np.full((10, 10), 300.0)
    grid[:5, :] = 210.0  # เย็นจัด -> พายุ
    result = analyze_grid(grid, surface_temp_c=30.0)

    assert result["grid_shape"] == [10, 10]
    assert result["total_pixels"] == 100
    assert 0 <= result["cloud_cover_percent"] <= 100
    assert result["coldest_point"]["temp_c"] < 0
    assert result["coldest_point"]["estimated_height_ft"] > 0
    assert result["dominant_cloud"] is not None
    # ผลรวมเปอร์เซ็นต์ใกล้ 100
    total = sum(d["percent"] for d in result["distribution"])
    assert abs(total - 100.0) < 1.0
