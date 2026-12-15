"""Contrast ratio of every text colour on every background it sits on, read from tokens.css.

Uses the WCAG 2.x formula (relative luminance, (L1 + 0.05) / (L2 + 0.05)). Run: python scripts/contrast.py
"""
import re
from pathlib import Path

TOKENS = Path(__file__).resolve().parents[1] / "src" / "static" / "css" / "tokens.css"
colours = dict(re.findall(r"--([\w-]+):\s*(#[0-9A-Fa-f]{6})", TOKENS.read_text(encoding="utf-8")))

# (text token, background token): every pair the CSS actually uses for text.
PAIRS = [("text", "bg"), ("text", "surface"), ("text-strong", "bg"), ("text-strong", "surface"),
         ("text-strong", "selected"), ("text-muted", "bg"), ("text-muted", "surface"),
         ("owed", "bg"), ("owed", "surface"), ("owe", "bg"), ("owe", "surface"), ("bg", "owed")]


def luminance(hex_colour: str) -> float:
    channels = [int(hex_colour[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    r, g, b = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def ratio(fg: str, bg: str) -> float:
    light, dark = sorted((luminance(fg), luminance(bg)), reverse=True)
    return (light + 0.05) / (dark + 0.05)


if __name__ == "__main__":
    for fg, bg in PAIRS:
        r = ratio(colours[fg], colours[bg])
        print(f"{fg:12} on {bg:9} {r:5.2f}:1  {'ok' if r >= 4.5 else 'BELOW 4.5'}")
