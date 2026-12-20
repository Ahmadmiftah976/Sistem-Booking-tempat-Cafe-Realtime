#!/usr/bin/env python3
"""Check foreground/background color pairs against WCAG 2.2 contrast and APCA Lc.

Usage:
  python3 scripts/contrast_audit.py "#767676" "#ffffff"
  python3 scripts/contrast_audit.py --pairs pairs.csv [--min 4.5]

pairs.csv columns: name,fg,bg,kind   (kind = text | large | ui ; header row optional)
Colors: #rgb, #rrggbb, #rrggbbaa (alpha is composited over the background), rgb(r g b).
Exit code 1 if any pair fails its WCAG threshold (or --min when given).
Standard library only.
"""
import argparse
import csv
import re
import sys

THRESHOLDS = {"text": 4.5, "large": 3.0, "ui": 3.0}


def parse_color(value):
    v = value.strip().lower()
    m = re.fullmatch(r"rgba?\(\s*(\d+)[\s,]+(\d+)[\s,]+(\d+)(?:[\s,/]+([\d.]+%?))?\s*\)", v)
    if m:
        r, g, b = (int(m.group(i)) for i in (1, 2, 3))
        a = m.group(4)
        alpha = 1.0 if a is None else (float(a[:-1]) / 100 if a.endswith("%") else float(a))
        return (r, g, b, alpha)
    v = v.lstrip("#")
    if len(v) in (3, 4):
        v = "".join(ch * 2 for ch in v)
    if not re.fullmatch(r"[0-9a-f]{6}([0-9a-f]{2})?", v):
        raise ValueError(f"unsupported color: {value!r}")
    r, g, b = (int(v[i:i + 2], 16) for i in (0, 2, 4))
    alpha = int(v[6:8], 16) / 255 if len(v) == 8 else 1.0
    return (r, g, b, alpha)


def composite(fg, bg):
    """Blend a translucent foreground over an opaque background."""
    r, g, b, a = fg
    return tuple(round(a * c + (1 - a) * bc) for c, bc in zip((r, g, b), bg[:3]))


def wcag_luminance(rgb):
    def lin(c):
        c /= 255
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (lin(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def wcag_ratio(fg, bg):
    l1, l2 = sorted((wcag_luminance(fg), wcag_luminance(bg)), reverse=True)
    return (l1 + 0.05) / (l2 + 0.05)


def apca_lc(txt, bg):
    """APCA-W3 0.0.98G-4g constants. Positive = dark text on light, negative = light on dark."""
    def y(rgb):
        r, g, b = ((c / 255) ** 2.4 for c in rgb)
        val = 0.2126729 * r + 0.7151522 * g + 0.0721750 * b
        return val + (0.022 - val) ** 1.414 if val < 0.022 else val
    yt, yb = y(txt), y(bg)
    if abs(yb - yt) < 0.0005:
        return 0.0
    if yb > yt:
        sapc = (yb ** 0.56 - yt ** 0.57) * 1.14
        out = 0.0 if sapc < 0.1 else sapc - 0.027
    else:
        sapc = (yb ** 0.65 - yt ** 0.62) * 1.14
        out = 0.0 if sapc > -0.1 else sapc + 0.027
    return out * 100


def check(name, fg_s, bg_s, kind, min_ratio):
    bg = parse_color(bg_s)
    if bg[3] < 1:
        raise ValueError(f"{name}: background must be opaque; composite it first")
    fg = composite(parse_color(fg_s), bg)
    ratio = wcag_ratio(fg, bg[:3])
    lc = apca_lc(fg, bg[:3])
    need = min_ratio if min_ratio else THRESHOLDS.get(kind, 4.5)
    ok = ratio + 1e-9 >= need
    aaa = {"text": 7.0, "large": 4.5}.get(kind)
    aaa_s = "" if aaa is None else (" AAA" if ratio >= aaa else "")
    status = "PASS" if ok else "FAIL"
    print(f"{status}  {name:<24} {fg_s:>10} on {bg_s:<10} {ratio:5.2f}:1 (need {need}){aaa_s}  APCA Lc {lc:6.1f}  [{kind}]")
    return ok


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("fg", nargs="?")
    ap.add_argument("bg", nargs="?")
    ap.add_argument("--kind", default="text", choices=sorted(THRESHOLDS))
    ap.add_argument("--pairs", help="CSV file with name,fg,bg,kind")
    ap.add_argument("--min", type=float, help="override the WCAG threshold for every pair")
    args = ap.parse_args()

    rows = []
    if args.pairs:
        with open(args.pairs, newline="") as fh:
            for row in csv.reader(fh):
                if not row or row[0].strip().startswith("#") or row[0].strip().lower() == "name":
                    continue
                name, fg, bg = (c.strip() for c in row[:3])
                kind = row[3].strip() if len(row) > 3 and row[3].strip() else "text"
                rows.append((name, fg, bg, kind))
    elif args.fg and args.bg:
        rows.append(("pair", args.fg, args.bg, args.kind))
    else:
        ap.error("give FG BG or --pairs FILE")

    failures = 0
    for name, fg, bg, kind in rows:
        try:
            if not check(name, fg, bg, kind, args.min):
                failures += 1
        except ValueError as exc:
            print(f"ERROR {exc}")
            failures += 1
    print(f"\n{len(rows) - failures}/{len(rows)} pairs pass.")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
