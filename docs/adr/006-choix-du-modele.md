# ADR 006 : choix des modèles

- **Statut :** proposé
- **Date :** 22/12/2026

## Contexte
Comparaison par validation « un moteur laissé de côté ».

## Décision
Validation par moteur, sur le dataset courant (`data_md5` : `a6c9567d2cfca11ee2d3fbc8d2ab46b8`, identique à `data/flights.parquet.dvc`) :

| Tâche | Modèle | Mesure de validation | Référence |
|---|---|---|---|
| Santé | Régression logistique | rappel 0,8536 ; spécificité 0,8922 | run MLflow `707a50b54b5140f6bd87762be1a5cfee` |
| Type | Régression logistique | F1 macro 0,6809 | validation imbriquée par moteur, `models/test_type_metrics.json` et `models/type_experiments.csv`; aucun run MLflow correspondant retrouvé |
| RUL | LightGBM | RMSE 10,393 contre 12,734 pour la baseline | run MLflow `6aa168917eb741d9b4493d3366320a8c` |

Les résultats sont ceux des artefacts présents et des runs associés à cette empreinte; aucune évaluation finale n'a été relancée.

## Alternatives écartées
Baselines : moins bonnes sur la mesure principale (pour la RUL, meilleure sur certains moteurs).

## Conséquences
Type et RUL n'atteignent pas leurs critères. La logistique permet des explications exactes.
Statut proposé : les critères d'acceptation restent non atteints pour le type et la RUL; la validation humaine et le déploiement n'ont pas clos les points ouverts.
