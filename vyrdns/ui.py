"""Rich terminal UI with bilingual (English / فارسی) labels."""

from __future__ import annotations

import sys
from typing import Dict, List, Optional

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.text import Text
from rich import box

from . import APP_NAME, APP_VERSION
from .manager import BenchResult, StatusInfo
from .presets import Preset, ordered_presets

console = Console(highlight=False)

FA = "fa"
EN = "en"

TRANSLATIONS: Dict[str, Dict[str, str]] = {
    EN: {
        "header": "DNS changer",
        "tagline": "Beautiful • Practical • Cross-platform",
        "current": "Current",
        "interface": "Interface",
        "backend": "Backend",
        "servers": "DNS servers",
        "active_resolver": "Active resolver",
        "status": "Status",
        "dhcp": "DHCP (automatic)",
        "static": "Static",
        "no_dns": "No DNS configured",
        "primary": "Primary",
        "secondary": "Secondary",
        "desc": "Description",
        "region": "Region",
        "tags": "Tags",
        "apply_ok": "DNS updated successfully",
        "apply_hint": "New DNS is active now",
        "restore_ok": "DNS restored",
        "restore_dhcp": "DNS set back to automatic (DHCP)",
        "restore_prev": "Restored previous servers",
        "bench_doing": "Benchmarking DNS servers...",
        "bench_rank": "Rank",
        "bench_name": "Server",
        "bench_primary": "Primary (ms)",
        "bench_secondary": "Secondary (ms)",
        "bench_loss": "Packet loss",
        "bench_reco": "Recommended (fastest)",
        "bench_timeout": "timed out",
        "leak_title": "DNS leak check",
        "leak_active": "Resolver answering queries",
        "leak_configured": "Configured servers",
        "leak_system": "System resolvers",
        "leak_clean": "Looks clean — the resolver matches your DNS.",
        "leak_mismatch": "Possible leak — resolver differs from your configured DNS.",
        "cache_done": "DNS cache flushed",
        "cache_fail": "Could not flush cache",
        "auto_doing": "Picking the fastest server automatically...",
        "auto_done": "Fastest server applied",
        "list_title": "Available presets",
        "list_hint": "Use the ID or number with the 'apply' command.",
        "not_found": "Preset not found",
        "none": "None",
        "interfaces_title": "Network interfaces",
        "preset": "Preset",
        "id": "ID",
        "no_rtt": "unreachable",
        "backup_saved": "Previous DNS saved for restore",
        "backup_missing": "No backup found — reverting to DHCP.",
        "detected": "Detected backend",
        "requires_root": "Root/Administrator privileges required",
        "cache_flush_ok": "Cache flushed.",
    },
    FA: {
        "header": "تغییردهنده DNS",
        "tagline": "زیبا • کاربردی • چندسکویی",
        "current": "وضعیت فعلی",
        "interface": "رابط شبکه",
        "backend": "موتور",
        "servers": "سرورهای DNS",
        "active_resolver": "رزولور فعال",
        "status": "وضعیت",
        "dhcp": "DHCP (خودکار)",
        "static": "دستی",
        "no_dns": "هیچ DNS پیکربندی نشده",
        "primary": "اصلی",
        "secondary": "پشتیبان",
        "desc": "توضیحات",
        "region": "منطقه",
        "tags": "برچسب‌ها",
        "apply_ok": "DNS با موفقیت تغییر کرد",
        "apply_hint": "DNS جدید همین حالا فعال شد",
        "restore_ok": "DNS بازیابی شد",
        "restore_dhcp": "DNS روی حالت خودکار (DHCP) برگشت",
        "restore_prev": "سرورهای قبلی بازیابی شدند",
        "bench_doing": "در حال تست سرعت سرورهای DNS...",
        "bench_rank": "رتبه",
        "bench_name": "سرور",
        "bench_primary": "اصلی (ms)",
        "bench_secondary": "پشتیبان (ms)",
        "bench_loss": "افت بسته",
        "bench_reco": "پیشنهادی (سریع‌ترین)",
        "bench_timeout": "پاسخ نداد",
        "leak_title": "بررسی نشت DNS",
        "leak_active": "رزولوری که پاسخ می‌دهد",
        "leak_configured": "سرورهای پیکربندی‌شده",
        "leak_system": "رزولورهای سیستم",
        "leak_clean": "به‌نظر تمیز است — رزولور با DNS شما یکی است.",
        "leak_mismatch": "نشت احتمالی — رزولور با DNS پیکربندی‌شده فرق دارد.",
        "cache_done": "کش DNS پاک شد",
        "cache_fail": "پاک‌کردن کش ممکن نشد",
        "auto_doing": "در حال انتخاب سریع‌ترین سرور به‌صورت خودکار...",
        "auto_done": "سریع‌ترین سرور اعمال شد",
        "list_title": "پریست‌های موجود",
        "list_hint": "برای اعمال، از شناسه یا شماره با دستور apply استفاده کنید.",
        "not_found": "پریست پیدا نشد",
        "none": "هیچ",
        "interfaces_title": "رابط‌های شبکه",
        "preset": "پریست",
        "id": "شناسه",
        "no_rtt": "در دسترس نیست",
        "backup_saved": "DNS قبلی برای بازیابی ذخیره شد",
        "backup_missing": "نسخه پشتیبان یافت نشد — بازگشت به DHCP.",
        "detected": "موتور شناسایی‌شده",
        "requires_root": "نیاز به دسترسی ریشه/مدیر",
        "cache_flush_ok": "کش پاک شد.",
    },
}


