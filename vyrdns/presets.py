"""Built-in DNS server presets (public + Iranian anti-sanction services)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List


@dataclass
class Preset:
    id: str
    name: str
    servers: List[str]
    ipv6: List[str] = field(default_factory=list)
    desc: str = ""
    tags: List[str] = field(default_factory=list)
    region: str = "global"

    @property
    def primary(self) -> str:
        return self.servers[0] if self.servers else ""

    @property
    def secondary(self) -> str:
        return self.servers[1] if len(self.servers) > 1 else ""


PRESETS: Dict[str, Preset] = {
    # ----------------------------- Global / popular ----------------------- #
    "cloudflare": Preset(
        id="cloudflare",
        name="Cloudflare",
        servers=["1.1.1.1", "1.0.0.1"],
        ipv6=["2606:4700:4700::1111", "2606:4700:4700::1001"],
        desc="Very fast, privacy-friendly, no logging of your IP after 24h.",
        tags=["fast", "privacy"],
    ),
    "cloudflare-malware": Preset(
        id="cloudflare-malware",
        name="Cloudflare (Malware Blocking)",
        servers=["1.1.1.2", "1.0.0.2"],
        desc="Cloudflare with malware & phishing blocking.",
        tags=["security"],
    ),
    "cloudflare-family": Preset(
        id="cloudflare-family",
        name="Cloudflare (Family)",
        servers=["1.1.1.3", "1.0.0.3"],
        desc="Cloudflare with malware + adult content blocking.",
        tags=["family", "security"],
    ),
    "google": Preset(
        id="google",
        name="Google Public DNS",
        servers=["8.8.8.8", "8.8.4.4"],
        ipv6=["2001:4860:4860::8888", "2001:4860:4860::8844"],
        desc="Reliable, very fast, no filtering by default.",
        tags=["fast", "reliable"],
    ),
    "opendns": Preset(
        id="opendns",
        name="OpenDNS",
        servers=["208.67.222.222", "208.67.220.220"],
        ipv6=["2620:119:35::35", "2620:119:53::53"],
        desc="Cisco-owned, dependable, phishing protection.",
        tags=["reliable", "security"],
    ),
    "opendns-family": Preset(
        id="opendns-family",
        name="OpenDNS FamilyShield",
        servers=["208.67.222.123", "208.67.220.123"],
        desc="OpenDNS that blocks adult content.",
        tags=["family"],
    ),
    "quad9": Preset(
        id="quad9",
        name="Quad9 (Secure)",
        servers=["9.9.9.9", "149.112.112.112"],
        ipv6=["2620:fe::fe", "2620:fe::9"],
        desc="Blocks malicious domains using threat intelligence feeds.",
        tags=["security", "privacy"],
    ),
    "quad9-unsecured": Preset(
        id="quad9-unsecured",
        name="Quad9 (No Blocking)",
        servers=["9.9.9.10", "149.112.112.10"],
        desc="Quad9 without any blocking.",
        tags=["fast"],
    ),
    "adguard": Preset(
        id="adguard",
        name="AdGuard DNS",
        servers=["94.140.14.14", "94.140.15.15"],
        ipv6=["2a10:50c0::ad1", "2a10:50c0::ad2"],
        desc="Blocks ads, trackers and phishing — no apps needed.",
        tags=["adblock", "privacy"],
    ),
    "adguard-family": Preset(
        id="adguard-family",
        name="AdGuard Family",
        servers=["94.140.14.15", "94.140.15.16"],
        desc="AdGuard with adult content blocking + Safe Search.",
        tags=["adblock", "family"],
    ),
    "cleanbrowsing": Preset(
        id="cleanbrowsing",
        name="CleanBrowsing (Security)",
        servers=["185.228.168.9", "185.228.169.9"],
        desc="Malware & phishing blocking, focused on content control.",
        tags=["security"],
    ),
    "cleanbrowsing-family": Preset(
        id="cleanbrowsing-family",
        name="CleanBrowsing (Family)",
        servers=["185.228.168.168", "185.228.169.168"],
        desc="Blocks adult content, enforces Safe Search & YouTube restricted.",
        tags=["family"],
    ),
    "comodo": Preset(
        id="comodo",
        name="Comodo Secure DNS",
        servers=["8.26.56.26", "8.20.247.20"],
        desc="Security-focused resolver with malware protection.",
        tags=["security"],
    ),
    "yandex": Preset(
        id="yandex",
        name="Yandex.DNS Basic",
        servers=["77.88.8.8", "77.88.8.1"],
        desc="Fast, no filtering, good for the CIS region.",
        tags=["fast"],
    ),
    "yandex-safe": Preset(
        id="yandex-safe",
        name="Yandex.DNS Safe",
        servers=["77.88.8.88", "77.88.8.2"],
        desc="Blocks malicious and fraudulent sites.",
        tags=["security"],
    ),
    "alternate": Preset(
        id="alternate",
        name="Alternate DNS",
        servers=["76.76.19.19", "76.223.122.150"],
        desc="Ad-blocking, privacy-oriented independent resolver.",
        tags=["adblock", "privacy"],
    ),
    "dns0": Preset(
        id="dns0",
        name="dns0.eu",
        servers=["193.110.81.0", "185.253.5.0"],
        ipv6=["2a0f:fc80::", "2a0f:fc81::"],
        desc="European zero-logging resolver with threat blocking.",
        tags=["privacy", "security"],
    ),
    "level3": Preset(
        id="level3",
        name="Level3 (CenturyLink)",
        servers=["209.244.0.3", "209.244.0.4"],
        desc="Classic public resolver by Level3.",
        tags=["reliable"],
    ),
    "verisign": Preset(
        id="verisign",
        name="Verisign",
        servers=["64.6.64.6", "64.6.65.6"],
        desc="Stable, privacy-respecting public DNS.",
        tags=["privacy"],
    ),
    # ----------------------------- Iran ----------------------------------- #
    "shecan": Preset(
        id="shecan",
        name="Shecan",
        servers=["178.22.122.100", "185.51.200.2"],
        desc="Iranian anti-sanction DNS — opens filtered sites.",
        tags=["anti-filter", "iran"],
        region="iran",
    ),
    "electro": Preset(
        id="electro",
        name="Electro (بسازیم)",
        servers=["78.157.42.100", "78.157.42.101"],
        desc="Iranian anti-sanction DNS by the Electro team.",
        tags=["anti-filter", "iran"],
        region="iran",
    ),
    "begzar": Preset(
        id="begzar",
        name="Begzar",
        servers=["185.55.226.26", "185.55.225.25"],
        desc="Iranian anti-sanction resolver.",
        tags=["anti-filter", "iran"],
        region="iran",
    ),
    "403": Preset(
        id="403",
        name="403.online",
        servers=["10.202.10.202", "10.202.10.102"],
        desc="Iranian anti-sanction DNS (routed via private range).",
        tags=["anti-filter", "iran"],
        region="iran",
    ),
    "radar": Preset(
        id="radar",
        name="Radar (Gaming)",
        servers=["10.202.10.10", "10.202.10.11"],
        desc="Iranian gaming-optimised DNS for lower game latency.",
        tags=["gaming", "iran"],
        region="iran",
    ),
    "hostiran": Preset(
        id="hostiran",
        name="HostIran",
        servers=["172.29.2.100", "172.29.2.101"],
        desc="Iranian anti-sanction DNS by HostIran.",
        tags=["anti-filter", "iran"],
        region="iran",
    ),
    "shatel": Preset(
        id="shatel",
        name="Shatel ISP",
        servers=["85.15.1.14", "85.15.1.15"],
        desc="Shatel ISP resolver.",
        tags=["isp", "iran"],
        region="iran",
    ),
    "pishgaman": Preset(
        id="pishgaman",
        name="Pishgaman ISP",
        servers=["5.200.200.200", "5.200.190.190"],
        desc="Pishgaman ISP resolver.",
        tags=["isp", "iran"],
        region="iran",
    ),
}


def get_preset(key: str) -> Preset:
    """Look up a preset by id, name (case-insensitive) or 1-based index."""
    key = key.strip()
    lowered = key.lower()
    for pid, preset in PRESETS.items():
        if pid == lowered or preset.name.lower() == lowered:
            return preset
    # allow numeric index
    if key.isdigit():
        idx = int(key)
        ordered = ordered_presets()
        if 1 <= idx <= len(ordered):
            return ordered[idx - 1]
    raise KeyError(key)


def ordered_presets() -> List[Preset]:
    """Presets in a stable, friendly order (global first, then Iran)."""
    order = [
        "cloudflare", "google", "quad9", "adguard", "opendns",
        "cleanbrowsing", "comodo", "yandex", "alternate", "dns0",
        "level3", "verisign", "cloudflare-malware", "cloudflare-family",
        "opendns-family", "quad9-unsecured", "adguard-family",
        "cleanbrowsing-family", "yandex-safe",
        "shecan", "electro", "begzar", "403", "radar", "hostiran",
        "shatel", "pishgaman",
    ]
    ordered = [PRESETS[k] for k in order if k in PRESETS]
    # append any preset not listed explicitly (future additions)
    known = {p.id for p in ordered}
    ordered += [p for p in PRESETS.values() if p.id not in known]
    return ordered


def split_servers(text: str) -> List[str]:
    """Parse '1.1.1.1, 1.0.0.2' / '1.1.1.1 1.0.0.2' style input."""
    parts = [p for p in text.replace(",", " ").split() if p.strip()]
    return parts
