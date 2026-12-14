import argparse
import csv
import os
import re
import sys
from collections import Counter, OrderedDict
from datetime import datetime

NS = "http://www.semanticweb.org/damhazardkg/ontology#"
HAZARD_TYPES = {"flood", "flashFlood", "heavyRain", "hurricane", "tornado", "fire", "debrisFlow",
                "damLeveeBreak", "other", "severeStorm", "winterStorm", "earthquake", "drought"}
PROGRAMS = {"DR", "EM", "FM"}
HEADER = ("@prefix dh: <%s> .\n@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .\n\n" % NS)


def norm_title(t):
    return re.sub(r"\s+", " ", (t or "").strip()).upper()


def safe(s):
    return re.sub(r"[^A-Za-z0-9_-]", "_", str(s).strip())


def lit(s):
    s = str(s).replace("\\", "\\\\").replace('"', '\\"').replace("\n", " ").replace("\r", " ")
    return '"%s"' % s


def fips5(v):
    v = re.sub(r"\D", "", str(v or ""))
    return v.zfill(5) if v and len(v) <= 5 else ""


def parse_date(v):
    v = (v or "").strip()
    for fmt in ("%Y-%m-%dT%H:%M:%S", "%Y-%m-%d", "%m/%d/%Y"):
        try:
            return datetime.strptime(v[:19] if "T" in v else v, fmt)
        except ValueError:
            pass
    return None


def is_statewide(row, fips):
    flag = str(row.get("statewide", "")).strip().lower() in ("1", "true", "yes", "y")
    return flag or not fips or fips.endswith("000")


def read_csv(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def read_labels(path, allowed, problems):
    labels = {}
    for row in read_csv(path):
        keep = []
        for lab in (row.get("labels") or "").split("|"):
            lab = lab.strip()
            if not lab:
                continue
            if lab in allowed:
                keep.append(lab)
            else:
                problems["unknown_label"][lab] += 1
        key = norm_title(row.get("title"))
        if key in labels and set(labels[key]) != set(keep):
            problems["duplicate_title_conflict"][key] += 1
        labels[key] = keep
    return labels


def read_county_fips(path):
    if path.lower().endswith(".csv"):
        return {fips5(r.get("fips")) for r in read_csv(path)}
    with open(path, encoding="utf-8") as f:
        return set(re.findall(r"dh:county_(\d{5})\b", f.read()))


def build_declarations(rows, labels, known_counties, problems):
    decls = OrderedDict()
    for r in rows:
        did = (r.get("declarationID") or "").strip()
        if not did:
            problems["row_no_id"]["declarations"] += 1
            continue
        d = decls.setdefault(did, {"title": r.get("title", ""), "date": r.get("declarationDate", ""),
                                   "program": (r.get("program") or "").strip(), "counties": []})
        f = fips5(r.get("fips"))
        if is_statewide(r, f):
            problems["statewide_rows"]["rows"] += 1
        elif known_counties is not None and f not in known_counties:
            problems["county_not_in_graph"][f] += 1
        elif f not in d["counties"]:
            d["counties"].append(f)

    out, stats = [], Counter()
    for did, d in decls.items():
        iri = "dh:decl_" + safe(did)
        types = list(labels.get(norm_title(d["title"]), []))
        if d["program"].upper() == "FM" or did.upper().startswith("FM-"):
            if "fire" not in types:
                types.append("fire")
            stats["fire_by_FM_rule"] += 1
        if not types:
            types = ["other"]
            stats["no_label_other"] += 1
            problems["title_without_label"][norm_title(d["title"])] += 1
        parts = ["a dh:DisasterDeclaration", "dh:declarationID " + lit(did),
                 "dh:declarationTitle " + lit(d["title"])]
        dt = parse_date(d["date"])
        if dt:
            parts.append('dh:declarationDate "%s"^^xsd:dateTime' % dt.strftime("%Y-%m-%dT%H:%M:%S"))
        else:
            problems["bad_date"]["declarations"] += 1
        parts.append("dh:hasHazardType " + ", ".join("dh:hazardType_" + t for t in types))
        prog = d["program"].upper() or did.split("-")[0].upper()
        if prog in PROGRAMS:
            parts.append("dh:hasDeclarationProgram dh:program_" + prog)
        else:
            problems["unknown_program"][prog] += 1
        if d["counties"]:
            parts.append("dh:declaredForCounty " + ", ".join("dh:county_" + c for c in d["counties"]))
        else:
            stats["no_county_link"] += 1
        out.append(iri + " " + " ;\n    ".join(parts) + " .\n")
        stats["declarations"] += 1
        stats["declaration_county_links"] += len(d["counties"])
        for t in types:
            stats["type_" + t] += 1
    return out, stats


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--declarations", required=True)
    ap.add_argument("--labels", required=True)
    ap.add_argument("--out", default="out")
    ap.add_argument("--counties", help="counties.ttl or counties_clean.csv; links to counties not in it are dropped and reported")
    ap.add_argument("--extra-types", default="", help="comma list of extra hazard types, if the ontology gains more")
    a = ap.parse_args(argv)

    allowed = HAZARD_TYPES | {t for t in a.extra_types.split(",") if t}
    problems = {k: Counter() for k in ("unknown_label", "row_no_id", "statewide_rows", "county_not_in_graph",
                                       "title_without_label", "bad_date", "unknown_program",
                                       "duplicate_title_conflict")}
    known = read_county_fips(a.counties) if a.counties else None
    labels = read_labels(a.labels, allowed, problems)
    d_out, d_stats = build_declarations(read_csv(a.declarations), labels, known, problems)

    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, "declarations.ttl"), "w", encoding="utf-8") as f:
        f.write(HEADER + "\n".join(d_out))

    lines = ["DECLARATIONS"] + ["  %s: %d" % kv for kv in sorted(d_stats.items())]
    lines.append("THINGS TO CHECK")
    for name, c in problems.items():
        if c:
            lines.append("  %s: %d total" % (name, sum(c.values())))
            for k, v in c.most_common(10):
                lines.append("      %r x%d" % (k, v))
    report = "\n".join(lines) + "\n"
    with open(os.path.join(a.out, "build_report.txt"), "w", encoding="utf-8") as f:
        f.write(report)
    print(report)
    return 0


if __name__ == "__main__":
    sys.exit(main())
