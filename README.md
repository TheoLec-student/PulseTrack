# PulseTrack

Mini logiciel de bureau : on importe une séance (fréquence cardiaque en fonction du temps),
il calcule le **training load (TRIMP d'Edwards)**, l'enregistre dans une base locale DuckDB
et affiche le résultat avec le graphique de la FC.


## Utilisation

1. **Premier lancement** : fenêtre de création de profil.
   Obligatoires : pseudo (sans accent ni espace) et âge. Optionnels : FCmax, FCrepos, SV1, SV2.
2. **Importer des données** : choisir un fichier CSV. Le logiciel détecte les colonnes
   de temps et de fréquence cardiaque, et cherche une date. Sans date, il la demande (AAAA-MM-JJ).
3. **Stockage** : séance et mesures dans `data/data.db` ; le fichier brut est copié dans
   `data/<pseudo>/AAAA-MM-JJ.csv` (suffixe `_2`, `_3`… s'il y a deux séances le même jour).
4. **Calcul** : TRIMP d'Edwards, enregistré dans `sessions.trimp_edwards`.
5. **Affichage** : training load, détail par zone et graphique FC/temps. Les séances passées
   se rouvrent depuis la liste de gauche.

### Format accepté

csv
gpx
tcx
xlss

## Méthode : TRIMP d'Edwards

`TRIMP = Σ (minutes passées dans la zone × coefficient de la zone)`

| Zone | % FCmax | Coef. |
|---|---|---|
| Z1 | 50–60 | ×1 |
| Z2 | 60–70 | ×2 |
| Z3 | 70–80 | ×3 |
| Z4 | 80–90 | ×4 |
| Z5 | 90–100 | ×5 |

Sous 50 % de la FCmax, le coefficient est 0.

- **FCmax de référence** : celle du profil si renseignée, sinon la théorique `208 − 0,7 × âge`.
  Si la FC mesurée la dépasse, la valeur mesurée sert de FCmax pour cette séance (elle est stockée
  dans `sessions.fcmax_used`).
- **Durée de chaque mesure** : temps jusqu'à la mesure suivante. Un trou d'enregistrement
  est plafonné à 60 s (constante `MAX_GAP_S` dans `src/model/training_load.py`).

## Structure

```
main.py                     point d'entrée
data/
  data.db                   base DuckDB (créée au premier lancement)
  <pseudo>/                 fichiers bruts AAAA-MM-JJ.csv
src/
  model/                   
  controller/               
  view/                     
docs/

```



## Backlog
Analyser récupération entre séries d'exercices
Analyse de la fréquence cardiaque sommeil
Analyse de la variabilité de la fréquence cardiaque.
