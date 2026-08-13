"""Utility helpers: process execution, privilege handling, config storage."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

from . import APP_NAME


# --------------------------------------------------------------------------- #
# Exceptions
# --------------------------------------------------------------------------- #
class VyrError(Exception):
    """Base error for Vyr-DNS."""


class ToolNotFound(VyrError):
    """A required system tool is not installed."""


class PermissionDenied(VyrError):
    """The operation needs administrator/root privileges."""


class CommandError(VyrError):
    """A system command failed."""


class NoBackend(VyrError):
    """No supported DNS backend could be detected."""


# --------------------------------------------------------------------------- #
# Environment helpers
# --------------------------------------------------------------------------- #
def is_root() -> bool:
    """Return True if the process is running with root/admin privileges."""
    if os.name == "posix":
        try:
            return os.geteuid() == 0
        except AttributeError:
            return False
    # Windows: assume admin if we can write to a privileged location is too
    # expensive here; callers handle Windows separately via netsh errors.
    return False


def has_sudo() -> bool:
    return shutil.which("sudo") is not None


def which(prog: str) -> Optional[str]:
    return shutil.which(prog)


def platform_name() -> str:
    if sys.platform.startswith("linux"):
        return "linux"
    if sys.platform == "win32":
        return "windows"
    if sys.platform == "darwin":
        return "macos"
    return sys.platform


# --------------------------------------------------------------------------- #
# Command execution
# --------------------------------------------------------------------------- #
def run(
    cmd: List[str],
    *,
    sudo: bool = False,
    check: bool = False,
    timeout: float = 30.0,
    input_text: Optional[str] = None,
) -> subprocess.CompletedProcess:
    """Run a command, optionally with sudo, returning the completed process.

    Raises VyrError subclasses with friendly messages when things go wrong.
    """
    full = list(cmd)
    used_sudo = False
    if sudo and not is_root():
        if has_sudo():
            full = ["sudo", "-n"] + full
            used_sudo = True
        else:
            raise PermissionDenied(
                "This action needs root privileges and 'sudo' is not installed."
            )
    try:
        proc = subprocess.run(
            full,
            capture_output=True,
            text=True,
            timeout=timeout,
            input=input_text,
        )
    except FileNotFoundError:
        raise ToolNotFound(f"Required command not found: {cmd[0]!r}")
    except subprocess.TimeoutExpired:
        raise CommandError(f"Command timed out: {' '.join(full)}")

    if check and proc.returncode != 0:
        err = (proc.stderr or proc.stdout or "").strip()
        low = err.lower()
        permission_markers = (
            "permission denied",
            "requires root",
            "access is denied",
            "operation requires elevation",
            "you need to be root",
            "sudo",
            "not permitted",
        )
        if any(m in low for m in permission_markers):
            if used_sudo:
                hint = "sudo was attempted non-interactively but was refused."
            else:
                hint = (
                    "Re-run this command as root/Administrator, or use the "
                    "--sudo flag to try 'sudo -n'."
                )
            raise PermissionDenied(f"{err or 'Permission denied.'}\n{hint}")
        raise CommandError(err or f"Command failed: {' '.join(full)}")

    return proc


# --------------------------------------------------------------------------- #
# Config / backup storage
# --------------------------------------------------------------------------- #
def config_dir() -> Path:
    base = os.environ.get("VYR_CONFIG_DIR")
    if base:
        path = Path(base)
    else:
        path = Path.home() / ".config" / APP_NAME.lower().replace(" ", "-")
    return path


def backup_file() -> Path:
    return config_dir() / "backup.json"


def save_backup(data: Dict[str, Any]) -> None:
    cfg = config_dir()
    cfg.mkdir(parents=True, exist_ok=True)
    backup_file().write_text(json.dumps(data, indent=2, ensure_ascii=False))


def load_backup() -> Optional[Dict[str, Any]]:
    bf = backup_file()
    if not bf.exists():
        return None
    try:
        return json.loads(bf.read_text())
    except (json.JSONDecodeError, OSError):
        return None


def clear_backup() -> None:
    bf = backup_file()
    if bf.exists():
        bf.unlink()
