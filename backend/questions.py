import re

PFX = ("PREFIX dh:  <http://www.semanticweb.org/damhazardkg/ontology#>\n"
       "PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>\n")
FLOOD = "VALUES ?ht { dh:hazardType_flood dh:hazardType_flashFlood dh:hazardType_heavyRain }"

PRESETS = {
    "q1": {
        "title": "High hazard dams in counties with many flash floods",
        "description": "High hazard potential dams in counties with at least 2 flash flood events in 2015-2024 (CQ1).",
        "sparql": """
SELECT ?nidId ?damName ?countyName ?stateName (COUNT(DISTINCT ?ev) AS ?flashFloods)
WHERE {
  ?dam a dh:Dam ; dh:nidId ?nidId ;
       dh:hasHazardPotential dh:hazardPotential_High ; dh:locatedInCounty ?c .
  ?c dh:countyName ?countyName ; dh:inState ?st .  ?st dh:stateName ?stateName .
  #STATE#
  ?ev a dh:FlashFloodEvent ; dh:affectedCounty ?c ; dh:eventYear ?yr .
  FILTER (?yr >= 2015 && ?yr <= 2024)
  OPTIONAL { ?dam dh:damName ?damName }
}
GROUP BY ?nidId ?damName ?countyName ?stateName
HAVING (COUNT(DISTINCT ?ev) >= 2)
ORDER BY DESC(?flashFloods)
LIMIT 200""",
    },
    "q2": {
        "title": "Dams inspected before a flood declaration",
        "description": "Dams whose last inspection is older than a flood-related FEMA declaration in their county (CQ2).",
        "sparql": f"""
SELECT ?nidId ?damName ?lastInspection (MAX(?declDate) AS ?latestFloodDeclaration) (COUNT(DISTINCT ?d) AS ?declarationsAfter)
WHERE {{
  ?dam a dh:Dam ; dh:nidId ?nidId ;
       dh:lastInspectionDate ?lastInspection ; dh:locatedInCounty ?c .
  #STATE#
  ?d a dh:DisasterDeclaration ; dh:declaredForCounty ?c ;
     dh:hasHazardType ?ht ; dh:declarationDate ?declDate .
  {FLOOD}
  FILTER (?declDate > ?lastInspection)
  OPTIONAL {{ ?dam dh:damName ?damName }}
}}
GROUP BY ?nidId ?damName ?lastInspection
ORDER BY ?lastInspection
LIMIT 200""",
    },
    "q3": {
        "title": "Dam condition and flood events",
        "description": "Average flood and flash flood events per county, by dam condition rating (CQ3).",
        "sparql": """
SELECT ?rating (COUNT(?dam) AS ?dams) (AVG(?nFlood) AS ?avgFloodEventsPerCounty)
WHERE {
  { SELECT ?dam ?rating (COUNT(DISTINCT ?ev) AS ?nFlood)
    WHERE {
      ?dam a dh:Dam ; dh:hasConditionRating ?rating ; dh:locatedInCounty ?c .
      #STATE#
      FILTER (?rating IN (dh:condition_Satisfactory, dh:condition_Fair, dh:condition_Poor, dh:condition_Unsatisfactory))
      OPTIONAL { ?ev a ?evType ; dh:affectedCounty ?c .
                 VALUES ?evType { dh:FloodEvent dh:FlashFloodEvent } }
    }
    GROUP BY ?dam ?rating }
}
GROUP BY ?rating
ORDER BY DESC(?avgFloodEventsPerCounty)""",
    },
    "q4": {
        "title": "No emergency plan, dam or levee failure declared",
        "description": "Dams with no emergency action plan in counties that had a dam or levee failure declaration (CQ4).",
        "sparql": """
SELECT ?nidId ?damName ?countyName ?stateName ?declID ?declDate
WHERE {
  ?dam a dh:Dam ; dh:nidId ?nidId ;
       dh:hasEAPStatus dh:eap_No ; dh:locatedInCounty ?c .
  ?c dh:countyName ?countyName ; dh:inState ?st .  ?st dh:stateName ?stateName .
  #STATE#
  ?d dh:declaredForCounty ?c ; dh:hasHazardType dh:hazardType_damLeveeBreak ;
     dh:declarationID ?declID ; dh:declarationDate ?declDate .
  OPTIONAL { ?dam dh:damName ?damName }
}
ORDER BY ?stateName ?countyName ?declDate
LIMIT 200""",
    },
    "q5": {
        "title": "Counties to prioritise",
        "description": "Counties with repeated flood declarations and high or significant hazard dams that have no emergency action plan.",
        "sparql": f"""
SELECT ?fips ?countyName ?stateName (COUNT(DISTINCT ?dam) AS ?damsWithoutEAP) (COUNT(DISTINCT ?d) AS ?floodDeclarations)
WHERE {{
  ?dam a dh:Dam ; dh:hasEAPStatus dh:eap_No ; dh:hasHazardPotential ?hp ; dh:locatedInCounty ?c .
  FILTER (?hp IN (dh:hazardPotential_High, dh:hazardPotential_Significant))
  ?c dh:fipsCode ?fips ; dh:countyName ?countyName ; dh:inState ?st .  ?st dh:stateName ?stateName .
  #STATE#
  ?d a dh:DisasterDeclaration ; dh:declaredForCounty ?c ; dh:hasHazardType ?ht .
  {FLOOD}
}}
GROUP BY ?fips ?countyName ?stateName
HAVING (COUNT(DISTINCT ?d) >= 2)
ORDER BY DESC(?floodDeclarations) DESC(?damsWithoutEAP)
LIMIT 200""",
    },
    "q6": {
        "title": "Hazard types in counties with dams",
        "description": "Which hazard types recur in counties that contain dams, and how often.",
        "sparql": """
SELECT ?hazardType (COUNT(DISTINCT ?d) AS ?declarations) (COUNT(DISTINCT ?c) AS ?countiesWithDams)
WHERE {
  ?dam a dh:Dam ; dh:locatedInCounty ?c .
  #STATE#
  ?d a dh:DisasterDeclaration ; dh:declaredForCounty ?c ; dh:hasHazardType ?ht .
  BIND (STRAFTER(STR(?ht), "hazardType_") AS ?hazardType)
}
GROUP BY ?hazardType
ORDER BY DESC(?declarations)""",
    },
}


def preset_query(question_id, state=None):
    if question_id not in PRESETS:
        raise KeyError(question_id)
    if state and not re.fullmatch(r"\d{2}", str(state)):
        raise ValueError("state must be a 2-digit FIPS code")
    restriction = f'?c dh:inState ?stf . ?stf dh:stateFipsCode "{state}" .' if state else ""
    return PFX + PRESETS[question_id]["sparql"].replace("#STATE#", restriction)