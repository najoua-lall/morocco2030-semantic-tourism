# Morocco 2030 Semantic Tourism

Plateforme Web sémantique pour valoriser le tourisme marocain : Knowledge Graph RDF construit à partir de sources hétérogènes (Wikidata, OpenStreetMap, open data), ontologie OWL, triple store Apache Jena Fuseki, requêtes SPARQL, application Spring Boot.

## Structure

| Dossier | Contenu |
|---|---|
| `ontology/` | Ontologie `morocco2030.ttl` (fr/en/ar) et son guide |
| `data-importer/` | Scripts d'extraction et de transformation en RDF |
| `data/` | Données RDF générées |
| `tools/` | Outils de validation |
| `docs/captures/` | Captures Protégé (hiérarchie, OntoGraf, inférence) |

## Avancement

- [x] Étape 3 : ontologie v2 (85 classes, vérifiée avec HermiT)
- [x] Étape 4 (partie 1) : importeur Wikidata
- [ ] Source 2 : OpenStreetMap
- [ ] Source 3 : CSV open data
- [ ] Étape 5 : Fuseki
- [ ] Étape 6 : requêtes SPARQL
- [ ] Étape 7 : backend et frontend
- [ ] Étape 8 : JSON-LD et métadonnées
- [ ] Étapes 9 et 10 : tests, rapport, soutenance

## Démarrage rapide

```bash
# Vérifier l'ontologie
pip install rdflib
python tools/validate_ontology.py ontology/morocco2030.ttl

# Importer des données Wikidata
cd data-importer
pip install -r requirements.txt
python wikidata_import.py "Meknès" ../data/wikidata_meknes.ttl
```

Pour tester l'inférence : ouvrir `ontology/morocco2030.ttl` dans Protégé, puis *Reasoner → HermiT → Start reasoner* (voir `ontology/ONTOLOGIE_GUIDE.md`).

## Ontologie DATAtourisme (non incluse)

Télécharger `datatourisme.ttl` depuis https://gitlab.adullact.net/adntourisme/datatourisme (projet `ontology`) et le placer dans `ontology/` pour l'ouvrir dans Protégé.

## Sources et licences

| Source | Licence |
|---|---|
| Wikidata | CC0 |
| OpenStreetMap | ODbL (attribution obligatoire) |
| data.gov.ma | à vérifier par jeu de données |
| Ontologie DATAtourisme (alignement) | CC BY-SA (core) ; GPL-3.0 (extras) |

Les données relatives aux stades, matchs et affectations ne sont publiées que si elles sont confirmées par une source officielle ; sinon elles sont marquées *Candidat* ou *Illustratif*.

## Équipe

À compléter.