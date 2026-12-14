import json
import sys

import requests

URL = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:3030/damhazardkg/query"
PFX = "PREFIX dh: <http://www.semanticweb.org/damhazardkg/ontology#>\n"

COUNTS = [
    ("Total triples", "SELECT (COUNT(*) AS ?n) WHERE { ?s ?p ?o }"),
    ("Dams", "SELECT (COUNT(DISTINCT ?x) AS ?n) WHERE { ?x a dh:Dam }"),
    ("Counties", "SELECT (COUNT(DISTINCT ?x) AS ?n) WHERE { ?x a dh:County }"),
    ("States", "SELECT (COUNT(DISTINCT ?x) AS ?n) WHERE { ?x a dh:State }"),
    ("Disaster declarations", "SELECT (COUNT(DISTINCT ?x) AS ?n) WHERE { ?x a dh:DisasterDeclaration }"),
    ("Hazard events", "SELECT (COUNT(DISTINCT ?x) AS ?n) WHERE { ?x a/rdfs:subClassOf* dh:HazardEvent }"),
    ("Dam to county links", "SELECT (COUNT(*) AS ?n) WHERE { ?d dh:locatedInCounty ?c }"),
    ("Declaration to county links", "SELECT (COUNT(*) AS ?n) WHERE { ?d dh:declaredForCounty ?c }"),
    ("Event to county links", "SELECT (COUNT(*) AS ?n) WHERE { ?e dh:affectedCounty ?c }"),
    ("Declarations with at least one hazard label",
     "SELECT (COUNT(DISTINCT ?d) AS ?n) WHERE { ?d a dh:DisasterDeclaration ; dh:hasHazardType ?h }"),
    ("Dams with a county link",
     "SELECT (COUNT(DISTINCT ?d) AS ?n) WHERE { ?d a dh:Dam ; dh:locatedInCounty ?c }"),
    ("Dams with no county link",
     "SELECT (COUNT(*) AS ?n) WHERE { ?d a dh:Dam FILTER NOT EXISTS { ?d dh:locatedInCounty ?c } }"),
    ("Declarations with no county link",
     "SELECT (COUNT(*) AS ?n) WHERE { ?d a dh:DisasterDeclaration FILTER NOT EXISTS { ?d dh:declaredForCounty ?c } }"),
    ("Counties with at least one dam",
     "SELECT (COUNT(DISTINCT ?c) AS ?n) WHERE { ?d dh:locatedInCounty ?c }"),
    ("Counties with at least one declaration",
     "SELECT (COUNT(DISTINCT ?c) AS ?n) WHERE { ?d dh:declaredForCounty ?c }"),
    ("Dangling dam links (county missing)",
     "SELECT (COUNT(*) AS ?n) WHERE { ?d dh:locatedInCounty ?c FILTER NOT EXISTS { ?c a dh:County } }"),
    ("Dangling declaration links (county missing)",
     "SELECT (COUNT(*) AS ?n) WHERE { ?d dh:declaredForCounty ?c FILTER NOT EXISTS { ?c a dh:County } }"),
]
BREAKDOWNS = [
    ("Instances per class",
     "SELECT ?k (COUNT(DISTINCT ?s) AS ?n) WHERE { ?s a ?c FILTER (STRSTARTS(STR(?c), 'http://www.semanticweb.org/damhazardkg/ontology#')) BIND(STRAFTER(STR(?c),'ontology#') AS ?k) } GROUP BY ?k ORDER BY DESC(?n)"),
    ("Dams by hazard potential",
     "SELECT ?k (COUNT(*) AS ?n) WHERE { ?d dh:hasHazardPotential ?h BIND(STRAFTER(STR(?h),'hazardPotential_') AS ?k) } GROUP BY ?k ORDER BY DESC(?n)"),
    ("Dams by emergency action plan",
     "SELECT ?k (COUNT(*) AS ?n) WHERE { ?d dh:hasEAPStatus ?h BIND(STRAFTER(STR(?h),'eap_') AS ?k) } GROUP BY ?k ORDER BY DESC(?n)"),
    ("Dams by condition rating",
     "SELECT ?k (COUNT(*) AS ?n) WHERE { ?d dh:hasConditionRating ?h BIND(STRAFTER(STR(?h),'condition_') AS ?k) } GROUP BY ?k ORDER BY DESC(?n)"),
    ("Declarations by hazard type",
     "SELECT ?k (COUNT(DISTINCT ?d) AS ?n) WHERE { ?d dh:hasHazardType ?h BIND(STRAFTER(STR(?h),'hazardType_') AS ?k) } GROUP BY ?k ORDER BY DESC(?n)"),
    ("Declarations by program",
     "SELECT ?k (COUNT(*) AS ?n) WHERE { ?d dh:hasDeclarationProgram ?h BIND(STRAFTER(STR(?h),'program_') AS ?k) } GROUP BY ?k ORDER BY DESC(?n)"),
    ("Events by class",
     "SELECT ?k (COUNT(*) AS ?n) WHERE { ?e a ?t . ?t rdfs:subClassOf dh:HazardEvent BIND(STRAFTER(STR(?t),'ontology#') AS ?k) } GROUP BY ?k ORDER BY DESC(?n)"),
]

def run(q):
    r = requests.post(URL, data={"query": "PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>\n" + PFX + q},
                      headers={"Accept": "application/sparql-results+json"}, timeout=600)
    r.raise_for_status()
    return r.json()["results"]["bindings"]

def main():
    out, md = {"counts": {}, "breakdowns": {}}, ["# Graph statistics", "", "| Item | Value |", "|---|---:|"]
    for label, q in COUNTS:
        rows = run(q)
        n = int(rows[0]["n"]["value"]) if rows else 0
        out["counts"][label] = n
        md.append(f"| {label} | {n:,} |")
        print(f"{label:48s}{n:>12,}")
    for label, q in BREAKDOWNS:
        rows = run(q)
        data = {r["k"]["value"] if "k" in r else "(none)": int(r["n"]["value"]) for r in rows}
        out["breakdowns"][label] = data
        md += ["", f"## {label}", "", "| Value | Count |", "|---|---:|"] + [f"| {k} | {v:,} |" for k, v in data.items()]
        print(f"\n{label}")
        for k, v in data.items():
            print(f"   {k:30s}{v:>10,}")
    c = out["counts"]
    derived = {}
    if c.get("Dams"):
        derived["Dams with a county link (%)"] = round(100 * c["Dams with a county link"] / c["Dams"], 2)
    if c.get("Disaster declarations"):
        derived["Declarations with a hazard label (%)"] = round(
            100 * c["Declarations with at least one hazard label"] / c["Disaster declarations"], 2)
    if c.get("Counties"):
        derived["Average declarations per county"] = round(c["Declaration to county links"] / c["Counties"], 2)
        derived["Average dams per county"] = round(c["Dams with a county link"] / c["Counties"], 2)
    out["derived"] = derived
    md += ["", "## Derived figures", "", "| Item | Value |", "|---|---:|"] + [f"| {k} | {v} |" for k, v in derived.items()]
    print("\nDerived figures")
    for k, v in derived.items():
        print(f"   {k:44s}{v:>10}")
    with open("graph_stats.md", "w") as f:
        f.write("\n".join(md) + "\n")
    with open("graph_stats.json", "w") as f:
        json.dump(out, f, indent=2)
    print("\nWrote graph_stats.md and graph_stats.json")


if __name__ == "__main__":
    main()