class Translator:
    def __init__(self, lang: str):
        self.lang = lang if lang in (EN, FA) else EN
        self.table = TRANSLATIONS[self.lang]

    def t(self, key: str) -> str:
        return self.table.get(key, TRANSLATIONS[EN].get(key, key))

    def dir_align(self) -> str:
        return "right" if self.lang == FA else "left"


# A few brand colors we reuse for a cohesive look.
ACCENT = "#7c5cff"
ACCENT2 = "#22d3ee"
OK = "#34d399"
WARN = "#fbbf24"
ERR = "#f87171"


def _align(t: Translator, key: str, value: str) -> Text:
    return Text.assemble((t.t(key) + ": ", "bold"), (str(value), ""))


def show_banner() -> None:
    banner = Text()
    banner.append("  ██╗   ██╗██╗   ██╗██████╗   ", style=f"bold {ACCENT}")
    banner.append("Vyr", style=f"bold {ACCENT}")
    banner.append("-", style="bold")
    banner.append("DNS", style=f"bold {ACCENT2}")
    banner.append("\n")
    banner.append("  ╚██╗ ██╔╝╚██╗ ██╔╝██╔══██╗  ", style=f"bold {ACCENT2}")
    banner.append("")
    console.print(banner)
    console.print(f"  [bold]{APP_NAME}[/bold] v{APP_VERSION}  ·  DNS Changer", justify="center")


def show_welcome(t: Translator) -> None:
    console.print()
    title = Text(f"  {APP_NAME} — {t.t('header')}", style=f"bold white")
    sub = Text(f"  {t.t('tagline')}", style="dim")
    console.print(Panel(
        title + "\n" + sub,
        border_style=ACCENT,
        box=box.ROUNDED,
        padding=(1, 2),
        width=64,
    ))


def error(msg: str) -> None:
    console.print(Panel(f"[bold {ERR}]✖[/] {msg}", border_style=ERR, box=box.ROUNDED))


def success(msg: str) -> None:
    console.print(Panel(f"[bold {OK}]✔[/] {msg}", border_style=OK, box=box.ROUNDED))


def warn(msg: str) -> None:
    console.print(Panel(f"[bold {WARN}]⚠[/] {msg}", border_style=WARN, box=box.ROUNDED))


def info(msg: str) -> None:
    console.print(f"[{ACCENT2}]ℹ[/] {msg}")


def show_status(t: Translator, s: StatusInfo) -> None:
    table = Table(box=box.SIMPLE_HEAVY, border_style=ACCENT, expand=False,
                  show_header=False, padding=(0, 2))
    table.add_column(style="bold", justify=t.dir_align())
    table.add_column(justify="left")

    if s.servers:
        servers_txt = Text()
        for i, server in enumerate(s.servers):
            if i == 0:
                servers_txt.append(server + " ", style=f"bold {ACCENT2}")
            else:
                servers_txt.append(server + " ", style="")
        servers_cell = servers_txt
    else:
        servers_cell = Text(t.t("no_dns"), style="dim")

    active_txt = s.active_resolver or t.t("none")
    table.add_row(t.t("interface"), s.interface)
    table.add_row(t.t("backend"), s.backend.label)
    table.add_row(t.t("servers"), servers_cell)
    table.add_row(t.t("active_resolver"), active_txt)
    table.add_row(t.t("status"), t.t("static") if s.servers else t.t("dhcp"))

    console.print(Panel(table, title=f"[bold]{t.t('current')}[/]",
                        border_style=ACCENT, box=box.ROUNDED, width=70))


