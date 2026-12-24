# ADR 006 : choix des modèles

- **Statut :** proposé
- **Date :** 24/12/2026

## Contexte
Comparaison par validation « un moteur laissé de côté ».

## Décision proposée
Les modèles livrés pour le prototype sont sélectionnés par validation groupée par moteur, sur le dataset courant (`data_md5` : `a6c9567d2cfca11ee2d3fbc8d2ab46b8`, identique au pointeur `data/flights.parquet.dvc`) :

| Tâche | Modèle | Mesure de validation | Référence |
|---|---|---|---|
| Santé | Régression logistique | seuil livré 0,3500 : rappel 0,9083 ; spécificité 0,8551; coût relatif 677 | ADR 003; validation développement |
| Type | Régression logistique | F1 macro 0,6809 | validation imbriquée par moteur, `models/test_type_metrics.json` et `models/type_experiments.csv`; aucun run MLflow correspondant retrouvé |
| RUL | LightGBM | RMSE 10,393 contre 12,734 pour la baseline | run MLflow `6aa168917eb741d9b4493d3366320a8c` |

Les mesures du test final enregistrées auparavant sont : santé (rappel 0,856, spécificité 0,969, ROC-AUC 0,952) au seuil ancien 0,4183; type F1 macro 0,588 (baseline 0,358, mesure antérieure); RUL RMSE 7,77 (baseline 10,22). Le test final n'a pas été relancé; ces résultats ne mesurent pas la santé au seuil livré 0,3500. Les artefacts de modèles restent hors Git.

## Alternatives écartées
Baselines : moins bonnes sur la mesure principale (pour la RUL, meilleure sur certains moteurs).

## Conséquences
La santé respecte les critères de validation du seuil livré. Le type n'atteint pas F1 macro 0,80 et la RUL n'atteint pas le gain de 30 % attendu; leurs sorties restent indicatives et ne doivent pas guider seules une maintenance réelle. L'ADR reste proposé en attente d'une décision explicite sur l'acceptation de ces modèles malgré les critères manqués. Aucun test final supplémentaire ne doit être lancé sur les moteurs déjà utilisés.
