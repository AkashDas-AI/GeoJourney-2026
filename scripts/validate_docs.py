"""Validate README structure, internal links, docs completeness, and docs privacy."""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REQUIRED_DOCS = [
    "INDEX.md",
    "PROJECT_OVERVIEW.md",
    "DATA_ACQUISITION_AND_PROVENANCE.md",
    "ARCHITECTURE_AND_DATA_FLOW.md",
    "GEOSPATIAL_PROCESSING_AND_ROUTING.md",
    "PRIVACY_AND_GEOMETRY_CLIPPING.md",
    "BASEMAP_AND_TERRAIN_PIPELINE.md",
    "ANIMATION_AND_VIDEO_RENDERING.md",
    "ENVIRONMENT_AND_CONFIGURATION.md",
    "DEVELOPMENT_LOG_AND_DEBUGGING.md",
    "QUALITY_ASSURANCE_AND_FINAL_OUTPUT.md",
]

PRIVACY_PATTERNS = {
    "local_user_path": re.compile(r"C:\\Users\\[^\\\s`<]+"),
    "raw_latlon_decimal": re.compile(r"(?<!\d)-?\d{1,2}\.\d{4,}\s*,\s*-?\d{1,3}\.\d{4,}(?!\d)"),
    "raw_latlon_degree": re.compile(r"\d+\.\d+\s*°\s*,\s*\d+\.\d+"),
    "google_place_id": re.compile(r"\bChIJ[0-9A-Za-z_-]{20,}\b"),
}


def slugify(heading: str) -> str:
    s = heading.strip().lower()
    s = re.sub(r"[^a-z0-9\s-]", "", s)
    return re.sub(r"\s+", "-", s)


def main() -> int:
    errors: list[str] = []
    docs_dir = ROOT / "docs"
    readme_path = ROOT / "README.md"

    if not readme_path.is_file():
        errors.append("Missing README.md")
        print("\n".join(errors), file=sys.stderr)
        return 1

    # 1. Required docs exist and follow FULL_UPPERCASE naming
    for name in REQUIRED_DOCS:
        if not (docs_dir / name).is_file():
            errors.append(f"Missing required doc: docs/{name}")
    doc_files = sorted(docs_dir.glob("*.md"))
    for df in doc_files:
        if not re.fullmatch(r"[A-Z_]+\.md", df.name):
            errors.append(f"Doc filename must be FULL UPPERCASE without numbers: docs/{df.name}")

    # 2. README ToC heading anchor validation
    readme_text = readme_path.read_text(encoding="utf-8")
    headings = re.findall(r"^##\s+(.+)$", readme_text, flags=re.M)
    valid_anchors = {slugify(h) for h in headings}
    toc_anchors = re.findall(r"\]\(#([^)]+)\)", readme_text)
    for anchor in toc_anchors:
        if anchor not in valid_anchors:
            errors.append(f"Broken README ToC anchor: #{anchor}")

    # 3. Relative docs links in README.md
    for rel in sorted(set(re.findall(r"\]\((docs/[^)#]+)\)", readme_text))):
        if not (ROOT / rel).is_file():
            errors.append(f"Broken relative link in README.md: {rel}")

    # 4. Privacy check across README.md and docs/*.md
    for target in [readme_path, *doc_files]:
        text = target.read_text(encoding="utf-8")
        rel = target.relative_to(ROOT)
        for rule, pat in PRIVACY_PATTERNS.items():
            for line_no, line in enumerate(text.splitlines(), 1):
                if pat.search(line):
                    errors.append(f"Privacy finding [{rule}] in {rel}:{line_no}")

    print(f"Docs checked: {len(doc_files)} file(s), {len(toc_anchors)} README ToC anchor(s)")
    if errors:
        for err in errors:
            print(f"ERROR: {err}", file=sys.stderr)
        return 1
    print("Documentation validation PASSED.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
