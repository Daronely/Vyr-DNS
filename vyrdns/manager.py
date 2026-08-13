"""High-level operations: apply/restore/status/benchmark/leak-check."""

from __future__ import annotations

import ipaddress
import re
import socket
import time
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

from .backends import detect_backend
from .backends.base import Backend
from .dnsclient import query, QTYPE_A, QTYPE_AAAA, QTYPE_TXT
from .presets import Preset, get_preset, ordered_presets, split_servers
from .utils import (
    VyrError,
    CommandError,
    load_backup,
    save_backup,
    clear_backup,
)

# Domains used to discover the resolver actually answering our queries.
_ECHO_DOMAINS = [
    ("ipv4", "whoami.v4.powerdns.org", QTYPE_A),
    ("ipv6", "whoami.v6.powerdns.org", QTYPE_AAAA),
]
# TXT records that echo the resolver IP (classic "leak" probes).
_LEAK_TXT = [
    "whoami.ds.akahelp.net",
    "o-o.myaddr.l.google.com",
]
def is_valid_ip(value: str) -> bool:
    try:
        ipaddress.ip_address(value)
        return True
    except ValueError:
        return False


def _ip_version(value: str) -> int:
    return 6 if ":" in value else 4


def _valid_dns_servers(servers: List[str]) -> List[str]:
    if not servers:
        raise VyrError("No DNS server addresses provided.")
    cleaned = [s.strip().rstrip(".") for s in servers if s.strip()]
    for s in cleaned:
        if not is_valid_ip(s):
            raise VyrError(f"Invalid IP address: {s!r}")
    return cleaned


def _system_resolvers() -> List[str]:
    """Best-effort discovery of the currently-active resolvers."""
    try:
        with open("/etc/resolv.conf") as fh:
            servers = []
            for line in fh:
                parts = line.split()
                if parts and parts[0] == "nameserver" and len(parts) > 1:
                    servers.append(parts[1])
            if servers:
                return servers
    except OSError:
        pass
    return []


def _active_resolver(server: str, port: int = 53) -> Optional[str]:
    """Ask the network which resolver actually answers our UDP queries."""
    for label, domain, qtype in _ECHO_DOMAINS:
        ok, _rtt, answers = query(server, domain, qtype, timeout=2.0, port=port)
        if ok and answers:
            # PowerDNS whoami returns the source IP as the answer
            return answers[0]
    # TXT-based discovery
    for domain in _LEAK_TXT:
        ok, _rtt, answers = query(server, domain, QTYPE_TXT, timeout=2.0, port=port)
        if ok and answers:
            text = "".join(answers)
            candidates = re.findall(
                r"\b(?:\d{1,3}\.){3}\d{1,3}\b|\b[0-9a-fA-F:]{4,}\b", text
            )
            for cand in candidates:
                if is_valid_ip(cand):
                    return cand
    return None


@dataclass
class StatusInfo:
    backend: Backend
    interface: str
    servers: List[str]
    active_resolver: Optional[str]
    uses_dhcp: bool
    cached_name: Optional[str]


@dataclass
class BenchResult:
    preset: Preset
    primary_ms: float
    secondary_ms: Optional[float]
    loss_ratio: float
    rank: int = 0


