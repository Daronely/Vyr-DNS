"""Command-line interface for Vyr-DNS."""

from __future__ import annotations

import argparse
import sys
from typing import List, Optional

from . import __version__, APP_NAME
from .manager import DNSManager
from .presets import get_preset, ordered_presets, split_servers, Preset
from .utils import (
    VyrError,
    PermissionDenied,
    ToolNotFound,
    CommandError,
)
from . import ui


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="vyrdns",
        description=f"{APP_NAME} — a beautiful, practical DNS changer.",
        epilog="Examples:\n"
               "  vyrdns status                     # show current DNS\n"
               "  vyrdns apply shecan               # apply a preset\n"
               "  vyrdns apply 1.1.1.1 1.0.0.1      # apply custom servers\n"
               "  vyrdns benchmark --top 10         # find the fastest DNS\n"
               "  vyrdns auto                       # auto-pick & apply fastest\n"
               "  vyrdns restore                    # undo changes\n"
               "  vyrdns leak                       # check for DNS leaks\n",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--version", action="version",
                        version=f"{APP_NAME} v{__version__}")
    parser.add_argument("--lang", choices=["en", "fa"], default=None,
                        help="UI language / زبان رابط: en, fa")
    parser.add_argument("--no-color", action="store_true",
                        help="Disable colored output.")

    sub = parser.add_subparsers(dest="command")

    # status
    p = sub.add_parser("status", help="Show the current DNS configuration.")
    p.add_argument("-i", "--interface", help="Network interface to inspect.")

    # apply
    p = sub.add_parser("apply", help="Apply a preset or custom DNS servers.")
    p.add_argument("target", nargs="+",
                   help="Preset id/name or IP addresses (e.g. shecan / 1.1.1.1 1.0.0.1).")
    p.add_argument("-i", "--interface", help="Network interface to change.")
    p.add_argument("--no-backup", action="store_true",
                   help="Do not save the current DNS before changing.")

    # restore
    p = sub.add_parser("restore", help="Restore the previous DNS or DHCP.")
    p.add_argument("-i", "--interface", help="Network interface to restore.")

    # auto
    p = sub.add_parser("auto", help="Auto-select & apply the fastest DNS.")
    p.add_argument("-i", "--interface", help="Network interface to change.")
    p.add_argument("-s", "--samples", type=int, default=3,
                   help="Query samples per server (default: 3).")
    p.add_argument("--region", choices=["all", "iran"], default="all",
                   help="Limit the candidate pool to a region.")
    p.add_argument("--no-backup", action="store_true",
                   help="Do not save the current DNS before changing.")

    # benchmark
    p = sub.add_parser("benchmark", help="Measure latency of DNS presets.")
    p.add_argument("-s", "--samples", type=int, default=3,
                   help="Query samples per server (default: 3).")
    p.add_argument("--top", type=int, default=None,
                   help="Only benchmark the top N presets.")
    p.add_argument("--region", choices=["all", "iran"], default="all",
                   help="Limit candidates to a region.")

    # leak
    p = sub.add_parser("leak", help="Check for DNS leaks (which resolver answers).")
    p.add_argument("servers", nargs="*",
                   help="Optional: check these specific servers instead of system.")

    # list
    sub.add_parser("list", help="List all available DNS presets.")

    # interfaces
    sub.add_parser("interfaces", help="List detected network interfaces.")

    # flush
    sub.add_parser("flush", help="Flush the local DNS cache.")

    # interactive
    sub.add_parser("interactive", help="Launch the interactive menu.")

    return parser


def _resolve_targets(targets: List[str]) -> List[str]:
    """Turn CLI targets (preset id/name or IPs) into a list of IPs."""
    if len(targets) == 1 and not targets[0][0].isdigit() and not _looks_like_ip(targets[0]):
        try:
            preset = get_preset(targets[0])
            return list(preset.servers)
        except KeyError:
            raise VyrError(f"{ui.Translator('en').t('not_found')}: {targets[0]!r}")
    servers = split_servers(" ".join(targets))
    return servers


def _looks_like_ip(value: str) -> bool:
    return any(ch.isdigit() for ch in value) and (":" in value or "." in value)


def _get_lang(args) -> str:
    if args.lang:
        return args.lang
    env = None
    import os
    env = os.environ.get("VYR_LANG")
    if env in ("en", "fa"):
        return env
    return "en"


