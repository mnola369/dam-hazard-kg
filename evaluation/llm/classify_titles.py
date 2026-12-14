#!/usr/bin/env python3
"""
declaration titles -> HazardType labels -> title_labels.csv

Reads declarations_clean.csv, classifies each DISTINCT title once, validates
every label against the closed owl:oneOf vocabulary, need for declarations.ttl.

FM declarations are labelled "fire" by rule (Fire Management Assistance is a
wildfire programme by definition) and never reach the model.

Usage
    pip install anthropic pandas
    export ANTHROPIC_API_KEY=sk-...
    python3 classify_titles.py --input declarations_clean.csv

"""

import argparse, csv, json, os, re, sys, time
from pathlib import Path

# ---------------------------------------------------------------- vocabulary
# Must match owl:oneOf on dh:HazardType exactly. 13 labels.
LABELS = [
    "flood", "flashFlood", "heavyRain", "hurricane", "tornado",
    "severeStorm", "winterStorm", "fire", "debrisFlow",
    "damLeveeBreak", "earthquake", "drought", "other",
]

MODEL = os.environ.get("DHKG_MODEL", "claude-sonnet-5-5")
BATCH = 20         # titles per request; indexed so responses stay aligned
# Temperature is not sent: the parameter is deprecated for this model family.
# Output is stable in practice but not guaranteed bit-identical between runs.

PROMPT = """You label U.S. FEMA disaster declaration titles with the hazards they name.

Allowed labels (use these exact strings, nothing else):
{labels}

Rules:
- Return EVERY hazard the title names. A title often names several.
- "fire" covers wildfire and any other fire, including fires named after a place
  (e.g. "RESERVOIR FIRE", "RESERVOIR ROAD FIRE" are fires, not dam events).
- "damLeveeBreak" ONLY for failure or breach of a dam, levee, dike or spillway.
  The word "DAMAGE" is not a dam. "POTENTIAL DAM BREACH" does count.
- "severeStorm" only when the title names a storm that no more specific label
  covers. If it says TORNADO use "tornado"; if it says FLOODING use "flood";
  a title saying "SEVERE STORMS, TORNADOES, AND FLOODING" gets all three.
- "winterStorm" covers snowstorm, ice storm, blizzard, winter weather.
- "debrisFlow" covers mudslide, landslide, mudflow, debris flow.
- "heavyRain" for heavy or excessive rainfall named as such.
- If the title names no hazard at all (e.g. "56TH PRESIDENTIAL INAUGURATION"),
  return ["other"].

Return ONLY a JSON object, no prose, mapping each numbered title to its labels:
{{"1": ["flood", "debrisFlow"], "2": ["fire"]}}

Titles:
{titles}"""


def call_anthropic(prompt: str) -> str:
    from anthropic import Anthropic
    client = Anthropic()
    resp = client.messages.create(
        model=MODEL,
        max_tokens=2000,
        messages=[{"role": "user", "content": prompt}],
    )
    # Some models return a reasoning block before the answer, so take the first
    # text block rather than assuming content[0].
    parts = [b.text for b in resp.content if getattr(b, "type", None) == "text"]
    return "\n".join(parts) if parts else ""


def parse_batch(raw: str, n: int):
    """Pull {"1": [...], ...} out of a response. Returns dict idx -> labels."""
    m = re.search(r"\{.*\}", raw, re.S)
    if not m:
        return None
    try:
        data = json.loads(m.group(0))
    except ValueError:
        return None
    out = {}
    for i in range(1, n + 1):
        v = data.get(str(i))
        if isinstance(v, list):
            out[i] = v
    return out or None


def validate(labels):
    """owl:oneOf check, applied before any triple is written."""
    if not isinstance(labels, list) or not labels:
        return None, "empty"
    bad = [x for x in labels if x not in LABELS]
    if bad:
        return None, "out-of-vocabulary: " + ", ".join(map(str, bad))
    return sorted(set(labels), key=LABELS.index), None


