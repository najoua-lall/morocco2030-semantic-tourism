#!/usr/bin/env python3
"""
Importe depuis Wikidata (SPARQL) les monuments, musées, stades et sites
touristiques situés dans une ville, et les convertit en RDF (Turtle)
conforme à l'ontologie morocco2030.ttl, avec provenance.

Usage :
    pip install -r requirements.txt
    python wikidata_import.py "Meknès" ../data/wikidata_Meknes.ttl

Vocabulaires (v5) : les lieux sont décrits avec nos classes mt:, les propriétés
schema.org (name, description, geo, address, sameAs) et le modèle DATAtourisme
(dt:isLocatedAt -> schema:Place, dt:hasDescription -> dt:Description).

La ville est retrouvée de préférence par son QID Wikidata (table CITY_QIDS),
car certains libellés français de Wikidata diffèrent de l'orthographe courante
(ex. « Assilah » pour Asilah, « Taroudannt » pour Taroudant).
Si la ville n'est pas dans la table, le script cherche par libellé français
(ancienne méthode).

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
# Ontologie DATAtourisme (même espace de noms que dans morocco2030.ttl)
DT = Namespace("https://www.datatourisme.fr/ontology/core#")

# Nom de la ville -> QID Wikidata (vérifiés sur wikidata.org le 01/12/2026).
# Attention : pour beaucoup de villes il existe une 2e fiche homonyme
# (« second-level administrative country subdivision », issue de Wikipédia
# en cebuano). Ne PAS utiliser ces fiches-là.
CITY_QIDS = {
    "Errachidia": "Q1980885",
    "Dakhla":     "Q345204",
    "Guelmim":    "Q842806",
    "Safi":       "Q183405",
    "Asilah":     "Q730328",
    "Larache":    "Q606775",
    "Taroudant":  "Q762727",
    "Azrou":      "Q794128",
    "Midelt":     "Q2501809",
    # Villes qui fonctionnent déjà par libellé : à ajouter ici au fur et à mesure,
    # après vérification du QID sur wikidata.org.
}

# Classe Wikidata -> classe de notre ontologie (ordre = priorité)
# Un lieu qui n'a aucune de ces classes mais a un statut patrimonial devient mt:HeritageSite.
CLASS_MAP = [
    ("Q33506", MT.Museum, "museum"),
    ("Q483110", MT.Stadium, "stadium"),
    ("Q4989906", MT.Monument, "monument"),
    ("Q570116", MT.TouristSite, "site"),
]

# Partie commune de la requête (les lieux de la ville).
# Un lieu est gardé s'il est situé dans la ville (P131, sur plusieurs niveaux), a des
# coordonnées, ET : soit son type est l'une des 4 classes de CLASS_MAP, soit il a un
# statut patrimonial (P1435). Sans ce 2e critère, les mosquées, remparts, médinas…
# étaient exclus (ex. Taroudant : 0 lieu).
QUERY_BODY = """
  ?item wdt:P131+ ?city ;
        wdt:P625 ?coord .
  OPTIONAL {
    VALUES ?cls { wd:Q33506 wd:Q483110 wd:Q4989906 wd:Q570116 }
    ?item wdt:P31/wdt:P279* ?cls .
  }
  OPTIONAL { ?item wdt:P1435 ?heritage . }
  FILTER(BOUND(?cls) || BOUND(?heritage))
  OPTIONAL { ?item schema:description ?desc . FILTER(LANG(?desc) = "fr") }
  SERVICE wikibase:label { bd:serviceParam wikibase:language "fr,en". }
}
LIMIT 500
"""

# Ville retrouvée par son QID (méthode fiable)
QUERY_BY_QID = """
SELECT ?city ?item ?itemLabel ?cls ?heritage ?coord ?desc WHERE {
  VALUES ?city { wd:CITY_QID }
""" + QUERY_BODY

# Ville retrouvée par son libellé français (ancienne méthode, si pas de QID connu)
QUERY_BY_LABEL = """
SELECT ?city ?item ?itemLabel ?cls ?heritage ?coord ?desc WHERE {
  ?city rdfs:label "CITY_NAME"@fr ;
        wdt:P31/wdt:P279* wd:Q486972 .
""" + QUERY_BODY


def build_query(city_name):
    """Choisit la requête : par QID si la ville est dans CITY_QIDS, sinon par libellé."""
    if city_name in CITY_QIDS:
        print(f"Ville « {city_name} » recherchée par QID : {CITY_QIDS[city_name]}")
        return QUERY_BY_QID.replace("CITY_QID", CITY_QIDS[city_name])
    print(f"Ville « {city_name} » recherchée par libellé français (pas de QID dans CITY_QIDS)")
    return QUERY_BY_LABEL.replace("CITY_NAME", city_name)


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
        params={"query": build_query(city_name), "format": "json"},
        headers=HEADERS,
        timeout=90,
    )
    resp.raise_for_status()
    rows = resp.json()["results"]["bindings"]
    print(f"{len(rows)} lignes reçues de Wikidata")

    g = Graph(bind_namespaces="none")   # évite le préfixe automatique « schema1 »
    for p, ns in [("mt", MT), ("mtr", MTR), ("schema", SCHEMA), ("dt", DT), ("wd", WD), ("owl", OWL), ("voc", VOC), ("rdfs", RDFS), ("xsd", XSD)]:
        g.bind(p, ns)

    # xsd:dateTime (et non xsd:date) : le raisonneur HermiT ne gère pas xsd:date.
    today = Literal(datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), datatype=XSD.dateTime)
    prio = {c: i for i, (c, _, _) in enumerate(CLASS_MAP)}
    prio["heritage"] = len(CLASS_MAP)   # priorité la plus basse

    # Regrouper par item, garder la classe la plus prioritaire.
    # Classe "heritage" = pas de classe connue, mais un statut patrimonial.
    items = {}
    skipped = 0
    for r in rows:
        item = qid(r["item"]["value"])
        label = r.get("itemLabel", {}).get("value", "")
        if not label or re.fullmatch(r"Q\d+", label):   # pas de nom en fr ni en en
            skipped += 1
            continue
        cls = qid(r["cls"]["value"]) if "cls" in r else "heritage"
        entry = items.setdefault(item, {"row": r, "cls": cls})
        if prio[cls] < prio[entry["cls"]]:
            entry["cls"] = cls
    if skipped:
        print(f"{skipped} lignes ignorées (lieu sans nom en français ni en anglais)")

    city_done = set()
    for item, e in items.items():
        r = e["row"]
        label = r["itemLabel"]["value"]
        if e["cls"] == "heritage":
            cls_uri, kind = MT.HeritageSite, "site"
        else:
            cls_uri, kind = next((u, k) for c, u, k in CLASS_MAP if c == e["cls"])
        uri = MTR[f"{kind}/{slug(label)}"]

        wd_url = URIRef("https://www.wikidata.org/wiki/" + item)

        # --- Type et nom ---------------------------------------------------
        # Le type est une classe mt: ; ses équivalents schema: et dt: sont ajoutés
        # par tools/materialize_types.py (ou déduits par le raisonneur).
        g.add((uri, RDF.type, cls_uri))
        g.add((uri, RDFS.label, Literal(label, lang="fr")))   # nom (usage DATAtourisme)
        g.add((uri, SCHEMA.name, Literal(label, lang="fr")))  # nom (usage schema.org)
        g.add((uri, OWL.sameAs, WD[item]))                    # même entité que Wikidata
        g.add((uri, SCHEMA.sameAs, wd_url))                   # page Wikidata (schema.org)

        # --- Description -----------------------------------------------------
        # schema.org : texte directement sur le lieu.
        # DATAtourisme : le lieu pointe vers un objet dt:Description.
        if "desc" in r:
            text = Literal(r["desc"]["value"], lang="fr")
            g.add((uri, SCHEMA.description, text))
            d = MTR[f"description/{item}"]
            g.add((uri, DT.hasDescription, d))
            g.add((d, RDF.type, DT.Description))
            g.add((d, DT.shortDescription, text))

        # --- Localisation (modèle DATAtourisme) ----------------------------
        # lieu --dt:isLocatedAt--> place (dt:Place, aussi schema:Place)
        #                           ├─ schema:geo     --> coordonnées
        #                           └─ schema:address --> adresse (ville, pays)
        place = MTR[f"place/{item}"]
        g.add((uri, DT.isLocatedAt, place))
        g.add((place, RDF.type, DT.Place))       # classe attendue par dt:isLocatedAt
        g.add((place, RDF.type, SCHEMA.Place))

        address = MTR[f"address/{item}"]
        g.add((place, SCHEMA.address, address))
        g.add((address, RDF.type, SCHEMA.PostalAddress))
        g.add((address, SCHEMA.addressLocality, Literal(city_name, lang="fr")))
        g.add((address, SCHEMA.addressCountry, Literal("MA")))

        pt = parse_point(r["coord"]["value"])
        if pt:
            geo = MTR[f"geo/{item}"]
            g.add((place, SCHEMA.geo, geo))   # DATAtourisme : coordonnées sur la place
            g.add((uri, SCHEMA.geo, geo))     # schema.org : coordonnées sur le lieu
            g.add((geo, RDF.type, SCHEMA.GeoCoordinates))
            g.add((geo, SCHEMA.latitude, Literal(pt[0], datatype=XSD.decimal)))
            g.add((geo, SCHEMA.longitude, Literal(pt[1], datatype=XSD.decimal)))

        # Ville
        city_qid = qid(r["city"]["value"])
        city_uri = MTR[f"city/{slug(city_name)}"]
        if city_qid not in city_done:
            g.add((city_uri, RDF.type, MT.City))
            g.add((city_uri, RDFS.label, Literal(city_name, lang="fr")))
            g.add((city_uri, SCHEMA.name, Literal(city_name, lang="fr")))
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