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

## Evaluation

With Fuseki (and, for timing, the API) running, from `evaluation/`:

```
python3 graph_stats.py
python3 time_api.py
```


