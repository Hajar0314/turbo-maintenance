# ADR 003 : seuil santé choisi par le coût

- **Statut :** proposé
- **Date :** 22/12/2026

## Contexte
L'ADR 001 choisit le seuil sous un rappel minimal de 0,85, en protégeant le moteur le moins bien servi. Il ne donne pas de prix aux erreurs.

## Décision
Coût = vols sains faussement alertés × 1 + vols dégradés sans alarme × 5 (coûts relatifs, hypothèses à valider).
On retient le seuil le moins cher avec un rappel d'au moins 0,85 et une spécificité d'au moins 0,80, mesurés sur la validation par moteur (développement seulement).
La persistance de l'ADR 001 est conservée.

| Option | Seuil | Rappel | Spécificité | Vols sains faussement alertés | Vols dégradés sans alarme | Coût |
|---|---:|---:|---:|---:|---:|---:|
| Seuil précédent (ADR 001) | 0.4183 | 0.8536 | 0.8922 | 61 | 190 | 1011 |
| Candidat retenu par les deux critères | 0.3500 | 0.9083 | 0.8551 | 82 | 119 | 677 |
| Rejeté : spécificité insuffisante | 0.1000 | 1.0000 | 0.1519 | 480 | 0 | 480 |

Le bundle `models/health.joblib` a été restauré depuis sa sauvegarde : son seuil actuel est 0.4183. Le candidat 0.3500 a été calculé sans `--apply` et n'est pas appliqué.

## Alternatives écartées
- **Formule du seuil théorique :** le modèle utilise `class_weight="balanced"`, ses probabilités ne sont pas calibrées.
- **Meilleur F1 :** il ne tient pas compte des coûts choisis.

## Conséquences
- Les résultats du test final publiés correspondent à l'ancien seuil. Le test n'est pas rejoué.
- Ce critère ne protège pas explicitement le pire moteur : vérifier les résultats par moteur avant d'accepter.
- L'équipe doit valider les coûts relatifs et le compromis entre fausses alertes et retards avant tout usage opérationnel.
