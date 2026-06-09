"""แหล่งข้อมูลภาพถ่ายดาวเทียมอินฟราเรด (IR) จากหน่วยงานสภาพอากาศต่าง ๆ."""

from __future__ import annotations

from .base import SatelliteProvider, SatelliteScene
from .jma import JMAHimawariProvider
from .noaa import NOAAGoesProvider
from .sample import SampleProvider

# ทะเบียนแหล่งข้อมูลที่รองรับ
PROVIDERS: dict[str, type[SatelliteProvider]] = {
    "jma": JMAHimawariProvider,
    "noaa": NOAAGoesProvider,
    "sample": SampleProvider,
}


def get_provider(name: str) -> SatelliteProvider:
    """คืนอินสแตนซ์ของแหล่งข้อมูลตามชื่อ (jma/noaa/sample)."""
    key = (name or "sample").lower()
    provider_cls = PROVIDERS.get(key, SampleProvider)
    return provider_cls()


__all__ = [
    "SatelliteProvider",
    "SatelliteScene",
    "JMAHimawariProvider",
    "NOAAGoesProvider",
    "SampleProvider",
    "PROVIDERS",
    "get_provider",
]
