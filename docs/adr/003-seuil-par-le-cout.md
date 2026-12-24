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
| Seuil précédent (ADR 001) | 0.4183 | 0.8536 | 0.8922 | 956 |
| Seuil retenu (validation, développement seulement) | 0.1000 | 1.0000 | 0.1519 | 24 |

## Alternatives écartées
- **Formule du seuil théorique :** le modèle utilise `class_weight="balanced"`, ses probabilités ne sont pas calibrées.
- **Meilleur F1 :** il ne tient pas compte des coûts choisis.

## Conséquences
- Les résultats du test final publiés correspondent à l'ancien seuil. Le test n'est pas rejoué.
- Ce critère ne protège plus explicitement le pire moteur : vérifier les résultats par moteur avant d'accepter.
- Avec les coûts relatifs choisis, le seuil 0.1000 partage le coût minimal de 24 avec 0.0500; le seuil le plus haut est retenu en cas d'égalité.
- L'alerte retenue augmente fortement les fausses alertes (24 moteurs en validation) : l'équipe doit valider les coûts et le compromis avant tout usage opérationnel.
