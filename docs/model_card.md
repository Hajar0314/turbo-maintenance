# Fiche du modèle TurboAI

Version applicative : 1.0.0

Tag de livraison : `v1.0` (commit `aa514df`)

## Usage prévu
Aider à repérer la dégradation d'un turboréacteur à partir d'un résumé de vol. La décision reste humaine.
Ne pas l'utiliser sur des moteurs réels : les données sont simulées (NASA N-CMAPSS).

## Données
34 moteurs (DS01, DS02, DS03) : 24 pour le développement, 10 pour le test final.

## Modèles
Santé (dégradé ou non), type de dégradation et durée de vie restante (RUL).

## Seuil d'alerte
Seuil livré dans `models/health.joblib` : 0.3500 (voir ADR 003).
Alarme après deux vols consécutifs au-dessus du seuil, puis maintenue.
Sur la validation « un moteur laissé de côté » (développement seulement), le seuil donne un rappel de 0.9083, une spécificité de 0.8551, 82 vols sains faussement alertés, 119 vols dégradés sans alarme et un coût relatif de 677.
Le seuil 0.1000 est rejeté : sa spécificité de validation est 0.1519, sous le minimum de 0.80.
Les fichiers de modèles ne sont pas inclus dans Git ni dans l'image GHCR; ils doivent être fournis séparément depuis une sauvegarde de confiance.

## Résultats du test final (779 vols), mesurés avec l'ancien seuil 0.4183 (ADR 001)
| Tâche | Résultat | Référence |
|---|---|---|
| Santé | rappel 0,856 ; spécificité 0,969 ; ROC-AUC 0,952 | rappel par moteur de 0,652 à 1,000 |
| Type | F1 macro 0,588 | baseline 0,358 ; cible 0,80 non atteinte |
| RUL | RMSE 7,77 | baseline 10,22 ; cible de 30 % d'amélioration non atteinte |

Le test final n'a pas été rejoué après le changement du seuil livré. Les résultats ci-dessus ont été mesurés au seuil 0.4183; ils ne décrivent pas les performances au seuil 0.3500.

## Limites
- Un moteur non signalé n'est pas garanti sain.
- Le type de dégradation est indicatif.
- La RUL ne doit pas décider seule d'une dépose.
- Les explications décrivent le modèle, pas la cause mécanique.
