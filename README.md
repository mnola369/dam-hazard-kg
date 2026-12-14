# DamHazardKG

A knowledge graph that links U.S. dams to historical FEMA disaster declarations and hazard events (KnowWhereGraph) through county FIPS codes, with a web app to explore it.


## Setup

You need Python 3.10+, Java 17+ and [Apache Jena Fuseki 6.3.0](https://jena.apache.org/download/).

**1. Start Fuseki** (from the Fuseki folder, and leave it running):

```
./fuseki-server --tdb2 --update --loc=databases/damhazardkg /damhazardkg
```

**2. Load the graph** (from this repository's root, in a new terminal, in this order):

```
curl -X POST -H "Content-Type: application/rdf+xml" --data-binary @ontology/DamHazardKG.rdf http://localhost:3030/damhazardkg/data
curl -X POST -H "Content-Type: text/turtle" --data-binary @data/rdf/declarations.ttl http://localhost:3030/damhazardkg/data
curl -X POST -H "Content-Type: text/turtle" --data-binary @data/rdf/counties.ttl http://localhost:3030/damhazardkg/data
curl -X POST -H "Content-Type: text/turtle" --data-binary @data/rdf/state_names.ttl http://localhost:3030/damhazardkg/data
curl -X POST -H "Content-Type: text/turtle" --data-binary @data/rdf/dams.ttl http://localhost:3030/damhazardkg/data
curl -X POST -H "Content-Type: text/turtle" --data-binary @data/rdf/events.ttl http://localhost:3030/damhazardkg/data
```

Check the load at http://localhost:3030: run `SELECT (COUNT(*) AS ?n) WHERE { ?s ?p ?o }`. It should return **1,703,020**.

**3. Start the API** (new terminal):

```
pip install -r requirements.txt
cd backend
python3 app.py
```


**4. Open the web page:** open `web/index.html` in a browser. The badge at the top right should say "Server connected".

## Using the app

Pick a state and click **Search Dams**. You can also filter by hazard potential, condition, emergency action plan, run the six preset questions, click a row for the county panel, see the SPARQL behind the results, and export a CSV.

## API

| Endpoint | Returns |
|---|---|
| `/api/health` | status |
| `/api/meta` | states, filter values, counts |
| `/api/dams` | dams ranked by declarations |
| `/api/dams.csv` | the same as CSV |
| `/api/questions` | the six preset questions |
| `/api/questions/<id>` | one preset result (`q1` to `q6`) |
| `/api/county/<fips>` | one county's dams and declarations |

`/api/dams` takes `state`, `county`, `hazard_potential`, `condition`, `eap`, `hazard`, `since`, `limit` and `offset`.

## Project layout

| Folder | Contents |
|---|---|
| `ontology/` | the ontology in RDF/XML, and the class diagram used in the report |
| `queries/` | the six preset SPARQL queries as standalone `.rq` files, plus the counting queries behind the result sizes reported in the paper |
| `data/rdf/` | the generated Turtle files loaded into Fuseki |
| `data/clean/` | the cleaned CSVs the Turtle was generated from |
| `scripts/` | data cleaning, FIPS matching and Turtle generation |
| `backend/` | the Flask API and the preset query definitions |
| `web/` | the single-page front end |
| `evaluation/` | graph statistics, API timings, and the LLM evaluation |

## Querying

The six preset queries are served by the application from
`backend/questions.py`. The same queries are documented as standalone files in
`queries/`, each with a header stating the question it answers, the data
sources it joins, why integration is needed to answer it, and the result
obtained.

With Fuseki running and the graph loaded:

```
curl -X POST http://localhost:3030/damhazardkg/query \
  --data-urlencode query@queries/q4.rq \
  -H "Accept: application/sparql-results+json"
```

Or paste any `.rq` file into the Fuseki web interface at
http://localhost:3030.

`queries/counts.rq` holds the counting queries behind the result sizes quoted
in the report, together with the dam-or-levee-failure validation. It contains
several independent queries separated by comment banners; run each block on
its own, since Fuseki executes one query per request.

## LLM hazard classification

FEMA declarations carry no structured hazard type in KnowWhereGraph, so the
hazard is recovered from the free-text declaration title by a language model
and asserted as `hasHazardType`. Two of the four competency questions depend
on it. Everything for the task and its evaluation is in `evaluation/llm/`:

| File | Purpose |
|---|---|
| `classify_titles.py` | the classifier; writes `title_labels.csv` |
| `keyword_baseline.py` | the rule-based baseline for comparison |
| `evaluate.py` | scores both methods against the gold set |
| `gold_sample.csv` | 102 titles, labelled independently by two annotators |
| `LABELLING_RULES.md` | the rules the annotators worked from |
| `title_labels.csv` | the classifier's output over the full corpus |
| `llm_metrics.csv` | per-label precision, recall and F1 for both methods |
| `disagreements.csv` | the five titles the annotators disagreed on |

### Reproducing the evaluation

**No API key is needed.** The classifier's output is committed as
`title_labels.csv`, so the evaluation runs offline:

```
pip install pandas scikit-learn
cd evaluation/llm
python3 evaluate.py
```

This reproduces every figure in the report's classification table: micro-F1
0.973, macro-F1 0.974 and exact-match accuracy 0.882 for the language model,
against 0.953, 0.952 and 0.804 for the keyword baseline. It also reports
Cohen's kappa between the two annotators and writes `eval/llm_metrics.csv`
and `eval/disagreements.csv`.

### Re-running the classification

`classify_titles.py` regenerates `title_labels.csv` and does need an API key,
read from the `ANTHROPIC_API_KEY` environment variable. No credential is
committed.

```
pip install anthropic pandas
export ANTHROPIC_API_KEY=...
python3 classify_titles.py --input declarations_clean.csv
```

`--dry-run` reports what would be sent without making any calls, and
`--limit N` classifies only the first N titles. A run resumes from
`llm_raw.jsonl`, so an interrupted run does not lose work.

## Graph stats and timing evaluation

With Fuseki (and, for timing, the API) running, from `evaluation/`:

```
python3 graph_stats.py
python3 time_api.py
```


