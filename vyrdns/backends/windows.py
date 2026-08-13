"""Windows backend using netsh (with PowerShell when available)."""

from __future__ import annotations

import re
from typing import List, Optional

from ..utils import run, which
from .base import Backend

_IP_RE = re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")


def _ps(cmd: str) -> Optional[str]:
    """Run a PowerShell command if PowerShell is available."""
    ps = which("powershell") or which("pwsh")
    if not ps:
        return None
    proc = run([ps, "-NoProfile", "-Command", cmd], timeout=30)
    return proc.stdout.strip() if proc.returncode == 0 else None


class WindowsBackend(Backend):
    key = "windows"
    label = "Windows (netsh)"
    platform = "windows"

    def available(self) -> bool:
        return bool(which("netsh"))

    def get_interfaces(self) -> List[str]:
        out = _ps(
            "Get-NetAdapter | Where-Object {$_.Status -eq 'Up'} "
            "| Select-Object -ExpandProperty Name"
        )
        if out:
            return [l for l in out.splitlines() if l.strip()]
        # fallback: parse netsh interface list
        proc = run(["netsh", "interface", "show", "interface"])
        names = []
        for line in proc.stdout.splitlines()[3:]:
            parts = re.split(r"\s{2,}", line.strip())
            if len(parts) >= 4 and parts[1].lower() == "connected":
                names.append(parts[-1])
        return names

    def default_interface(self) -> Optional[str]:
        ifaces = self.get_interfaces()
        return ifaces[0] if ifaces else None

    def get_current(self, interface: str) -> List[str]:
        out = _ps(
            f"Get-DnsClientServerAddress -InterfaceAlias '{interface}' "
            f"-AddressFamily IPv4 | Select-Object -ExpandProperty ServerAddresses"
        )
        if out:
            return [l for l in out.splitlines() if l.strip()]
        proc = run(["netsh", "interface", "ip", "show", "dnsservers", f"name={interface}"])
        seen = []
        for m in _IP_RE.findall(proc.stdout):
            if m not in seen:
                seen.append(m)
        return seen

    def set_dns(self, interface: str, servers: List[str]) -> None:
        ps = which("powershell") or which("pwsh")
        if ps:
            quoted = ",".join(f"'{s}'" for s in servers)
            cmd = (
                f"Set-DnsClientServerAddress -InterfaceAlias '{interface}' "
                f"-ServerAddresses ({quoted})"
            )
            run([ps, "-NoProfile", "-Command", cmd], check=True)
            return
        # netsh fallback
        run(["netsh", "interface", "ip", "set", "dns", f"name={interface}",
             "static", servers[0]], check=True)
        for extra in servers[1:]:
            run(["netsh", "interface", "ip", "add", "dns", f"name={interface}",
                 extra, "index=2"], check=True)

    def restore_dhcp(self, interface: str) -> None:
        ps = which("powershell") or which("pwsh")
        if ps:
            cmd = (
                f"Set-DnsClientServerAddress -InterfaceAlias '{interface}' "
                f"-ResetServerAddresses"
            )
            run([ps, "-NoProfile", "-Command", cmd], check=True)
            return
        run(["netsh", "interface", "ip", "set", "dns", f"name={interface}", "dhcp"],
            check=True)

    def flush_cache(self) -> None:
        run(["ipconfig", "/flushdns"], check=False)


def detect_windows_backend() -> Backend:
    return WindowsBackend()
