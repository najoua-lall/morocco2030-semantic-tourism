#!/usr/bin/env python3
"""
Importe depuis Wikidata (SPARQL) les monuments, musées, stades et sites
touristiques situés dans une ville, et les convertit en RDF (Turtle)
conforme à l'ontologie morocco2030.ttl, avec provenance.

Usage :
    pip install -r requirements.txt
    python wikidata_import.py "Meknès" data/wikidata_meknes.ttl

Remplacer example.org par votre espace de noms (comme dans l'ontologie).
"""
import sys
import re
import unicodedata
import datetime
import requests
from rdflib import Graph, Namespace, URIRef, Literal, RDF, RDFS, OWL, XSD

ENDPOINT = "https://query.wikidata.org/sparql"
HEADERS = {
    "Accept": "application/sparql-results+json",
    # Wikidata demande un User-Agent identifiable : mettez vos infos.
    "User-Agent": "Morocco2030SemanticTourism/0.1 (projet universitaire; contact: votre-email)",
}

MT = Namespace("http://example.org/morocco2030/ontology#")
MTR = Namespace("http://example.org/morocco2030/resource/")
SCHEMA = Namespace("http://schema.org/")
WD = Namespace("http://www.wikidata.org/entity/")
VOC = Namespace("http://example.org/morocco2030/vocab/")

# Classe Wikidata -> classe de notre ontologie (ordre = priorité)
CLASS_MAP = [
    ("Q33506", MT.Museum, "museum"),
    ("Q483110", MT.Stadium, "stadium"),
    ("Q4989906", MT.Monument, "monument"),
    ("Q570116", MT.TouristSite, "site"),
]

QUERY = """
SELECT ?city ?item ?label ?cls ?coord ?desc WHERE {
  ?city rdfs:label "CITY_NAME"@fr ;
        wdt:P31/wdt:P279* wd:Q486972 .
  VALUES ?cls { wd:Q33506 wd:Q483110 wd:Q4989906 wd:Q570116 }
  ?item wdt:P131+ ?city ;
        wdt:P31/wdt:P279* ?cls ;
        wdt:P625 ?coord ;
        rdfs:label ?label .
  FILTER(LANG(?label) = "fr")
  OPTIONAL { ?item schema:description ?desc . FILTER(LANG(?desc) = "fr") }
}
LIMIT 300
"""


def slug(text):
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return "".join(w.capitalize() for w in re.split(r"[^A-Za-z0-9]+", text) if w)


def qid(uri):
    return uri.rsplit("/", 1)[-1]


def parse_point(wkt):
    m = re.match(r"Point\(([-\d.eE]+) ([-\d.eE]+)\)", wkt)
    return (float(m.group(2)), float(m.group(1))) if m else None  # lat, lon


def main():
    city_name = sys.argv[1] if len(sys.argv) > 1 else "Meknès"
    out = sys.argv[2] if len(sys.argv) > 2 else "wikidata.ttl"

    resp = requests.get(
        ENDPOINT,
        params={"query": QUERY.replace("CITY_NAME", city_name), "format": "json"},
        headers=HEADERS,
        timeout=90,
    )
    resp.raise_for_status()
    rows = resp.json()["results"]["bindings"]
    print(f"{len(rows)} lignes reçues de Wikidata")

    g = Graph()
    for p, ns in [("mt", MT), ("mtr", MTR), ("schema", SCHEMA), ("wd", WD), ("owl", OWL), ("voc", VOC)]:
        g.bind(p, ns)

    # xsd:dateTime (et non xsd:date) : le raisonneur HermiT ne gère pas xsd:date.
    today = Literal(datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), datatype=XSD.dateTime)
    prio = {c: i for i, (c, _, _) in enumerate(CLASS_MAP)}

    # Regrouper par item, garder la classe la plus prioritaire
    items = {}
    for r in rows:
        item = qid(r["item"]["value"])
        cls = qid(r["cls"]["value"])
        entry = items.setdefault(item, {"row": r, "cls": cls})
        if prio[cls] < prio[entry["cls"]]:
            entry["cls"] = cls

    city_done = set()
    for item, e in items.items():
        r = e["row"]
        label = r["label"]["value"]
        cls_uri, kind = next((u, k) for c, u, k in CLASS_MAP if c == e["cls"])
        uri = MTR[f"{kind}/{slug(label)}"]

        g.add((uri, RDF.type, cls_uri))
        g.add((uri, RDFS.label, Literal(label, lang="fr")))
        g.add((uri, OWL.sameAs, WD[item]))
        if "desc" in r:
            g.add((uri, SCHEMA.description, Literal(r["desc"]["value"], lang="fr")))

        pt = parse_point(r["coord"]["value"])
        if pt:
            geo = MTR[f"geo/{item}"]
            g.add((uri, SCHEMA.geo, geo))
            g.add((geo, RDF.type, SCHEMA.GeoCoordinates))
            g.add((geo, SCHEMA.latitude, Literal(pt[0], datatype=XSD.decimal)))
            g.add((geo, SCHEMA.longitude, Literal(pt[1], datatype=XSD.decimal)))

        # Ville
        city_qid = qid(r["city"]["value"])
        city_uri = MTR[f"city/{slug(city_name)}"]
        if city_qid not in city_done:
            g.add((city_uri, RDF.type, MT.City))
            g.add((city_uri, RDFS.label, Literal(city_name, lang="fr")))
            g.add((city_uri, OWL.sameAs, WD[city_qid]))
            g.add((city_uri, MT.source, Literal("https://www.wikidata.org/wiki/" + city_qid, datatype=XSD.anyURI)))
            g.add((city_uri, MT.collectedOn, today))
            city_done.add(city_qid)
        g.add((uri, MT.locatedIn, city_uri))

        # Provenance
        g.add((uri, MT.source, Literal("https://www.wikidata.org/wiki/" + item, datatype=XSD.anyURI)))
        g.add((uri, MT.collectedOn, today))
        g.add((uri, MT.fromDataset, VOC.Wikidata))

    g.serialize(destination=out, format="turtle")
    print(f"{len(items)} ressources écrites dans {out}")


if __name__ == "__main__":
    main()
