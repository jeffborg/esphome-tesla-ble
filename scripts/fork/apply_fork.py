#!/usr/bin/env python3
"""Point this checkout at the jeffborg forks (idempotent).

Run after merging an upstream yoziru/esphome-tesla-ble release (the
``fork-sync-upstream.yml`` workflow does). It rewrites:

* the tesla-ble library source/ref (packages/board.yml, CI) to
  jeffborg/tesla-ble ``<upstream lib ref>-power.N`` -- the fork that decodes
  the low power / keep accessory power state;
* the external component and dashboard import URLs to jeffborg/esphome-tesla-ble.

The power-mode switches themselves are ordinary code merged from git history.

Usage: apply_fork.py [--lib-ref vX.Y.Z-power.N]
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
UPSTREAM_OWNER = "yoziru"
FORK_OWNER = "jeffborg"
LIB_FORK_URL = f"https://github.com/{FORK_OWNER}/tesla-ble.git"

BOARD = ROOT / "packages" / "board.yml"
CI = ROOT / ".github" / "workflows" / "ci.yml"
EXTERNAL_COMPONENTS = ROOT / "packages" / "external_components.dashboard.yml"
DASHBOARD_IMPORTS = sorted(ROOT.glob("tesla-ble*.yml"))


def _sub_once(text: str, pattern: str, repl: str, path: Path) -> str:
    new, count = re.subn(pattern, repl, text, flags=re.MULTILINE)
    if count != 1:
        sys.exit(f"apply_fork: expected 1 match for {pattern!r} in {path}, got {count}")
    return new


def _write(path: Path, text: str) -> None:
    if path.read_text() != text:
        path.write_text(text)
        print(f"apply_fork: updated {path.relative_to(ROOT)}")


def current_lib_ref() -> str:
    match = re.search(r"^\s+ref: (v[\w.-]+)$", BOARD.read_text(), re.MULTILINE)
    if match is None:
        sys.exit("apply_fork: tesla-ble ref not found in packages/board.yml")
    return match.group(1)


def resolve_lib_ref() -> str:
    """Newest jeffborg/tesla-ble ``<base>-power.N`` tag for the pinned base."""
    base = re.sub(r"-power\.\d+$", "", current_lib_ref())
    out = subprocess.run(
        ["git", "ls-remote", "--tags", LIB_FORK_URL, f"{base}-power.*"],
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    numbers = [int(n) for n in re.findall(rf"refs/tags/{re.escape(base)}-power\.(\d+)$", out, re.M)]
    if not numbers:
        sys.exit(
            f"apply_fork: no {base}-power.N tag on {LIB_FORK_URL}; "
            "sync the tesla-ble fork to that release first"
        )
    return f"{base}-power.{max(numbers)}"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--lib-ref", help="tesla-ble fork ref (default: newest -power.N tag)")
    args = parser.parse_args()
    lib_ref = args.lib_ref or resolve_lib_ref()

    board = BOARD.read_text()
    board = _sub_once(board, r"^(\s+source: ).*tesla-ble\.git$", rf"\g<1>{LIB_FORK_URL}", BOARD)
    board = _sub_once(board, r"^(\s+ref: )v[\w.-]+$", rf"\g<1>{lib_ref}", BOARD)
    _write(BOARD, board)

    ci = CI.read_text()
    ci = _sub_once(ci, r"^(\s+repository: )\w+/tesla-ble$", rf"\g<1>{FORK_OWNER}/tesla-ble", CI)
    ci = _sub_once(
        ci, r"^(\s+ref: )v[\w.-]+(\n\s+path: tesla-ble-library)$", rf"\g<1>{lib_ref}\2", CI
    )
    _write(CI, ci)

    upstream_repo = f"{UPSTREAM_OWNER}/esphome-tesla-ble"
    fork_repo = f"{FORK_OWNER}/esphome-tesla-ble"
    for path in [EXTERNAL_COMPONENTS, *DASHBOARD_IMPORTS]:
        _write(path, path.read_text().replace(upstream_repo, fork_repo))

    print(f"apply_fork: tesla-ble -> {lib_ref}")


if __name__ == "__main__":
    main()
