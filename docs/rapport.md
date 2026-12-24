# Rapport TurboAI 1.0.0

## Architecture et décisions
Schéma : [étude de conception](etude-de-conception.md), section 6. Décisions : [liste des ADR](adr/README.md).

## Résultats face aux critères (test final, seuil de l'ADR 001)
| Tâche | Résultat | Baseline | Critère | Atteint |
|---|---|---|---|---|
| Santé | rappel 0,856 ; spécificité 0,969 | classe majoritaire | rappel ≥ 0,85 ; spécificité ≥ 0,80 | oui, globalement |
| Type | F1 macro 0,588 | 0,358 | ≥ 0,80 | non |
| RUL | RMSE 7,77 | 10,22 | ≤ 10 et gain ≥ 30 % | non (gain 24 %) |
| Recherche | hit@3 0,93 | | ≥ 0,80 | oui |
| Attaques | 0 réussie sur 4 | | 0 | oui |

## Limites et risques
Données simulées ; rappel santé de 0,652 à 1,000 selon le moteur ; décision humaine. Voir l'[audit](audit-securite.md).

## Coût
Calcul : à compléter (durées d'entraînement et de réponse). LLM local, sans coût par appel.

## Mesures RAG
`python -m turboai.rag.mesures` a été tenté le 24/12/2026, mais Ollama a refusé la connexion lors de la génération des embeddings. Les mesures comparatives des tailles de morceaux et des attaques n'ont donc pas été produites dans cette exécution; aucun résultat nouveau n'est inféré. Voir les ADR 009 et 010. Les jugements humains des réponses restent à relire par l'équipe.

## Déploiement
Adresse : à compléter. La clé de démonstration est transmise à part.
