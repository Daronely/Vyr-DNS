"""macOS backend using the built-in `networksetup` tool."""

from __future__ import annotations

import re
from typing import List, Optional

from ..utils import run, which
from .base import Backend


class MacOSBackend(Backend):
    key = "macos"
    label = "macOS (networksetup)"
    platform = "macos"

    def available(self) -> bool:
        return bool(which("networksetup"))

    def get_interfaces(self) -> List[str]:
        proc = run(["networksetup", "-listallhardwareports"])
        ports: List[str] = []
        for line in proc.stdout.splitlines():
            if line.startswith("Hardware Port:"):
                port = line.split(":", 1)[1].strip()
                if port:
                    ports.append(port)
        return ports

    def default_interface(self) -> Optional[str]:
        for candidate in ("Wi-Fi", "Ethernet"):
            if candidate in self.get_interfaces():
                return candidate
        return super().default_interface()

    def get_current(self, interface: str) -> List[str]:
        proc = run(["networksetup", "-getdnsservers", interface])
        servers: List[str] = []
        for line in proc.stdout.splitlines():
            line = line.strip()
            if not line or line.lower().startswith("there aren't"):
                continue
            servers.append(line)
        return servers

    def set_dns(self, interface: str, servers: List[str]) -> None:
        run(["networksetup", "-setdnsservers", interface, *servers], sudo=True, check=True)

    def restore_dhcp(self, interface: str) -> None:
        run(["networksetup", "-setdnsservers", interface, "Empty"], sudo=True, check=True)

    def flush_cache(self) -> None:
        run(["dscacheutil", "-flushcache"], sudo=True, check=False)
        run(["killall", "-HUP", "mDNSResponder"], sudo=True, check=False)


def detect_macos_backend() -> Backend:
    return MacOSBackend()
