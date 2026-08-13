"""A tiny, dependency-free DNS client (UDP) for benchmarking & leak checks.

Only the features we need are implemented: building an A/AAAA/TXT query and
parsing the answer section (with compression-pointer support). This keeps the
whole project dependency-free for its network features.
"""

from __future__ import annotations

import random
import socket
import struct
import time
from typing import List, Optional, Tuple

QTYPE_A = 1
QTYPE_AAAA = 28
QTYPE_TXT = 16


def build_query(name: str, qtype: int = QTYPE_A) -> Tuple[bytes, int]:
    tid = random.randint(0, 0xFFFF)
    header = struct.pack(">HHHHHH", tid, 0x0100, 1, 0, 0, 0)
    qname = b"".join(
        bytes([len(label)]) + label.encode("idna") for label in name.split(".")
    ) + b"\x00"
    return header + qname + struct.pack(">HH", qtype, 1), tid


def _skip_name(data: bytes, offset: int) -> int:
    while True:
        if offset >= len(data):
            return offset
        length = data[offset]
        if length == 0:
            return offset + 1
        if length & 0xC0 == 0xC0:  # compression pointer
            return offset + 2
        offset += 1 + length


def _read_name(data: bytes, offset: int) -> Tuple[str, int]:
    labels: List[str] = []
    jumped = False
    end = offset
    while True:
        if offset >= len(data):
            break
        length = data[offset]
        if length == 0:
            offset += 1
            if not jumped:
                end = offset
            break
        if length & 0xC0 == 0xC0:
            if offset + 1 >= len(data):
                break
            pointer = ((length & 0x3F) << 8) | data[offset + 1]
            if not jumped:
                end = offset + 2
                jumped = True
            offset = pointer
            continue
        offset += 1
        labels.append(data[offset:offset + length].decode("utf-8", "replace"))
        offset += length
    return ".".join(labels), end


def _parse_txt(rdata: bytes) -> str:
    out: List[str] = []
    i = 0
    while i < len(rdata):
        ln = rdata[i]
        out.append(rdata[i + 1:i + 1 + ln].decode("utf-8", "replace"))
        i += 1 + ln
    return "".join(out)


def parse_response(data: bytes) -> Tuple[int, List[str]]:
    """Return (rcode, answers). Answers are IPs for A/AAAA or text for TXT."""
    if len(data) < 12:
        return -1, []
    _tid, flags, qd, an, _ns, _ar = struct.unpack(">HHHHHH", data[:12])
    rcode = flags & 0x000F
    offset = 12
    try:
        for _ in range(qd):
            offset = _skip_name(data, offset) + 4
        answers: List[str] = []
        for _ in range(an):
            _, offset = _read_name(data, offset)
            if offset + 10 > len(data):
                break
            rtype, _rclass, _ttl, rdlen = struct.unpack(">HHIH", data[offset:offset + 10])
            offset += 10
            rdata = data[offset:offset + rdlen]
            offset += rdlen
            if rtype == QTYPE_A and rdlen == 4:
                answers.append(socket.inet_ntoa(rdata))
            elif rtype == QTYPE_AAAA and rdlen == 16:
                answers.append(socket.inet_ntop(socket.AF_INET6, rdata))
            elif rtype == QTYPE_TXT:
                answers.append(_parse_txt(rdata))
            elif rtype == 5:  # CNAME — follow it
                cname, _ = _read_name(data, offset - rdlen)
                answers.append(f"CNAME:{cname}")
        return rcode, answers
    except (struct.error, IndexError):
        return -1, []


def query(
    server: str,
    name: str,
    qtype: int = QTYPE_A,
    timeout: float = 2.0,
    port: int = 53,
) -> Tuple[bool, Optional[float], List[str]]:
    """Send one query, return (ok, rtt_ms, answers)."""
    packet, _tid = build_query(name, qtype)
    family = socket.AF_INET6 if ":" in server else socket.AF_INET
    sock = socket.socket(family, socket.SOCK_DGRAM)
    sock.settimeout(timeout)
    start = time.perf_counter()
    try:
        sock.sendto(packet, (server, port))
        data, _addr = sock.recvfrom(4096)
        rtt = (time.perf_counter() - start) * 1000.0
        _rcode, answers = parse_response(data)
        return True, rtt, answers
    except (socket.timeout, OSError):
        return False, None, []
    finally:
        sock.close()
