#!/usr/bin/env python3
"""Verifie que chaque terme DATAtourisme (dt:) utilise par le projet existe vraiment
dans l'ontologie officielle datatourisme.ttl.

Fichiers controles :
  - l'ontologie du projet (morocco2030.ttl) ;
  - les donnees produites par les importeurs (data/*.ttl), si on les donne.

Usage :
    python tools/check_datatourisme.py ontology/datatourisme.ttl ontology/morocco2030.ttl "data/*.ttl"
Code de sortie 1 s'il y a au moins un terme introuvable (utile pour les tests).
"""
import sys
import glob
from rdflib import Graph, URIRef, RDF, RDFS, OWL

DT = "https://www.datatourisme.fr/ontology/core#"
OLD_DT = "https://www.datatourisme.gouv.fr/ontology/core#"   # ancienne adresse


def label_fr(g, u):
    for l in g.objects(u, RDFS.label):
        if getattr(l, "language", None) == "fr":
            return str(l)
    return ""


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)

    ref = Graph().parse(sys.argv[1], format="turtle")
    classes = {s for s in ref.subjects(RDF.type, OWL.Class) if str(s).startswith(DT)}
    props = {s for t in (OWL.ObjectProperty, OWL.DatatypeProperty)
             for s in ref.subjects(RDF.type, t) if str(s).startswith(DT)}
    version = next(ref.objects(URIRef(DT.rstrip("#")), OWL.versionIRI), "?")
    print(f"DATAtourisme : {len(classes)} classes, {len(props)} proprietes (version {version})")
    if not classes:
        sys.exit("Aucune classe dt: trouvee : verifiez l'espace de noms du fichier (.fr et non .gouv.fr).")

    # PowerShell ne remplace pas data/*.ttl par la liste des fichiers : on le fait ici.
    files = [f for arg in sys.argv[2:] for f in sorted(glob.glob(arg))]
    errors = 0
    for f in files:
        g = Graph().parse(f, format="turtle")
        used = {term for t in g for term in t if isinstance(term, URIRef) and str(term).startswith(DT)}
        old = {term for t in g for term in t if isinstance(term, URIRef) and str(term).startswith(OLD_DT)}

        print(f"\n== {f} : {len(used)} termes dt: utilises")
        for term in sorted(used, key=str):
            name = str(term)[len(DT):]
            if term in classes:
                print(f"  [OK] classe     dt:{name:28} {label_fr(ref, term)}")
            elif term in props:
                print(f"  [OK] propriete  dt:{name:28} {label_fr(ref, term)}")
            else:
                print(f"  [ERREUR] dt:{name} n'existe pas dans DATAtourisme")
                errors += 1
        if old:
            print(f"  [ERREUR] {len(old)} termes utilisent l'ancienne adresse .gouv.fr")
            errors += len(old)

    print(f"\nResultat : {'SUCCES' if errors == 0 else 'ECHEC'} ({errors} erreur(s))")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()