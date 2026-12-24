# ADR 009 : taille des morceaux

- **Statut :** proposé
- **Date :** 22/12/2026

## Contexte
La taille change la recherche et ce que lit le LLM.

## Décision
Actuel : 60 mots, chevauchement 15. Mesures (python -m turboai.rag.mesures) : à compléter pour 30, 60 et 150 mots.
La mesure demandée le 24/12/2026 n'a pas abouti : Ollama a refusé la connexion lors de la création du premier index. Aucun hit@k ni temps comparatif n'est rapporté ici. Décision provisoire; à reprendre avec Ollama et à relire par l'équipe.

## Alternatives écartées
30 ou 150 mots : à justifier avec les mesures.

## Conséquences
Des morceaux plus longs allongent la consigne.
