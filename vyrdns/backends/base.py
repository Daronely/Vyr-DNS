"""Backend interface that every platform/method implements."""

from __future__ import annotations

from typing import List, Optional


class Backend:
    """Abstract base for a DNS-changing backend."""

    key: str = "base"
    label: str = "Base"
    platform: str = "unknown"

    def available(self) -> bool:
        raise NotImplementedError

    def get_interfaces(self) -> List[str]:
        raise NotImplementedError

    def default_interface(self) -> Optional[str]:
        ifaces = self.get_interfaces()
        return ifaces[0] if ifaces else None

    def get_current(self, interface: str) -> List[str]:
        raise NotImplementedError

    def set_dns(self, interface: str, servers: List[str]) -> None:
        raise NotImplementedError

    def restore_dhcp(self, interface: str) -> None:
        """Revert the interface to automatic/DHCP DNS."""
        raise NotImplementedError

    def flush_cache(self) -> None:
        raise NotImplementedError

    def uses_dhcp(self, interface: str) -> bool:
        return False
