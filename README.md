# dam-hazard-kg

A Flask API that sits between the web page and the Fuseki triple store.

## Run

1. Start Fuseki with the `damhazardkg` dataset loaded (it listens on port 3030).
2. Start the API:

       pip install -r requirements.txt
       python app.py

The API runs at http://localhost:5001.

## Endpoints

| Endpoint | Returns |
|---|---|
| `GET /api/health` | `{"status": "ok"}` |
| `GET /api/meta` | states, filter values, graph counts |
| `GET /api/dams` | ranked dams |
| `GET /api/dams.csv` | the same results as a CSV download |
| `GET /api/questions` | the six preset questions |
| `GET /api/questions/<id>` | results for one preset (`q1` to `q6`) |
| `GET /api/county/<fips>` | one county: dam count and its declarations |

`/api/dams` filters: `state`, `county`, `hazard_potential`, `condition`, `eap`, `hazard`, `since`, `limit`, `offset`.

Errors are returned as `{"error": "..."}` with status 400 (bad input), 404 (not found) or 503 (Fuseki not running).