def show_presets(t: Translator, presets: Optional[List[Preset]] = None) -> None:
    presets = presets or ordered_presets()
    table = Table(box=box.ROUNDED, border_style=ACCENT, header_style="bold",
                  title=f"[bold {ACCENT}]{t.t('list_title')}[/]")
    table.add_column("#", justify="center", style="dim", no_wrap=True)
    table.add_column(t.t("preset"), style=f"bold {ACCENT2}")
    table.add_column(t.t("servers"), no_wrap=True)
    table.add_column(t.t("region"), justify="center")
    table.add_column(t.t("desc"), overflow="fold")

    for i, preset in enumerate(presets, start=1):
        region_label = "IR" if preset.region == "iran" else "🌍"
        table.add_row(
            str(i),
            preset.name,
            ", ".join(preset.servers),
            region_label,
            preset.desc,
        )
    console.print(table)
    console.print(f"[dim]{t.t('list_hint')}[/]")


def show_benchmark(t: Translator, results: List[BenchResult]) -> None:
    table = Table(box=box.ROUNDED, border_style=ACCENT, header_style="bold",
                  title=f"[bold {ACCENT}]{t.t('bench_doing')}[/]")
    table.add_column(t.t("bench_rank"), justify="center", style="bold")
    table.add_column(t.t("bench_name"), style=f"bold {ACCENT2}")
    table.add_column(t.t("bench_primary"), justify="right")
    table.add_column(t.t("bench_secondary"), justify="right")
    table.add_column(t.t("bench_loss"), justify="right")

    for r in results:
        primary = f"{r.primary_ms:6.1f}" if r.primary_ms < 9000 else t.t("bench_timeout")
        secondary = (
            f"{r.secondary_ms:6.1f}"
            if r.secondary_ms is not None and r.secondary_ms < 9000
            else t.t("bench_timeout")
        )
        if r.rank == 1:
            primary = Text(primary, style=f"bold {OK}")
            name = Text(r.preset.name, style=f"bold {OK}")
        else:
            name = r.preset.name
        loss = f"{r.loss_ratio * 100:5.0f}%"
        table.add_row(f"{r.rank}", name, primary, secondary, loss)

    console.print(table)
    if results:
        best = results[0]
        console.print(
            f"[{OK}]★ {t.t('bench_reco')}:[/] [bold {ACCENT2}]{best.preset.name}[/] "
            f"({best.preset.servers[0]}) — {best.primary_ms:.1f} ms"
        )


def show_leak(t: Translator, data: Dict[str, object]) -> None:
    active = data.get("active_resolver")
    configured = data.get("configured") or []
    system_res = data.get("system_resolvers") or []

    table = Table(box=box.SIMPLE_HEAVY, border_style=ACCENT, show_header=False,
                  padding=(0, 2))
    table.add_column(style="bold", justify=t.dir_align())
    table.add_column()
    table.add_row(t.t("leak_active"), str(active) if active else t.t("none"))
    table.add_row(t.t("leak_configured"), ", ".join(configured) or t.t("none"))
    table.add_row(t.t("leak_system"), ", ".join(system_res) or t.t("none"))

    console.print(Panel(table, title=f"[bold]{t.t('leak_title')}[/]",
                        border_style=ACCENT, box=box.ROUNDED, width=70))

    if active and active in configured:
        console.print(f"[{OK}]✔ {t.t('leak_clean')}[/]")
    else:
        console.print(f"[{WARN}]⚠ {t.t('leak_mismatch')}[/]")


def show_interfaces(t: Translator, interfaces: List[str]) -> None:
    table = Table(box=box.ROUNDED, border_style=ACCENT, header_style="bold",
                  title=f"[bold {ACCENT}]{t.t('interfaces_title')}[/]")
    table.add_column("#", justify="center", style="dim")
    table.add_column(t.t("interface"), style=f"bold {ACCENT2}")
    for i, name in enumerate(interfaces, start=1):
        table.add_row(str(i), name)
    console.print(table)


def confirm(question: str) -> bool:
    try:
        answer = input(question + " ").strip().lower()
    except (EOFError, KeyboardInterrupt):
        return False
    return answer in ("y", "yes", "بله", "آره")


def ensure_rich() -> None:
    """Pre-flight check that rich is importable (CLI handles the rest)."""
    try:
        import rich  # noqa: F401
    except ImportError:
        sys.exit(
            "The 'rich' library is required. Install it with:\n"
            "    pip install rich\n"
            "or install the whole project:\n"
            "    pip install -e ."
        )
