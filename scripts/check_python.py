"""Validate Python syntax and (optionally) module imports without running pipelines."""

from __future__ import annotations

import argparse
import importlib
import json
import py_compile
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCAN_DIRS = [ROOT / "src", ROOT / "scripts"]
MODULES_TO_IMPORT = [
    "src.processing.parse_timeline",
    "src.routing.reconstruct",
    "src.routing.audit_journeys",
    "src.animation.basemap",
    "src.animation.preview_frames",
    "src.rendering.render_video",
]


def check_syntax() -> list[str]:
    errors: list[str] = []
    checked = 0
    for directory in SCAN_DIRS:
        if not directory.is_dir():
            continue
        for py_file in sorted(directory.rglob("*.py")):
            checked += 1
            try:
                py_compile.compile(str(py_file), doraise=True)
            except py_compile.PyCompileError as exc:
                errors.append(f"{py_file.relative_to(ROOT)}: {exc.msg}")
    print(f"Syntax checked: {checked} Python file(s)")
    return errors


def check_config_json() -> list[str]:
    cfg_path = ROOT / "config" / "video_config.json"
    if not cfg_path.is_file():
        return ["Missing config/video_config.json"]
    try:
        data = json.loads(cfg_path.read_text(encoding="utf-8"))
        for key in ("video", "basemap", "style"):
            if key not in data:
                return [f"Missing top-level config key: {key}"]
        print("Config JSON validated: config/video_config.json")
        return []
    except json.JSONDecodeError as exc:
        return [f"Invalid JSON in config/video_config.json: {exc}"]


def check_imports() -> list[str]:
    errors: list[str] = []
    sys.path.insert(0, str(ROOT))
    for mod in MODULES_TO_IMPORT:
        try:
            importlib.import_module(mod)
        except Exception as exc:  # noqa: BLE001
            errors.append(f"Import failed for {mod}: {exc}")
    print(f"Imports checked: {len(MODULES_TO_IMPORT)} module(s)")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description="Check Python syntax, config JSON, and optional imports.")
    parser.add_argument("--check-imports", action="store_true", help="Import project modules after checking syntax.")
    args = parser.parse_args()

    errors = check_syntax()
    errors.extend(check_config_json())
    if args.check_imports:
        errors.extend(check_imports())

    if errors:
        for err in errors:
            print(f"ERROR: {err}", file=sys.stderr)
        return 1
    print("Python checks PASSED.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
