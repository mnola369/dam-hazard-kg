import csv
import io
import os
import re
import time

import requests
from flask import Flask, Response, jsonify, request, send_from_directory

from query_builder import (CONDITION, EAP, FLOOD_RELATED, HAZARD_POTENTIAL, HAZARD_TYPES,
                           PFX, build_query)
from questions import PRESETS, preset_query

FUSEKI_URL = os.environ.get("FUSEKI_URL", "http://localhost:3030/damhazardkg/query")
TIMEOUT = int(os.environ.get("SPARQL_TIMEOUT", "60"))
CSV_LIMIT = 1000

app = Flask(__name__)

WEB_DIR = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "web")
)

class SparqlUnavailable(Exception):
    pass


def run_sparql(query):
    try:
        r = requests.post(FUSEKI_URL, data={"query": query},
                          headers={"Accept": "application/sparql-results+json"}, timeout=TIMEOUT)
        r.raise_for_status()
        j = r.json()
    except (requests.RequestException, ValueError) as e:
        raise SparqlUnavailable(str(e))
    cols = j["head"]["vars"]
    rows = [{c: b[c]["value"] if c in b else None for c in cols} for b in j["results"]["bindings"]]
    return cols, rows


@app.after_request
def allow_local_frontend(resp):
    resp.headers["Access-Control-Allow-Origin"] = "*"
    return resp


@app.errorhandler(ValueError)
def bad_request(e):
    return jsonify(error=str(e)), 400


@app.errorhandler(SparqlUnavailable)
def unavailable(e):
    return jsonify(error="The knowledge graph server is not reachable. Is Fuseki running?"), 503


def dam_filters():
    a = request.args
    hazard = [h for h in a.get("hazard", "").split(",") if h] or None
    return dict(state=a.get("state"), county=a.get("county"), hazard_potential=a.get("hazard_potential"),
                condition=a.get("condition"), eap=a.get("eap"), hazard_types=hazard,
                since_year=a.get("since"), limit=a.get("limit", 200), offset=a.get("offset", 0))


# ---------- endpoints ----------
@app.get("/")
def frontend():
    return send_from_directory(WEB_DIR, "index.html")


@app.get("/<path:path>")
def frontend_files(path):
    return send_from_directory(WEB_DIR, path)


@app.get("/api/health")
def health():
    return jsonify(status="ok")


_meta_cache = {"at": 0, "value": None}


def clear_cache():
    _meta_cache.update(at=0, value=None)


@app.get("/api/meta")
def meta():
    if _meta_cache["value"] and time.time() - _meta_cache["at"] < 600:
        return jsonify(_meta_cache["value"])
    _, st = run_sparql(PFX + """
SELECT ?fips ?name WHERE { ?s a dh:State ; dh:stateFipsCode ?fips ; dh:stateName ?name } ORDER BY ?name""")
    states = [{"fips": r["fips"], "name": r["name"]} for r in st]
    _, cnt = run_sparql(PFX + """
SELECT ?dams ?counties ?declarations WHERE {
  { SELECT (COUNT(DISTINCT ?x) AS ?dams) WHERE { ?x a dh:Dam } }
  { SELECT (COUNT(DISTINCT ?y) AS ?counties) WHERE { ?y a dh:County } }
  { SELECT (COUNT(DISTINCT ?z) AS ?declarations) WHERE { ?z a dh:DisasterDeclaration } } }""")
    counts = {k: int(v) for k, v in (cnt[0] if cnt else {}).items() if v is not None}
    value = {
        "states": states,
        "filters": {
            "hazard_potential": sorted(HAZARD_POTENTIAL),
            "condition": sorted(CONDITION),
            "eap": sorted(EAP),
            "hazard": HAZARD_TYPES,
            "default_hazard": FLOOD_RELATED,
        },
        "counts": counts,
    }
    _meta_cache.update(at=time.time(), value=value)
    return jsonify(value)


@app.get("/api/dams")
def dams():
    query = build_query(**dam_filters())
    cols, rows = run_sparql(query)
    return jsonify(columns=cols, rows=rows, query=query)


@app.get("/api/dams.csv")
def dams_csv():
    f = dam_filters()
    f["limit"], f["offset"] = CSV_LIMIT, 0
    cols, rows = run_sparql(build_query(**f))
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=cols)
    w.writeheader()
    w.writerows(rows)
    return Response(buf.getvalue(), mimetype="text/csv",
                    headers={"Content-Disposition": "attachment; filename=damhazardkg_results.csv"})


@app.get("/api/questions")
def questions():
    return jsonify(questions=[{"id": k, "title": v["title"], "description": v["description"]}
                              for k, v in PRESETS.items()])


@app.get("/api/questions/<qid>")
def question(qid):
    if qid not in PRESETS:
        return jsonify(error=f"unknown question '{qid}'"), 404
    query = preset_query(qid, state=request.args.get("state"))
    cols, rows = run_sparql(query)
    return jsonify(id=qid, title=PRESETS[qid]["title"], columns=cols, rows=rows, query=query)


@app.get("/api/county/<fips>")
def county(fips):
    if not re.fullmatch(r"\d{5}", fips):
        raise ValueError("county must be a 5-digit FIPS code")
    info_q = PFX + f"""
SELECT ?countyName ?stateName (COUNT(DISTINCT ?dam) AS ?dams)
WHERE {{
  VALUES ?c {{ dh:county_{fips} }}
  ?c dh:countyName ?countyName ; dh:inState ?st . ?st dh:stateName ?stateName .
  OPTIONAL {{ ?dam a dh:Dam ; dh:locatedInCounty ?c }}
}}
GROUP BY ?countyName ?stateName"""
    _, info = run_sparql(info_q)
    if not info:
        return jsonify(error=f"no county with FIPS {fips}"), 404
    decl_q = PFX + f"""
SELECT ?declID ?title ?date (GROUP_CONCAT(DISTINCT ?label; separator=",") AS ?hazards)
WHERE {{
  ?d dh:declaredForCounty dh:county_{fips} ; dh:declarationID ?declID .
  OPTIONAL {{ ?d dh:declarationTitle ?title }}
  OPTIONAL {{ ?d dh:declarationDate ?date }}
  OPTIONAL {{ ?d dh:hasHazardType ?ht . BIND (STRAFTER(STR(?ht), "hazardType_") AS ?label) }}
}}
GROUP BY ?d ?declID ?title ?date
ORDER BY DESC(?date)"""
    _, decls = run_sparql(decl_q)
    for d in decls:
        d["hazards"] = [h for h in (d["hazards"] or "").split(",") if h]
    i = info[0]
    return jsonify(fips=fips, countyName=i["countyName"], stateName=i["stateName"],
                   dams=int(i["dams"]), declarations=decls, query=decl_q)


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", "5001")),
        debug=False
    )