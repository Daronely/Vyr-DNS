"""Backend auto-detection based on the current operating system."""

from __future__ import annotations

from ..utils import platform_name
from .base import Backend


def detect_backend() -> Backend:
    plat = platform_name()
    if plat == "linux":
        from .linux import detect_linux_backend
        return detect_linux_backend()
    if plat == "windows":
        from .windows import detect_windows_backend
        return detect_windows_backend()
    if plat == "macos":
        from .macos import detect_macos_backend
        return detect_macos_backend()
    raise RuntimeError(f"Unsupported platform: {plat}")


__all__ = ["Backend", "detect_backend"]
