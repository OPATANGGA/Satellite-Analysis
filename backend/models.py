"""โครงสร้างข้อมูล (Schemas) สำหรับการตอบกลับของ API."""

from __future__ import annotations

from pydantic import BaseModel, Field


class CloudTypeInfo(BaseModel):
    """ข้อมูลประเภทเมฆ."""

    code: str = Field(..., description="รหัสประเภทเมฆ")
    name_th: str = Field(..., description="ชื่อประเภทเมฆภาษาไทย")
    name_intl: str = Field(..., description="ชื่อประเภทเมฆสากล")
    level: str = Field(..., description="ระดับชั้นของเมฆ")
    color: str = Field(..., description="สีสำหรับแสดงผล (HEX)")


class TemperatureSummary(BaseModel):
    """สรุปอุณหภูมิของพื้นที่ (°C)."""

    min_c: float
    max_c: float
    mean_c: float


class ColdestPoint(BaseModel):
    """จุดยอดเมฆสูงสุด (อุณหภูมิต่ำสุด)."""

    row: int
    col: int
    temp_c: float
    estimated_height_ft: float
    cloud_type: CloudTypeInfo


class CloudDistribution(CloudTypeInfo):
    """สัดส่วนประเภทเมฆในพื้นที่."""

    pixels: int
    percent: float


class SceneMetadata(BaseModel):
    """ข้อมูลกำกับภาพถ่ายดาวเทียม."""

    provider: str = Field(..., description="แหล่งข้อมูล (JMA/NOAA/SAMPLE)")
    satellite: str = Field(..., description="ชื่อดาวเทียม")
    channel: str = Field(..., description="ช่องสัญญาณ IR")
    region: str = Field(..., description="พื้นที่ครอบคลุม")
    observed_at: str = Field(..., description="เวลาบันทึกภาพ (ISO 8601)")
    source_url: str | None = Field(None, description="ที่อยู่แหล่งข้อมูลต้นทาง")
    is_live: bool = Field(..., description="เป็นข้อมูลจริงจาก API หรือข้อมูลตัวอย่าง")


class AnalysisResponse(BaseModel):
    """ผลการวิเคราะห์เมฆทั้งหมด."""

    metadata: SceneMetadata
    grid_shape: list[int]
    total_pixels: int
    cloud_cover_percent: float
    temperature: TemperatureSummary
    coldest_point: ColdestPoint
    dominant_cloud: CloudDistribution | None
    distribution: list[CloudDistribution]
    surface_temp_c: float
    image_url: str = Field(..., description="ที่อยู่ภาพ IR ที่ลงสีแล้ว")


class HealthResponse(BaseModel):
    """สถานะระบบ."""

    status: str
    version: str
    default_provider: str
