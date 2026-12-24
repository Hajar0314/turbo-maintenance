# ADR 006 : choix des modèles

- **Statut :** proposé
- **Date :** 22/12/2026

## Contexte
Comparaison par validation « un moteur laissé de côté ».

## Décision
Santé : régression logistique (rappel 0,854, spécificité 0,892). Type : régression logistique (F1 macro 0,681). RUL : LightGBM (RMSE 10,393 contre baseline 12,734). Source : étude, section 5.4. Run MLflow : à compléter. data_md5 : à compléter.

## Alternatives écartées
Baselines : moins bonnes sur la mesure principale (pour la RUL, meilleure sur certains moteurs).

## Conséquences
Type et RUL n'atteignent pas leurs critères. La logistique permet des explications exactes.
