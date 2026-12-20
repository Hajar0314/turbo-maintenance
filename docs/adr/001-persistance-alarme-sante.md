# ADR 001 : alarme de santé avec persistance et seuil protégeant le pire moteur

- **Statut :** proposé (à confirmer par la validation sur la fusion DS01 + DS02 + DS03)
- **Date :** 20/12/2026

## Contexte
Au test final DS02, le classement des vols était bon (ROC-AUC 0,90) mais la spécificité tombait à 0,28 : le seuil 0,358 avait été réglé
sur la spécificité de tous les vols groupés et ne se transférait pas. Le moteur 14 produisait 31 fausses alertes sur 35 vols sains.

## Décision
1. Alarme après `k = 2` vols consécutifs au-dessus du seuil, puis maintenue (`evaluate.locked_alarm`), enregistrée avec le modèle.
2. Seuil choisi sous la contrainte de rappel (0,85) en maximisant la spécificité du pire moteur, puis la spécificité groupée
   (`evaluate.choose_threshold_robust`).
3. Rappel et spécificité de chaque moteur affichés à chaque entraînement (`evaluate.health_per_engine`).

Mesuré en exploration sur les 9 moteurs de DS02 (un moteur laissé de côté, seuil 0,5, variables brutes) : spécificité 0,91 sans
persistance, 0,97 avec `k = 2`, rappel 0,77 puis 0,80. Ce chiffre n'est pas un test final : les moteurs 11, 14 et 15 avaient déjà servi.

## Alternatives écartées
- **Moyenne mobile des variables** : spécificité plus faible (0,79 à 0,85) et pire moteur à 0,04 à 0,33. Elle lisse aussi le début de dégradation.
- **`k = 3`** : spécificité 0,98 mais rappel 0,70 : trop de dégradations manquées.
- **Variables relatives au moteur pour la santé** : pire moteur à 0,27 à 0,33.

## Conséquences
- L'alarme arrive au moins `k - 1` vols après le premier vol au-dessus du seuil. À surveiller : le nombre de vols entre le début réel
  de la dégradation et la première alarme (`turboai.report`).
- Un moteur absent de l'historique n'a pas de persistance (seuil simple).
- Le test final se fait sur des moteurs jamais regardés (DS01 et DS03, partie `test`), une seule fois.
