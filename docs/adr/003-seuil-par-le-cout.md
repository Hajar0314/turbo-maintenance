# ADR 003 : seuil santé choisi par le coût

- **Statut :** proposé
- **Date :** 22/12/2026

## Contexte
L'ADR 001 choisit le seuil sous un rappel minimal de 0,85, en protégeant le moteur le moins bien servi. Il ne donne pas de prix aux erreurs.

## Décision
Coût = moteurs avec fausse alerte × 1 + vols dégradés sans alerte × 5 (coûts relatifs, hypothèses à valider).
On retient le seuil le moins cher avec un rappel d'au moins 0,85, mesuré sur la validation par moteur (développement seulement).
La persistance de l'ADR 001 est conservée.

| Option | Seuil | Rappel | Spécificité | Coût |
|---|---:|---:|---:|---:|
| Seuil actuel (ADR 001) | à compléter | | | |
| Seuil le moins cher | à compléter | | | |

## Alternatives écartées
- **Formule du seuil théorique :** le modèle utilise `class_weight="balanced"`, ses probabilités ne sont pas calibrées.
- **Meilleur F1 :** il ne tient pas compte des coûts choisis.

## Conséquences
- Les résultats du test final publiés correspondent à l'ancien seuil. Le test n'est pas rejoué.
- Ce critère ne protège plus explicitement le pire moteur : vérifier les résultats par moteur avant d'accepter.
