"""Check implemented palette pairs against WCAG AA contrast thresholds."""
from __future__ import annotations

import csv
import sys
from pathlib import Path


def luminance(color: str) -> float:
    channels = [int(color[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    linear = [value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4 for value in channels]
    return sum(weight * value for weight, value in zip((0.2126, 0.7152, 0.0722), linear))


def contrast(foreground: str, background: str) -> float:
    high, low = sorted((luminance(foreground), luminance(background)), reverse=True)
    return (high + 0.05) / (low + 0.05)


def main() -> int:
    pairs = Path(__file__).with_name("contrast-pairs.csv")
    failures = []
    with pairs.open(newline="", encoding="utf-8") as source:
        for row in csv.DictReader(source):
            ratio = contrast(row["foreground"], row["background"])
            passed = ratio >= float(row["minimum"])
            print(f"{'PASS' if passed else 'FAIL'} {row['name']}: {ratio:.2f}:1 (min {row['minimum']}:1)")
            if not passed:
                failures.append(row["name"])
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
