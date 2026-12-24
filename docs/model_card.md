# Fiche du modèle TurboAI

Version : 1.0.0

## Usage prévu
Aider à repérer la dégradation d'un turboréacteur à partir d'un résumé de vol. La décision reste humaine.
Ne pas l'utiliser sur des moteurs réels : les données sont simulées (NASA N-CMAPSS).

## Données
34 moteurs (DS01, DS02, DS03) : 24 pour le développement, 10 pour le test final.

## Modèles
Santé (dégradé ou non), type de dégradation et durée de vie restante (RUL).

## Seuil d'alerte
Seuil du bundle local : 0.1000, choisi par coût sur la validation « un moteur laissé de côté » (développement seulement; voir ADR 003). L'ancien seuil était 0.4183.
Alarme après deux vols consécutifs au-dessus du seuil, puis maintenue.
Au nouveau seuil, la validation donne un rappel de 1.0000, une spécificité de 0.1519 et 24 moteurs avec fausse alerte (coût relatif 24.0). Ces mesures ne sont pas celles du test final.

## Résultats du test final (779 vols), mesurés avec l'ancien seuil 0.4183 (ADR 001)
| Tâche | Résultat | Référence |
|---|---|---|
| Santé | rappel 0,856 ; spécificité 0,969 ; ROC-AUC 0,952 | rappel par moteur de 0,652 à 1,000 |
| Type | F1 macro 0,588 | baseline 0,358 ; cible 0,80 non atteinte |
| RUL | RMSE 7,77 | baseline 10,22 ; cible de 30 % d'amélioration non atteinte |

Le test final n'a pas été rejoué après le changement de seuil. Le rappel et la spécificité ci-dessus correspondent à l'ancien seuil et ne décrivent pas les performances au seuil 0.1000.

## Limites
- Un moteur non signalé n'est pas garanti sain.
- Le type de dégradation est indicatif.
- La RUL ne doit pas décider seule d'une dépose.
- Les explications décrivent le modèle, pas la cause mécanique.