def _presets_for_region(region: str) -> List[Preset]:
    presets = ordered_presets()
    if region == "iran":
        presets = [p for p in presets if p.region == "iran"]
    return presets


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.no_color:
        ui.console.no_color = True

    lang = _get_lang(args)
    t = ui.Translator(lang)

    # Pre-command banner
    ui.show_banner()

    if args.command is None:
        ui.show_welcome(t)
        parser.print_help()
        return 0

    try:
        manager = DNSManager()
    except VyrError as exc:
        ui.error(str(exc))
        return 1
    except RuntimeError as exc:
        ui.error(str(exc))
        return 1

    handler = {
        "status": _cmd_status,
        "apply": _cmd_apply,
        "restore": _cmd_restore,
        "auto": _cmd_auto,
        "benchmark": _cmd_benchmark,
        "leak": _cmd_leak,
        "list": _cmd_list,
        "interfaces": _cmd_interfaces,
        "flush": _cmd_flush,
        "interactive": _cmd_interactive,
    }.get(args.command)

    try:
        if handler is None:
            parser.print_help()
            return 0
        return handler(args, manager, t)
    except PermissionDenied as exc:
        ui.error(f"{t.t('requires_root')}\n{exc}")
        return 3
    except ToolNotFound as exc:
        ui.error(str(exc))
        return 4
    except CommandError as exc:
        ui.error(str(exc))
        return 5
    except VyrError as exc:
        ui.error(str(exc))
        return 2
    except KeyboardInterrupt:
        ui.warn("Interrupted.")
        return 130


# --------------------------------------------------------------------------- #
# Command implementations
# --------------------------------------------------------------------------- #
def _cmd_status(args, manager: DNSManager, t: ui.Translator) -> int:
    status = manager.status(args.interface)
    ui.show_status(t, status)
    return 0


def _cmd_apply(args, manager: DNSManager, t: ui.Translator) -> int:
    servers = _resolve_targets(args.target)
    ui.info(f"{t.t('detected')}: {manager.backend.label}")
    iface, preset = manager.apply(servers, interface=args.interface,
                                  save=not args.no_backup)
    if not args.no_backup:
        ui.info(t.t("backup_saved"))
    ui.success(f"{t.t('apply_ok')} — {preset.name} ({', '.join(servers)})")
    ui.info(f"{t.t('apply_hint')} ({t.t('interface')}: {iface})")
    ui.show_status(t, manager.status(iface))
    return 0


def _cmd_restore(args, manager: DNSManager, t: ui.Translator) -> int:
    iface, restored = manager.restore(args.interface)
    if restored:
        ui.success(f"{t.t('restore_prev')}: {', '.join(restored)}")
    else:
        ui.success(t.t("restore_dhcp"))
    ui.show_status(t, manager.status(iface))
    return 0


def _cmd_auto(args, manager: DNSManager, t: ui.Translator) -> int:
    ui.info(t.t("auto_doing"))
    candidates = _presets_for_region(args.region)
    results = manager.benchmark(candidates, samples=args.samples)
    if not results:
        ui.error(t.t("not_found"))
        return 2
    best = results[0]
    ui.show_benchmark(t, results[:10])
    iface, preset = manager.apply(list(best.preset.servers),
                                 interface=args.interface,
                                 save=not args.no_backup)
    ui.success(f"{t.t('auto_done')}: {best.preset.name} ({best.preset.servers[0]})")
    ui.show_status(t, manager.status(iface))
    return 0


def _cmd_benchmark(args, manager: DNSManager, t: ui.Translator) -> int:
    candidates = _presets_for_region(args.region)
    if args.top:
        candidates = candidates[: args.top]
    ui.info(t.t("bench_doing"))
    results = manager.benchmark(candidates, samples=args.samples)
    ui.show_benchmark(t, results)
    return 0


def _cmd_leak(args, manager: DNSManager, t: ui.Translator) -> int:
    servers = split_servers(" ".join(args.servers)) if args.servers else None
    data = manager.leak_check(servers)
    ui.show_leak(t, data)
    return 0


def _cmd_list(args, manager: DNSManager, t: ui.Translator) -> int:
    ui.show_presets(t)
    return 0


def _cmd_interfaces(args, manager: DNSManager, t: ui.Translator) -> int:
    ifaces = manager.backend.get_interfaces()
    ui.show_interfaces(t, ifaces)
    return 0


def _cmd_flush(args, manager: DNSManager, t: ui.Translator) -> int:
    try:
        manager.backend.flush_cache()
        ui.success(t.t("cache_flush_ok"))
        return 0
    except VyrError:
        ui.error(t.t("cache_fail"))
        return 5


def _cmd_interactive(args, manager: DNSManager, t: ui.Translator) -> int:
    from .interactive import run_interactive
    return run_interactive(manager, t)


if __name__ == "__main__":
    sys.exit(main())
