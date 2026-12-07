#!/usr/bin/env python3
"""
Rule-based baseline for the LLM evaluation.

Deliberately simple: word-boundary regex matching, one pattern set per label.
It exists so the language model's contribution can be separated from what a
regular expression already achieves.

Used by evaluate.py; can also be run alone to see its output on any CSV of
titles.

    python3 keyword_baseline.py --input declarations_clean.csv --limit 40
"""

import argparse
import re

LABELS = ["flood", "flashFlood", "heavyRain", "hurricane", "tornado",
          "severeStorm", "winterStorm", "fire", "debrisFlow",
          "damLeveeBreak", "earthquake", "drought", "other"]

# Word boundaries throughout. Two traps the corpus contains:
#   - \bDAM\b must not catch "DAMAGE";   "WATER MAIN BREAK" is not a levee.
#   - "RESERVOIR FIRE" is a wildfire named after a place, not a dam event.
RULES = {
    "flashFlood":    r"\bFLASH\s*FLOOD(S|ING)?\b",
    "flood":         r"\bFLOOD(S|ING|ED)?\b",
    "heavyRain":     r"\b(HEAVY|EXCESSIVE|TORRENTIAL|RECORD)\s+RAIN(S|FALL|STORMS?)?\b",
    "hurricane":     r"\b(HURRICANE|TYPHOON|TROPICAL\s+(STORM|DEPRESSION|CYCLONE))\b",
    "tornado":       r"\bTORNADO(ES|S)?\b",
    "severeStorm":   r"\b(SEVERE\s+(STORM|THUNDERSTORM|WEATHER)|THUNDERSTORM|"
                     r"STRAIGHT[- ]LINE\s+WIND|HIGH\s+WIND|WIND\s*STORM|"
                     r"COASTAL\s+STORM|HAIL)(S|ING)?\b",
    "winterStorm":   r"\b(WINTER\s+STORM|SNOW\s*STORM|SNOWFALL|SNOW|BLIZZARD|"
                     r"ICE\s+STORM|ICING|SLEET|FREEZ(E|ING)|FROST)(S)?\b",
    "fire":          r"\b(WILD\s*FIRE|FIRE|FIRESTORM)(S)?\b",
    "debrisFlow":    r"\b(MUD\s*SLIDE|MUD\s*FLOW|LAND\s*SLIDE|ROCK\s*SLIDE|"
                     r"DEBRIS\s+FLOW|SLIDE)(S)?\b",
    # failure word and structure word must BOTH be present, in either order
    "damLeveeBreak": r"(\b(DAM|LEVEE|DIKE|SPILLWAY)S?\b.*\b(BREAK|BREACH|FAIL(URE|ED)?|COLLAPSE)\b"
                     r"|\b(BREAK|BREACH|FAIL(URE|ED)?|COLLAPSE)\b.*\b(DAM|LEVEE|DIKE|SPILLWAY)S?\b)",
    "earthquake":    r"\bEARTHQUAKE(S)?\b",
    "drought":       r"\bDROUGHT(S)?\b",
}


def keyword_labels(title: str):
    """Return the labels a regex matcher assigns to one title."""
    t = title.upper()
    found = [lab for lab, rx in RULES.items() if re.search(rx, t)]
    # flashFlood implies flood in the text, but they are sibling classes in the
    # ontology, so a title saying only "FLASH FLOODING" should not also be flood
    if "flashFlood" in found and re.fullmatch(r"[^A-Z]*FLASH\s*FLOOD(S|ING)?[^A-Z]*", t):
        found = [f for f in found if f != "flood"]
    return found or ["other"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default="declarations_clean.csv")
    ap.add_argument("--limit", type=int)
    args = ap.parse_args()

    import pandas as pd
    df = pd.read_csv(args.input, dtype=str).fillna("")
    tcol = next(c for c in df.columns
                if c.strip().lower() in ("title", "declarationtitle"))
    titles = sorted(set(df[tcol].str.strip()))
    if args.limit:
        titles = titles[: args.limit]

    for t in titles:
        print(f"{'|'.join(keyword_labels(t)):<45} {t}")

    counts = {}
    for t in titles:
        for l in keyword_labels(t):
            counts[l] = counts.get(l, 0) + 1
    print("\nlabel distribution:")
    for l in LABELS:
        print(f"  {l:<16}{counts.get(l, 0):>6}")


if __name__ == "__main__":
    main()