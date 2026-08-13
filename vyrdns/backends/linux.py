"""Linux backends: NetworkManager, systemd-resolved, resolvconf, resolv.conf."""

from __future__ import annotations

import re
from pathlib import Path
from typing import List, Optional

from ..utils import run, which, CommandError
from .base import Backend

_RESOLV_CONF = Path("/etc/resolv.conf")
_NET_DIR = Path("/sys/class/net")


def _linux_interfaces() -> List[str]:
    """List physical-ish interfaces from /sys/class/net (no external tools)."""
    if not _NET_DIR.exists():
        return []
    names = []
    for entry in sorted(_NET_DIR.iterdir()):
        if entry.name == "lo":
            continue
        # ignore virtual helpers that aren't real interfaces
        if entry.name in ("bonding_masters",):
            continue
        names.append(entry.name)
    return names


def _default_route_interface() -> Optional[str]:
    try:
        for line in Path("/proc/net/route").read_text().splitlines()[1:]:
            parts = line.split()
            if len(parts) >= 2 and parts[1] == "00000000":
                return parts[0]
    except OSError:
        pass
    return None


def _read_resolv_nameservers() -> List[str]:
    servers: List[str] = []
    try:
        for line in _RESOLV_CONF.read_text().splitlines():
            stripped = line.strip()
            if stripped.startswith("#"):
                continue
            parts = stripped.split()
            if parts and parts[0] == "nameserver" and len(parts) > 1:
                servers.append(parts[1])
    except OSError:
        pass
    return servers


class NetworkManagerBackend(Backend):
    key = "networkmanager"
    label = "NetworkManager (nmcli)"
    platform = "linux"

    def available(self) -> bool:
        return bool(which("nmcli"))

    def get_interfaces(self) -> List[str]:
        proc = run(["nmcli", "-t", "-f", "DEVICE,TYPE,STATE", "device", "status"])
        names = []
        for line in proc.stdout.splitlines():
            parts = line.strip().split(":")
            if len(parts) >= 3:
                device, devtype, state = parts[0], parts[1], parts[2]
                if devtype != "loopback" and state in ("connected", "connecting"):
                    names.append(device)
        return names or _linux_interfaces()

    def default_interface(self) -> Optional[str]:
        return _default_route_interface() or super().default_interface()

    def get_current(self, interface: str) -> List[str]:
        proc = run(["nmcli", "-t", "-f", "IP4.DNS", "device", "show", interface])
        servers: List[str] = []
        for line in proc.stdout.splitlines():
            if line.startswith("IP4.DNS"):
                value = line.split(":", 1)[-1].strip()
                if value:
                    servers.append(value)
        return servers

    def set_dns(self, interface: str, servers: List[str]) -> None:
        joined = " ".join(servers)
        run(["nmcli", "device", "modify", interface, "ipv4.dns", joined], sudo=True, check=True)
        run(["nmcli", "device", "modify", interface, "ipv4.ignore-auto-dns", "yes"],
            sudo=True, check=True)
        try:
            run(["nmcli", "device", "reapply", interface], sudo=True, check=True)
        except CommandError:
            # Some NetworkManager versions need a full connection restart.
            conn = run(["nmcli", "-t", "-f", "GENERAL.CONNECTION", "device", "show", interface])
            conn_name = conn.stdout.strip().split(":", 1)[-1].strip()
            if conn_name:
                run(["nmcli", "connection", "up", conn_name], sudo=True, check=True)

    def restore_dhcp(self, interface: str) -> None:
        run(["nmcli", "device", "modify", interface, "ipv4.dns", ""], sudo=True, check=True)
        run(["nmcli", "device", "modify", interface, "ipv4.ignore-auto-dns", "no"],
            sudo=True, check=True)
        try:
            run(["nmcli", "device", "reapply", interface], sudo=True, check=True)
        except CommandError:
            pass

    def flush_cache(self) -> None:
        try:
            run(["nmcli", "general", "reload", "dns-full"], sudo=True, check=True)
        except CommandError:
            pass


