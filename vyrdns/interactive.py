"""Interactive menu loop for Vyr-DNS."""

from __future__ import annotations

from typing import List, Optional

from rich.table import Table
from rich import box

from . import ui
from .manager import DNSManager
from .presets import ordered_presets, split_servers, Preset
from .utils import VyrError


def _prompt(label: str) -> Optional[str]:
    try:
        value = input(label + " ").strip()
    except (EOFError, KeyboardInterrupt):
        return None
    return value or None


_MENU_ITEMS = [
    ("1", ("Status", "Show current DNS configuration"),
          ("وضعیت", "نمایش پیکربندی فعلی DNS")),
    ("2", ("List presets", "Show all available DNS presets"),
          ("فهرست پریست‌ها", "نمایش همهٔ پریست‌های DNS")),
    ("3", ("Apply preset", "Change DNS using a preset or custom IPs"),
          ("اعمال پریست", "تغییر DNS با پریست یا IP دلخواه")),
    ("4", ("Auto-select fastest", "Benchmark and apply the fastest DNS"),
          ("انتخاب خودکار سریع‌ترین", "بنچمارک و اعمال سریع‌ترین DNS")),
    ("5", ("Benchmark", "Compare latency of all presets"),
          ("بنچمارک", "مقایسهٔ سرعت همهٔ پریست‌ها")),
    ("6", ("Restore", "Undo changes / back to DHCP"),
          ("بازیابی", "برگشت تغییرات / بازگشت به DHCP")),
    ("7", ("Leak check", "See which resolver is answering"),
          ("بررسی نشت", "مشاهدهٔ رزولوری که پاسخ می‌دهد")),
    ("8", ("Flush cache", "Clear the local DNS cache"),
          ("پاک‌کردن کش", "پاک‌کردن کش DNS سیستم")),
    ("9", ("Interfaces", "List network interfaces"),
          ("رابط‌های شبکه", "فهرست رابط‌های شبکه")),
    ("q", ("Quit", "Exit the program"),
          ("خروج", "خروج از برنامه")),
]


def _menu_table(t: ui.Translator) -> Table:
    fa = t.lang == ui.FA
    title = "منو" if fa else "Menu"
    action_h = "عملیات" if fa else "Action"
    desc_h = "توضیحات" if fa else "Description"
    table = Table(box=box.ROUNDED, border_style=ui.ACCENT, header_style="bold",
                  title=f"[bold {ui.ACCENT}]{title}[/]")
    table.add_column("", justify="center", style="bold")
    table.add_column(action_h, style=f"bold {ui.ACCENT2}")
    table.add_column(desc_h)
    for key, en, fa_text in _MENU_ITEMS:
        action, desc = fa_text if fa else en
        table.add_row(key, action, desc)
    return table


def _show_presets_short(t: ui.Translator, presets: List[Preset]) -> None:
    table = Table(box=box.ROUNDED, border_style=ui.ACCENT, header_style="bold")
    table.add_column("#", justify="center", style="dim")
    table.add_column("Preset", style=f"bold {ui.ACCENT2}")
    table.add_column("Servers", no_wrap=True)
    for i, p in enumerate(presets, start=1):
        table.add_row(str(i), p.name, ", ".join(p.servers))
    ui.console.print(table)


def run_interactive(manager: DNSManager, t: ui.Translator) -> int:
    ui.info(f"{t.t('detected')}: {manager.backend.label}")
    while True:
        ui.console.print()
        ui.console.print(_menu_table(t))
        choice = _prompt("›")
        if choice is None or choice.lower() in ("q", "quit", "exit", "خروج"):
            return 0

        if choice == "1":
            ui.show_status(t, manager.status())

        elif choice == "2":
            ui.show_presets(t)

        elif choice == "3":
            _show_presets_short(t, ordered_presets())
            raw = _prompt("شناسه/نام پریست یا IPها ›" if t.lang == ui.FA else "Preset id/name or IPs ›")
            if not raw:
                continue
            try:
                servers = _resolve_servers(raw)
            except VyrError as exc:
                ui.error(str(exc))
                continue
            try:
                iface, preset = manager.apply(servers)
                ui.success(f"{t.t('apply_ok')} — {preset.name} ({', '.join(servers)})")
                ui.show_status(t, manager.status(iface))
            except Exception as exc:  # surfaced as VyrError by callers
                ui.error(str(exc))

        elif choice == "4":
            ui.info(t.t("auto_doing"))
            results = manager.benchmark(ordered_presets(), samples=3)
            ui.show_benchmark(t, results[:10])
            if results:
                best = results[0]
                q = "سریع‌ترین سرور اعمال شود؟ [y/N]" if t.lang == ui.FA else "Apply the fastest server now? [y/N]"
                if ui.confirm(q):
                    iface, preset = manager.apply(list(best.preset.servers))
                    ui.success(f"{t.t('auto_done')}: {best.preset.name}")
                    ui.show_status(t, manager.status(iface))

        elif choice == "5":
            ui.info(t.t("bench_doing"))
            results = manager.benchmark(ordered_presets(), samples=3)
            ui.show_benchmark(t, results)

        elif choice == "6":
            iface, restored = manager.restore()
            if restored:
                ui.success(f"{t.t('restore_prev')}: {', '.join(restored)}")
            else:
                ui.success(t.t("restore_dhcp"))
            ui.show_status(t, manager.status(iface))

        elif choice == "7":
            ui.show_leak(t, manager.leak_check())

        elif choice == "8":
            try:
                manager.backend.flush_cache()
                ui.success(t.t("cache_flush_ok"))
            except Exception as exc:
                ui.error(f"{t.t('cache_fail')}: {exc}")

        elif choice == "9":
            ui.show_interfaces(t, manager.backend.get_interfaces())

        else:
            ui.warn("Unknown option — try 1..9 or q.")


def _resolve_servers(raw: str) -> List[str]:
    tokens = raw.strip().split()
    if len(tokens) == 1 and not any(ch.isdigit() for ch in tokens[0]):
        from .presets import get_preset
        try:
            return list(get_preset(tokens[0]).servers)
        except KeyError:
            raise VyrError(f"Preset not found: {tokens[0]!r}")
    return split_servers(raw)
