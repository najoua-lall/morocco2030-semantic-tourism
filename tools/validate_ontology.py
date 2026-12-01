#!/usr/bin/env python3
"""Verifie morocco2030.ttl : syntaxe, labels fr/en/ar, commentaires, datatypes.
Usage : python tools/validate_ontology.py ontology/morocco2030.ttl
"""
import sys
from rdflib import Graph, RDF, RDFS, OWL, XSD, Namespace, Literal

path = sys.argv[1] if len(sys.argv) > 1 else "ontology/morocco2030.ttl"
MT = Namespace("http://example.org/morocco2030/ontology#")
errors, warnings = [], []

g = Graph()
try:
    g.parse(path, format="turtle")
except Exception as e:
    print("ERREUR de syntaxe Turtle :", e)
    sys.exit(1)
print(f"[OK] Syntaxe Turtle valide ({len(g)} triplets)")

mt_classes = {c for c in g.subjects(RDF.type, OWL.Class) if str(c).startswith(str(MT))}
mt_props = {p for t in (OWL.ObjectProperty, OWL.DatatypeProperty)
            for p in g.subjects(RDF.type, t) if str(p).startswith(str(MT))}
print(f"[OK] {len(mt_classes)} classes et {len(mt_props)} proprietes dans l'espace mt:")

for c in sorted(mt_classes | mt_props):
    langs = {l.language for l in g.objects(c, RDFS.label) if isinstance(l, Literal)}
    if langs != {"fr", "en", "ar"}:
        errors.append(f"labels fr/en/ar incomplets : {c.split('#')[-1]} ({sorted(l for l in langs if l)})")
    if not any(True for _ in g.objects(c, RDFS.comment)):
        warnings.append(f"pas de commentaire : {c.split('#')[-1]}")

for c in mt_classes:
    defined = any(True for _ in g.objects(c, OWL.equivalentClass))
    if not defined and not any(True for _ in g.objects(c, RDFS.subClassOf)):
        errors.append(f"classe sans parent : {c.split('#')[-1]}")

# HermiT ne gere pas xsd:date / xsd:time
for s, p, o in g:
    if isinstance(o, Literal) and o.datatype in (XSD.date, XSD.time):
        errors.append(f"datatype non gere par HermiT ({o.datatype.split('#')[-1]}) : {s}")
for s, p, o in g.triples((None, RDFS.range, None)):
    if o in (XSD.date, XSD.time):
        errors.append(f"range non gere par HermiT : {s}")

statuses = {s for s in g.subjects(MT.hasVerificationStatus, None)}
print(f"[OK] {len(statuses)} individus ont un statut de verification")

for w in warnings[:10]:
    print("[AVERTISSEMENT]", w)
for e in errors:
    print("[ERREUR]", e)
print("\nResultat :", "ECHEC" if errors else "SUCCES", f"({len(errors)} erreurs, {len(warnings)} avertissements)")
sys.exit(1 if errors else 0)