class SystemdResolvedBackend(Backend):
    key = "systemd-resolved"
    label = "systemd-resolved (resolvectl)"
    platform = "linux"

    def available(self) -> bool:
        return bool(which("resolvectl") or which("systemd-resolve"))

    def _ctl(self) -> str:
        return "resolvectl" if which("resolvectl") else "systemd-resolve"

    def get_interfaces(self) -> List[str]:
        return _linux_interfaces()

    def default_interface(self) -> Optional[str]:
        return _default_route_interface() or super().default_interface()

    def get_current(self, interface: str) -> List[str]:
        proc = run([self._ctl(), "dns", interface])
        servers: List[str] = []
        for line in proc.stdout.splitlines():
            if ":" not in line:
                continue
            after = line.split(":", 1)[1].strip()
            servers.extend(after.split())
        return servers

    def set_dns(self, interface: str, servers: List[str]) -> None:
        run([self._ctl(), "dns", interface, *servers], sudo=True, check=True)
        self.flush_cache()

    def restore_dhcp(self, interface: str) -> None:
        try:
            run([self._ctl(), "revert", interface], sudo=True, check=True)
        except CommandError:
            pass
        self.flush_cache()

    def flush_cache(self) -> None:
        try:
            run([self._ctl(), "flush-caches"], sudo=True, check=True)
        except CommandError:
            pass


class ResolvconfBackend(Backend):
    key = "resolvconf"
    label = "resolvconf"
    platform = "linux"

    def available(self) -> bool:
        return bool(which("resolvconf"))

    def get_interfaces(self) -> List[str]:
        return _linux_interfaces()

    def default_interface(self) -> Optional[str]:
        return _default_route_interface() or super().default_interface()

    def get_current(self, interface: str) -> List[str]:
        return _read_resolv_nameservers()

    def set_dns(self, interface: str, servers: List[str]) -> None:
        body = "".join(f"nameserver {s}\n" for s in servers)
        run(["resolvconf", "-a", f"{interface}.inet"], sudo=True, check=True, input_text=body)

    def restore_dhcp(self, interface: str) -> None:
        try:
            run(["resolvconf", "-d", f"{interface}.inet"], sudo=True, check=True)
        except CommandError:
            pass

    def flush_cache(self) -> None:
        try:
            run(["resolvconf", "-u"], sudo=True, check=True)
        except CommandError:
            pass


class ResolvFileBackend(Backend):
    """Direct /etc/resolv.conf editing (last-resort fallback)."""

    key = "resolv-file"
    label = "/etc/resolv.conf (direct)"
    platform = "linux"

    def available(self) -> bool:
        return True  # always available, but requires root to write

    def get_interfaces(self) -> List[str]:
        return _linux_interfaces()

    def default_interface(self) -> Optional[str]:
        return _default_route_interface() or super().default_interface()

    def get_current(self, interface: str) -> List[str]:
        return _read_resolv_nameservers()

    def set_dns(self, interface: str, servers: List[str]) -> None:
        lines = ["# Generated by Vyr-DNS", ""]
        lines += [f"nameserver {s}" for s in servers]
        lines.append("")
        content = "\n".join(lines)
        # writing via sudo tee to avoid a python process holding root
        run(["tee", str(_RESOLV_CONF)], sudo=True, check=True, input_text=content)

    def restore_dhcp(self, interface: str) -> None:
        # Without a saved snapshot we can't know the previous servers,
        # so restore is handled by the caller via backup snapshot.
        raise CommandError("resolv.conf backend cannot restore DHCP automatically")

    def flush_cache(self) -> None:
        # best-effort cache flush for common systems
        for tool, args in (("resolvectl", ["flush-caches"]),):
            if which(tool):
                try:
                    run([tool, *args], sudo=True, check=True)
                except CommandError:
                    pass


_BACKENDS = [
    NetworkManagerBackend(),
    SystemdResolvedBackend(),
    ResolvconfBackend(),
    ResolvFileBackend(),
]


def detect_linux_backend() -> Backend:
    for backend in _BACKENDS:
        if backend.available():
            return backend
    return ResolvFileBackend()
