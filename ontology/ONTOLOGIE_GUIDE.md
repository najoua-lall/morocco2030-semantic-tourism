# Guide de l'ontologie Morocco 2030 (v2.0)

Fichier : `morocco2030.ttl` — à ouvrir dans Protégé (*File → Open…*).

## 1. Ce qu'elle contient

| Bloc | Contenu |
|---|---|
| Territoires | Région, Province, Ville, Village |
| Patrimoine | Monument (porte/bab, palais, kasbah, ksar, remparts, fondouk), Médersa, Médina, Mellah, sites religieux (mosquée, zaouïa, mausolée, synagogue), site archéologique, musée |
| Savoir-faire | Souk, atelier, tannerie, coopérative (dont coopérative d'argan) |
| Bien-être | Hammam, spa |
| Nature | Plage, cascade, montagne, oasis, dunes, gorges, lac, parc national |
| Hébergement | Hôtel, maison d'hôtes, **riad**, hôtel-kasbah, bivouac désertique, camping, auberge |
| Gastronomie | Restaurant, café traditionnel, stand de cuisine de rue, pâtisserie |
| Transport | Gare, aéroport, gare routière, port |
| Événements | Festival, **moussem**, événement sportif ; Circuit touristique |
| Vocabulaires | 10 catégories, 7 pratiques culturelles (gnaoua, tbourida, ahidous, aïssaoua, thé à la menthe, négafa, chouafa), 12 types d'artisanat, 15 plats (dont 4 de cuisine de rue) |
| Provenance | `DataSource` (Wikidata, OSM, data.gov.ma + licences), `collectedOn`, `source`, `fromDataset`, `hasVerificationStatus` (Confirmé / Candidat / Illustratif) |
| Référence | Les 12 régions et leurs chefs-lieux |

Tous les labels sont en **français, anglais et arabe**.

## 2. Ce qui la rend différente

1. **Spécifique au Maroc** : kasbah, ksar, médersa, zaouïa, mellah, fondouk, riad, moussem, hammam, tannerie, gnaoua, etc.
2. **Statut de vérification** : chaque donnée peut être marquée *Confirmé*, *Candidat* ou *Illustratif*, comme l'exige la fiche (pas de faits non confirmés sur les stades ou les matchs).
3. **Six classes définies** classées par le raisonneur (voir §4).
4. **Transitivité** : `locatedIn` (et son inverse `contains`) fait remonter un site jusqu'à sa région.
5. **Pratiques culturelles reliées aux lieux** : `featuresPractice` (ex. le festival d'Essaouira met en valeur la musique gnaoua).

## 3. Alignement avec d'autres vocabulaires

- **schema.org** : chaque classe a un parent schema.org quand il existe (`schema:Museum`, `schema:Restaurant`, `schema:TouristAttraction`, `schema:Event`…).
- **DATAtourisme 3.2.2** : alignement par `rdfs:subClassOf` sur des classes qui existent dans `datatourisme.ttl` (`dt:Hammam`, `dt:Mosque`, `dt:Palace`, `dt:Museum`, `dt:Stadium`, `dt:Festival`, `dt:PointOfInterest`…). Ces classes sont déclarées en fin de fichier (section 24) pour que le fichier s'ouvre seul.
- Le **souk** n'est pas aligné sur `dt:Market` : DATAtourisme modélise le marché comme un événement ; le lien est donné en commentaire.

## 4. Tester l'inférence dans Protégé

1. *File → Open…* `morocco2030.ttl`.
2. *Reasoner → HermiT → Start reasoner*, puis coche *Show Inferences*.
3. Vérifie dans *Individuals* :

| Individu | Inférence attendue |
|---|---|
| Bab Mansour | `Monument`, `HeritageSite`, `TouristSite`, `TouristAttraction`, `dt:PointOfInterest`, et situé dans `Fès-Meknès` |
| Meknès, Fès | `HeritageCity` (ils contiennent un site patrimonial) |
| Fès el-Bali | `UnescoSite` (car `unescoListed = true`) |
| Médersa Bou Inania | `MedinaSite` (elle est dans une médina) |
| Région Fès-Meknès | `contains` Meknès, Fès, Bab Mansour, Fès el-Bali, la médersa |

Ces résultats ont été vérifiés avec HermiT : ontologie cohérente, aucune classe insatisfiable.

## 5. Pièges connus

- **Ouvre `morocco2030.ttl` seul pour le raisonneur.** Le fichier `datatourisme.ttl` complet utilise `xsd:time`, que HermiT ne gère pas : le raisonneur échoue si les deux sont fusionnés. Ce n'est pas un défaut de ton ontologie. ELK passe mais ignore l'inverse `contains`, donc il ne fait pas l'inférence « Ville patrimoniale ».
- **`xsd:date` est interdit** pour la même raison ; on utilise `xsd:dateTime` (`collectedOn`).
- Les **noms arabes** sont à relire avant la soutenance. Les noms des régions et leurs chefs-lieux viennent de Wikipedia (noms anglais) ; les labels arabes sont donnés de mémoire.
- Les **exemples** (section 23) sont tous *Illustratifs* : à supprimer quand les vraies données sont chargées.
- **Chouafa** : désigne la voyante traditionnelle (la *négafa* est la spécialiste du mariage). Présentée comme pratique culturelle, sans caution.
- **Espace de noms** : `example.org` à remplacer partout (ontologie et importeur) avant le rendu.
- **Licences** : DATAtourisme core est sous CC BY-SA, l'extra sous GPL-3.0. À citer dans le rapport.
