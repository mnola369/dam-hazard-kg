
import re

PFX = ("PREFIX dh: <http://www.semanticweb.org/damhazardkg/ontology#>\n"
       "PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>\n")

HAZARD_POTENTIAL = {"high": "High", "significant": "Significant", "low": "Low", "undetermined": "Undetermined"}
CONDITION = {"satisfactory": "Satisfactory", "fair": "Fair", "poor": "Poor", "unsatisfactory": "Unsatisfactory",
             "notrated": "NotRated", "notavailable": "NotAvailable"}
EAP = {"yes": "Yes", "no": "No", "notrequired": "NotRequired"}
HAZARD_TYPES = ["flood", "flashFlood", "heavyRain", "hurricane", "tornado", "fire", "debrisFlow", "damLeveeBreak", "other", "severeStorm", "winterStorm", "earthquake", "drought"]
FLOOD_RELATED = ["flood", "flashFlood", "heavyRain"]
MAX_LIMIT = 1000


def _choice(value, table, name):
    key = str(value).strip().lower()
    if key not in table:
        raise ValueError(f"{name} must be one of: {', '.join(sorted(table))}")
    return table[key]


def build_query(state=None, county=None, hazard_potential=None, condition=None, eap=None,
                hazard_types=None, since_year=None, limit=200, offset=0):
    filters = []
    if state:
        if not re.fullmatch(r"\d{2}", str(state)):
            raise ValueError("state must be a 2-digit FIPS code")
        filters.append(f'?c dh:inState ?st . ?st dh:stateFipsCode "{state}" .')
    if county:
        if not re.fullmatch(r"\d{5}", str(county)):
            raise ValueError("county must be a 5-digit FIPS code")
        filters.append(f"FILTER (?c = dh:county_{county})")
    if hazard_potential:
        filters.append(f"?dam dh:hasHazardPotential dh:hazardPotential_{_choice(hazard_potential, HAZARD_POTENTIAL, 'hazard_potential')} .")
    if condition:
        filters.append(f"?dam dh:hasConditionRating dh:condition_{_choice(condition, CONDITION, 'condition')} .")
    if eap:
        filters.append(f"?dam dh:hasEAPStatus dh:eap_{_choice(eap, EAP, 'eap')} .")

    types = list(hazard_types) if hazard_types else FLOOD_RELATED
    if not set(types) <= set(HAZARD_TYPES):
        raise ValueError(f"hazard must be a list of: {', '.join(HAZARD_TYPES)}")
    values = " ".join(f"dh:hazardType_{t}" for t in types)

    since = ""
    if since_year not in (None, ""):
        try:
            year = int(since_year)
        except (TypeError, ValueError):
            raise ValueError("since must be a 4-digit year")
        if not 1900 <= year <= 2100:
            raise ValueError("since must be a 4-digit year")
        since = f'FILTER (?dd >= "{year:04d}-01-01T00:00:00"^^xsd:dateTime)'

    try:
        limit, offset = int(limit), int(offset)
    except (TypeError, ValueError):
        raise ValueError("limit and offset must be integers")
    limit, offset = max(1, min(limit, MAX_LIMIT)), max(0, offset)

    filter_block = "\n".join("  " + f for f in filters)
    return PFX + f"""
SELECT ?nidId ?damName ?fips ?countyName ?stateName ?hazardPotential ?condition ?lastInspection
       (COUNT(DISTINCT ?d) AS ?declarations) (MAX(?dd) AS ?latestDeclaration)
WHERE {{
  ?dam a dh:Dam ; dh:nidId ?nidId ; dh:locatedInCounty ?c .
  ?c dh:fipsCode ?fips ; dh:countyName ?countyName ; dh:inState ?st .
  ?st dh:stateName ?stateName .
{filter_block}
  OPTIONAL {{ ?dam dh:damName ?damName }}
  OPTIONAL {{ ?dam dh:hasHazardPotential ?hp . BIND (STRAFTER(STR(?hp), "hazardPotential_") AS ?hazardPotential) }}
  OPTIONAL {{ ?dam dh:hasConditionRating ?cr . BIND (STRAFTER(STR(?cr), "condition_") AS ?condition) }}
  OPTIONAL {{ ?dam dh:lastInspectionDate ?lastInspection }}
  OPTIONAL {{ ?d a dh:DisasterDeclaration ; dh:declaredForCounty ?c ; dh:hasHazardType ?ht ; dh:declarationDate ?dd .
             VALUES ?ht {{ {values} }} {since} }}
}}
GROUP BY ?nidId ?damName ?fips ?countyName ?stateName ?hazardPotential ?condition ?lastInspection
ORDER BY DESC(?declarations) ?nidId
LIMIT {limit} OFFSET {offset}
"""