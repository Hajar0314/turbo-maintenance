# ADR 003 : seuil santé choisi par le coût

- **Statut :** accepté
- **Date :** 24/12/2026

## Contexte
L'ADR 001 choisit le seuil sous un rappel minimal de 0,85, en protégeant le moteur le moins bien servi. Il ne donne pas de prix aux erreurs.

## Décision
Coût = vols sains faussement alertés × 1 + vols dégradés sans alarme × 5. Ces poids sont relatifs, pas des montants monétaires.
On retient le seuil le moins cher avec un rappel d'au moins 0,85 et une spécificité d'au moins 0,80, mesurés sur la validation par moteur (développement seulement).
La persistance de l'ADR 001 est conservée.

| Option | Seuil | Rappel | Spécificité | Vols sains faussement alertés | Vols dégradés sans alarme | Coût |
|---|---:|---:|---:|---:|---:|---:|
| Seuil précédent (ADR 001) | 0.4183 | 0.8536 | 0.8922 | 61 | 190 | 1011 |
| Candidat retenu par les deux critères | 0.3500 | 0.9083 | 0.8551 | 82 | 119 | 677 |
| Rejeté : spécificité insuffisante | 0.1000 | 1.0000 | 0.1519 | 480 | 0 | 480 |

Le seuil 0.3500 a été appliqué au bundle livré `models/health.joblib`. Le seuil 0.4183 reste celui utilisé pour les résultats du test final consignés ci-dessous et dans la fiche; le test final n'a pas été rejoué.

## Alternatives écartées
- **Formule du seuil théorique :** le modèle utilise `class_weight="balanced"`, ses probabilités ne sont pas calibrées.
- **Meilleur F1 :** il ne tient pas compte des coûts choisis.

## Conséquences
- Les résultats publiés du test final correspondent au seuil 0.4183; ils ne mesurent pas les performances au seuil livré 0.3500.
- Le critère de spécificité agrégé ne garantit pas la même spécificité sur chaque moteur; la décision opérationnelle reste humaine.
