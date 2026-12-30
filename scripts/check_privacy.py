"""Check tracked Git files for forbidden private artifacts and common secret patterns.

Never prints matched secret values; reports only rule name, file path, and line number.
Note: Regex-based scanning reduces accidental leakage risk but does not guarantee
complete security coverage.
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

FORBIDDEN_EXACT = {
    "Timeline.json",
    "outputs/final/google_maps_timeline_2026.mp4",
}
FORBIDDEN_PREFIXES = (
    "data/intermediate/",
    "data/tiles_cache/",
    "outputs/final/",
    "outputs/previews/",
    "logs/",
    ".venv/",
)
FORBIDDEN_PATTERNS = (
    re.compile(r"(^|/)\.env(\..+)?$"),
    re.compile(r"\.(pem|key)$", flags=re.I),
)

CONTENT_PATTERNS = {
    "google_api_key": re.compile(r"AIza[0-9A-Za-z_-]{35}"),
    "github_token": re.compile(r"gh[pousr]_[0-9A-Za-z]{36}"),
    "aws_access_key": re.compile(r"AKIA[0-9A-Z]{16}"),
    "private_key_block": re.compile(r"-----BEGIN (RSA |EC |DSA |OPENSSH )?PRIVATE KEY-----"),
    "openai_key": re.compile(r"sk-[0-9A-Za-z]{20,}"),
    "hardcoded_secret_assign": re.compile(
        r"""(?i)(password|passwd|api_key|apikey|secret_key|access_token)\s*[:=]\s*['"][^'"]{6,}['"]"""
    ),
    "raw_latlon_decimal": re.compile(r"(?<!\d)-?\d{1,2}\.\d{4,}\s*,\s*-?\d{1,3}\.\d{4,}(?!\d)"),
    "raw_latlon_degree": re.compile(r"\d+\.\d+\s*°\s*,\s*\d+\.\d+"),
    "google_place_id": re.compile(r"\bChIJ[0-9A-Za-z_-]{20,}\b"),
    "mac_address": re.compile(r"\b([0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2}\b"),
    "local_user_path": re.compile(r"C:\\Users\\[^\\\s`<]+"),
}


def get_tracked_files() -> list[str]:
    out = subprocess.check_output(["git", "ls-files"], cwd=ROOT, text=True)
    return [line.strip() for line in out.splitlines() if line.strip()]


def main() -> int:
    errors: list[str] = []
    tracked = get_tracked_files()

    for rel in tracked:
        if rel in FORBIDDEN_EXACT or rel.startswith(FORBIDDEN_PREFIXES):
            errors.append(f"Forbidden tracked path: {rel}")
            continue
        if any(pat.search(rel) for pat in FORBIDDEN_PATTERNS):
            errors.append(f"Forbidden sensitive file type tracked: {rel}")
            continue

        path = ROOT / rel
        if not path.is_file():
            continue
        # Skip self so regex definitions do not trigger false positives
        if rel == "scripts/check_privacy.py":
            continue
        if rel == "scripts/validate_docs.py":
            continue

        text = path.read_text(encoding="utf-8", errors="ignore")
        for rule, pat in CONTENT_PATTERNS.items():
            for line_no, line in enumerate(text.splitlines(), 1):
                if pat.search(line):
                    errors.append(f"Pattern [{rule}] matched at {rel}:{line_no} (value redacted)")

    print(f"Privacy & secret scan checked: {len(tracked)} tracked file(s)")
    if errors:
        for err in errors:
            print(f"ERROR: {err}", file=sys.stderr)
        return 1
    print("Privacy & secret scan PASSED.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
