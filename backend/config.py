"""การตั้งค่าระบบ - อ่านจากตัวแปรสภาพแวดล้อม (Environment Variables) ได้.

หมายเหตุด้านความปลอดภัย: API key ทั้งหมดอ่านจาก environment เท่านั้น
ไม่มีการเขียน key หรือข้อมูลส่วนตัวลงไฟล์/ล็อกตามข้อกำหนดใน CLAUDE.md
"""

from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """ค่าตั้งระบบทั้งหมด (override ได้ผ่าน env หรือไฟล์ .env)."""

    model_config = SettingsConfigDict(env_prefix="SAT_", env_file=".env", extra="ignore")

    # แหล่งข้อมูลเริ่มต้น: jma | noaa | sample
    default_provider: str = "sample"

    # อุณหภูมิพื้นผิวอ้างอิงสำหรับคำนวณความสูงยอดเมฆ (°C)
    surface_temp_c: float = 30.0  # ค่าพื้นผิวเขตร้อนโดยประมาณ (ประเทศไทย)

    # ขนาดกริดวิเคราะห์ (ความละเอียดของภาพที่นำมาวิเคราะห์)
    grid_size: int = 256

    # เวลา timeout ในการเรียก API ภายนอก (วินาที)
    http_timeout: float = 15.0

    # URL แหล่งข้อมูลภายนอก (เปลี่ยนได้ตามข้อตกลงการใช้งานของแต่ละหน่วยงาน)
    jma_himawari_url: str = (
        "https://www.jma.go.jp/bosai/himawari/data/satimg"
    )
    noaa_goes_url: str = (
        "https://www.star.nesdis.noaa.gov/goes/index.php"
    )

    # หากเรียก API จริงไม่สำเร็จ ให้สลับไปใช้ข้อมูลตัวอย่างอัตโนมัติ
    fallback_to_sample: bool = True


settings = Settings()
