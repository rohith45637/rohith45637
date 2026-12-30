"""Validate Obsidian Copper SVG 3-color compliance and README links."""

from __future__ import annotations

import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT / "assets"
README_PATH = ROOT / "README.md"

ALLOWED_HEX = {"#151515", "#C58B62", "#E5E7EB"}
FORBIDDEN_TAGS = {
    "lineargradient",
    "radialgradient",
    "pattern",
    "filter",
    "fegaussianblur",
    "fedropshadow",
    "feoffset",
    "feblend",
    "style",
    "script",
    "foreignobject",
    "animate",
    "animatetransform",
    "animatemotion",
    "set",
    "image",
}
COLOR_ATTRS = {"fill", "stroke", "color", "stop-color", "flood-color", "lighting-color"}
FORBIDDEN_ATTRS = {"opacity", "fill-opacity", "stroke-opacity", "stop-opacity", "filter"}
HEX_RE = re.compile(r"#[0-9a-fA-F]{3,8}\b")
FUNC_COLOR_RE = re.compile(r"\b(rgb|rgba|hsl|hsla|url)\s*\(", re.IGNORECASE)
REL_SRC_RE = re.compile(r'(?:src|href)=["\'](\./[^"\']+)["\']|\]\((\./[^)]+)\)')
FORBIDDEN_README_PATTERNS = [
    "7.92",
    "YOUR_USERNAME",
    "github-readme-stats",
    "streak-stats",
]


def local_tag(tag: str) -> str:
    return tag.split("}", 1)[1] if "}" in tag else tag


def validate_svg(svg_path: Path) -> list[str]:
    issues: list[str] = []
    raw = svg_path.read_text(encoding="utf-8")
    try:
        root = ET.parse(svg_path).getroot()
    except ET.ParseError as exc:
        return [f"{svg_path.name}: XML ParseError: {exc}"]

    if local_tag(root.tag).lower() != "svg":
        issues.append(f"{svg_path.name}: Root tag is {root.tag}, expected svg")

    vb = root.attrib.get("viewBox", "")
    parts = vb.strip().split()
    vb_nums: list[float] | None = None
    if len(parts) != 4:
        issues.append(f"{svg_path.name}: Invalid or missing viewBox '{vb}'")
    else:
        try:
            vb_nums = [float(p) for p in parts]
        except ValueError:
            issues.append(f"{svg_path.name}: Non-numeric viewBox '{vb}'")

    has_bg = False
    for elem in root.iter():
        tname = local_tag(elem.tag).lower()
        if tname in FORBIDDEN_TAGS:
            issues.append(f"{svg_path.name}: Forbidden tag <{tname}>")

        for attr, val in elem.attrib.items():
            kl = local_tag(attr).lower()
            v = val.strip()
            if kl in FORBIDDEN_ATTRS:
                issues.append(f"{svg_path.name}: Forbidden attr {attr}='{v}'")
            if FUNC_COLOR_RE.search(v):
                issues.append(f"{svg_path.name}: Forbidden color function in {attr}='{v}'")
            if kl in COLOR_ATTRS and v.lower() != "none":
                if not re.fullmatch(r"#[0-9a-fA-F]{6}", v) or v.upper() not in ALLOWED_HEX:
                    issues.append(f"{svg_path.name}: Unauthorized color {attr}='{v}'")

        if tname == "rect" and vb_nums is not None:
            try:
                rx = float(elem.attrib.get("x", 0))
                ry = float(elem.attrib.get("y", 0))
                rw = float(elem.attrib.get("width", 0))
                rh = float(elem.attrib.get("height", 0))
                if (
                    rx == vb_nums[0]
                    and ry == vb_nums[1]
                    and rw == vb_nums[2]
                    and rh == vb_nums[3]
                    and elem.attrib.get("fill", "").upper() == "#151515"
                ):
                    has_bg = True
                if (
                    rx < vb_nums[0] - 0.1
                    or ry < vb_nums[1] - 0.1
                    or rx + rw > vb_nums[0] + vb_nums[2] + 0.1
                    or ry + rh > vb_nums[1] + vb_nums[3] + 0.1
                ):
                    issues.append(f"{svg_path.name}: <rect> exceeds viewBox {vb}")
            except ValueError:
                pass

    if not has_bg:
        issues.append(f"{svg_path.name}: Missing full-bleed #151515 background <rect>")

    for match in HEX_RE.findall(raw):
        if match.upper() not in ALLOWED_HEX:
            issues.append(f"{svg_path.name}: Unauthorized hex {match}")

    return issues


def validate_readme() -> list[str]:
    issues: list[str] = []
    if not README_PATH.exists():
        return ["README.md is missing"]

    text = README_PATH.read_text(encoding="utf-8")
    for pattern in FORBIDDEN_README_PATTERNS:
        if pattern in text:
            issues.append(f"README.md contains forbidden/unverified pattern: {pattern}")

    for m in REL_SRC_RE.finditer(text):
        rel = m.group(1) or m.group(2)
        target = (ROOT / rel).resolve()
        if not target.exists():
            issues.append(f"README.md broken relative link: {rel}")

    return issues


def main() -> int:
    svgs = sorted(ASSETS_DIR.rglob("*.svg"))
    if not svgs:
        print("No SVG files found in assets/", file=sys.stderr)
        return 1

    all_issues: list[str] = []
    for svg in svgs:
        all_issues.extend(validate_svg(svg))
    all_issues.extend(validate_readme())

    if all_issues:
        for iss in all_issues:
            print(f"FAIL: {iss}", file=sys.stderr)
        return 1

    print(f"PASS: {len(svgs)} SVGs strictly 3-color compliant; README links and content verified.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