class DNSManager:
    """Orchestrates every DNS operation on the detected backend."""

    def __init__(self, backend: Optional[Backend] = None):
        self.backend = backend or detect_backend()

    # ------------------------------------------------------------------ #
    # Introspection
    # ------------------------------------------------------------------ #
    def pick_interface(self, interface: Optional[str]) -> str:
        if interface:
            return interface
        default = self.backend.default_interface()
        if default:
            return default
        ifaces = self.backend.get_interfaces()
        if ifaces:
            return ifaces[0]
        raise VyrError("No active network interface was found.")

    def status(self, interface: Optional[str] = None) -> StatusInfo:
        iface = self.pick_interface(interface)
        servers = self.backend.get_current(iface) or []
        active = None
        probe = servers[0] if servers else "8.8.8.8"
        if servers:
            active = _active_resolver(probe)
        return StatusInfo(
            backend=self.backend,
            interface=iface,
            servers=servers,
            active_resolver=active,
            uses_dhcp=self.backend.uses_dhcp(iface),
            cached_name=None,
        )

    def cached_name(self, name: str) -> List[str]:
        """Ask the current resolver what IPs it returns for `name`."""
        probe = self.backend.get_current(self.pick_interface(None))
        probe = probe[0] if probe else "8.8.8.8"
        _ok, _rtt, answers = query(probe, name, QTYPE_A, timeout=3.0)
        return answers

    # ------------------------------------------------------------------ #
    # Apply / restore
    # ------------------------------------------------------------------ #
    def apply(self, servers: List[str], interface: Optional[str] = None,
              save: bool = True) -> Tuple[str, Preset]:
        servers = _valid_dns_servers(servers)
        iface = self.pick_interface(interface)

        if save:
            old = self.backend.get_current(iface) or []
            save_backup({
                "interface": iface,
                "backend": self.backend.key,
                "servers": old,
                "date": time.strftime("%Y-%m-%d %H:%M:%S"),
            })

        self.backend.set_dns(iface, servers)
        self.backend.flush_cache()

        # Try to name the applied servers (preset name or "custom")
        preset = _match_preset(servers)
        return iface, preset

    def restore(self, interface: Optional[str] = None) -> Tuple[str, List[str]]:
        iface = self.pick_interface(interface)
        backup = load_backup()
        restored: List[str] = []
        if backup and backup.get("interface") == iface and backup.get("servers"):
            restored = backup["servers"]
            self.backend.set_dns(iface, restored)
        else:
            self.backend.restore_dhcp(iface)
        self.backend.flush_cache()
        clear_backup()
        return iface, restored

    # ------------------------------------------------------------------ #
    # Benchmark
    # ------------------------------------------------------------------ #
    def benchmark(self, presets: List[Preset], samples: int = 3) -> List[BenchResult]:
        results: List[BenchResult] = []
        for preset in presets:
            ok, primary_ms = self._measure(preset.servers[0], samples)
            secondary_ms = None
            if len(preset.servers) > 1:
                _ok2, secondary_ms = self._measure(preset.servers[1], samples)
            loss = 0.0
            if not ok and secondary_ms is None:
                loss = 1.0
            results.append(BenchResult(
                preset=preset,
                primary_ms=primary_ms if primary_ms is not None else 9999.0,
                secondary_ms=secondary_ms,
                loss_ratio=loss,
            ))
        results.sort(key=lambda r: (r.loss_ratio, r.primary_ms))
        for rank, r in enumerate(results, start=1):
            r.rank = rank
        return results

    def _measure(self, server: str, samples: int) -> Tuple[bool, Optional[float]]:
        times = []
        ok = False
        for _ in range(samples):
            success, rtt, _ = query(server, "example.com", QTYPE_A, timeout=2.0)
            if success and rtt is not None:
                ok = True
                times.append(rtt)
        if times:
            return ok, sum(times) / len(times)
        return ok, None

    # ------------------------------------------------------------------ #
    # Leak check
    # ------------------------------------------------------------------ #
    def leak_check(self, servers: Optional[List[str]] = None) -> Dict[str, object]:
        if servers:
            active = None
            probes = servers
        else:
            active = _active_resolver("8.8.8.8")
            probes = _system_resolvers() or ["8.8.8.8"]
        if active is None:
            active = _active_resolver(probes[0])
        return {
            "active_resolver": active,
            "configured": probes,
            "system_resolvers": _system_resolvers(),
        }

    # ------------------------------------------------------------------ #
    # Ping / connectivity helpers (for UI)
    # ------------------------------------------------------------------ #
    def ping(self, server: str, timeout: float = 1.0) -> Optional[float]:
        start = time.perf_counter()
        try:
            with socket.create_connection((server, 53), timeout=timeout):
                return (time.perf_counter() - start) * 1000.0
        except OSError:
            return None


def _match_preset(servers: List[str]) -> Preset:
    """Find the preset whose primary matches, else a synthetic 'custom' one."""
    target = servers[0] if servers else ""
    for preset in ordered_presets():
        if preset.servers and preset.servers[0] == target:
            return preset
    return Preset(
        id="custom",
        name="Custom",
        servers=servers,
        desc="Manually provided DNS servers.",
        tags=["custom"],
    )