def load_titles(path):
    """Return (distinct_dr_em_titles, distinct_fm_titles). Column names are
    matched loosely so a renamed header does not break the run."""
    import pandas as pd
    df = pd.read_csv(path, dtype=str).fillna("")

    def find(*cands):
        for c in df.columns:
            if c.strip().lower() in cands:
                return c
        raise SystemExit(f"column not found: {cands} — got {list(df.columns)}")

    tcol, pcol = find("title", "declarationtitle"), find("program", "declarationtype")
    df[tcol] = df[tcol].str.strip()
    df = df[df[tcol] != ""]

    fm = sorted(set(df.loc[df[pcol].str.upper() == "FM", tcol]))
    rest = sorted(set(df.loc[df[pcol].str.upper() != "FM", tcol]))
    fm = [t for t in fm if t not in set(rest)]        # a title in both -> classify it
    return rest, fm


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default="declarations_clean.csv")
    ap.add_argument("--outdir", default=".")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--limit", type=int, help="classify only the first N titles (smoke test)")
    args = ap.parse_args()

    out = Path(args.outdir); out.mkdir(parents=True, exist_ok=True)
    raw_path = out / "llm_raw.jsonl"

    to_classify, fm_titles = load_titles(args.input)
    if args.limit:
        to_classify = to_classify[: args.limit]

    print(f"distinct titles to classify (DR/EM): {len(to_classify)}")
    print(f"distinct FM titles, labelled by rule: {len(fm_titles)}")
    print(f"batches of {BATCH}: {(len(to_classify) + BATCH - 1) // BATCH}")
    if args.dry_run:
        print("\ndry run — no model calls made. Sample of what would be sent:")
        for t in to_classify[:5]:
            print("   ", t)
        return

    # resume from cache so a crash or rate-limit does not lose work
    cache = {}
    if raw_path.exists():
        for line in raw_path.open(encoding="utf-8"):
            try:
                rec = json.loads(line)
                if rec.get("labels"):
                    cache[rec["title"]] = rec["labels"]
            except ValueError:
                pass
        print(f"resuming: {len(cache)} titles already classified")

    pending = [t for t in to_classify if t not in cache]
    rejects = []

    with raw_path.open("a", encoding="utf-8") as raw_f:
        for start in range(0, len(pending), BATCH):
            chunk = pending[start : start + BATCH]
            numbered = "\n".join(f"{i+1}. {t}" for i, t in enumerate(chunk))
            prompt = PROMPT.format(labels=", ".join(LABELS), titles=numbered)

            try:
                raw = call_anthropic(prompt)
            except Exception as exc:                      # noqa: BLE001
                print(f"  batch at {start} failed: {exc}", file=sys.stderr)
                time.sleep(5)
                continue

            parsed = parse_batch(raw, len(chunk))
            for i, title in enumerate(chunk, start=1):
                labels = (parsed or {}).get(i)
                clean, err = validate(labels) if labels is not None else (None, "missing from response")
                raw_f.write(json.dumps({
                    "title": title, "labels": clean, "error": err,
                    "model": MODEL, "raw": raw if not parsed else None,
                }, ensure_ascii=False) + "\n")
                if clean:
                    cache[title] = clean
                else:
                    rejects.append((title, err or "unparsed"))
            raw_f.flush()

            done = min(start + BATCH, len(pending))
            print(f"  {done}/{len(pending)}  rejects so far: {len(rejects)}", file=sys.stderr)
            time.sleep(0.3)

    # ------------------------------------------------------------ write files
    rows = [(t, "|".join(cache[t]), "llm") for t in to_classify if t in cache]
    rows += [(t, "fire", "rule") for t in fm_titles]

    with (out / "title_labels.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh); w.writerow(["title", "labels", "source"]); w.writerows(sorted(rows))

    if rejects:
        with (out / "llm_rejects.csv").open("w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh); w.writerow(["title", "reason"]); w.writerows(rejects)

    print("\n" + "=" * 58)
    print(f"title_labels.csv  : {len(rows)} rows "
          f"({len(rows) - len(fm_titles)} llm, {len(fm_titles)} rule)")
    print(f"rejected for review: {len(rejects)}"
          + ("  -> llm_rejects.csv" if rejects else ""))
    print("=" * 58)

    counts = {}
    for t, labs, _ in rows:
        for l in labs.split("|"):
            counts[l] = counts.get(l, 0) + 1
    print("\nlabel distribution (a title may carry several):")
    for l in LABELS:
        print(f"  {l:<16}{counts.get(l, 0):>6}")

    multi = sum(1 for _, labs, _ in rows if "|" in labs)
    print(f"\nmulti-label titles: {multi} of {len(rows)} "
          f"({100*multi/max(len(rows),1):.1f}%)")
    print(f"model: {MODEL}  (default sampling; temperature not settable)  "
          f"date: {time.strftime('%Y-%m-%d')}  ")


if __name__ == "__main__":
    main()