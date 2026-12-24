# ADR 001 — Persistance de l'alarme santé et seuil robuste

- **Statut :** accepté
- **Date :** 20/12/2026

## Contexte

Sur l'ancien test DS02, un seuil choisi sur les vols groupés donnait une spécificité de 0,28 ; le moteur 14 déclenchait 31 fausses alertes sur 35 vols sains. Ce test a déjà été utilisé et ne peut pas servir à régler le modèle actuel.

La santé est une tâche sensible aux faux négatifs, mais une alerte permanente sur les moteurs sains est également coûteuse. Une moyenne globale peut masquer un moteur particulièrement mal traité.

## Décision

1. Choisir le seuil à partir des prédictions hors apprentissage des moteurs de développement, sous une contrainte de rappel minimal de 0,85.
2. Parmi les seuils admissibles, maximiser d'abord la spécificité du moteur le moins bien servi, puis la spécificité groupée.
3. Déclencher l'alarme après **deux vols consécutifs** au-dessus du seuil et la maintenir levée ensuite. La règle est enregistrée avec le modèle.
4. Afficher les résultats santé par moteur à l'entraînement et au rapport final.
5. Pour un moteur sans historique, appliquer le seuil simple : la persistance ne peut pas être calculée.

L'implémentation est dans `turboai.evaluate` (`choose_threshold_robust`, `persistent_alarm`, `health_per_engine`) et dans le pipeline API.
Le seuil livré a ensuite été recalculé par le critère de coût de l'ADR 003 : il vaut 0.3500. Les résultats du test final ci-dessous ont été mesurés auparavant avec 0.4183 et ne caractérisent pas le seuil livré.

## Vérification

Sur la validation par moteur du jeu fusionné : rappel 0,854 et spécificité 0,892. Sur le test final utilisé une seule fois : rappel 0,856, spécificité 0,969 et ROC-AUC 0,952.

Ces chiffres agrégés ne garantissent pas le rappel minimal sur chaque moteur : le rappel observé varie de 0,652 à 1,000. Le moteur 3012 a une spécificité de 0,806 (7 fausses alertes sur 36 vols sains). L'alarme protège le pire moteur sur les prédictions de validation utilisées pour le réglage, pas contre toute variation future.

Les explorations précédentes sur DS02 seul (spécificité 0,91 sans persistance, 0,97 avec deux vols ; rappel 0,77 puis 0,80) sont historiques et ne remplacent pas les résultats du jeu fusionné.

## Alternatives écartées

- **Seuil groupé seul :** il ne protège pas suffisamment un moteur isolé, comme l'a montré l'ancien test DS02.
- **Pas de persistance (`k = 1`) :** un pic isolé peut déclencher une alerte.
- **Trois vols consécutifs (`k = 3`) :** l'exploration DS02 a montré une baisse de rappel (0,70).
- **Moyenne mobile des capteurs :** moins bonne spécificité dans l'exploration, et risque de lisser le début d'une dégradation.

## Conséquences

- L'alarme peut arriver au moins un vol après le premier dépassement de seuil. Ce délai doit rester visible dans l'interface et les rapports.
- Le rappel par moteur doit être examiné, pas seulement la valeur agrégée.
- Le modèle recommande une inspection ; il ne déclenche aucune action de maintenance.
- Le test final ayant été utilisé, toute nouvelle comparaison de seuils exige un nouveau jeu de test indépendant.

Voir aussi [l'étude de conception](../etude-de-conception.md#5-résultats) et [ADR 002 sur le découpage des données](002-fusion-datasets-test-final.md).
