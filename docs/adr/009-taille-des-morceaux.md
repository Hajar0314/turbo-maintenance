# ADR 009 : taille des morceaux

- **Statut :** accepté
- **Date :** 24/12/2026

## Contexte
La taille change la recherche et ce que lit le LLM.

## Décision
L'index de production reste à 60 mots avec chevauchement 15. Mesure reproduite le 24/12/2026 avec `bge-m3:latest`, via l'Ollama de Windows depuis WSL; les durées sont celles de la construction de l'index, et hit@k est calculé sur le jeu de questions d'évaluation.

| Taille (mots) | Chevauchement | Morceaux | Construction (s) | hit@1 | hit@3 |
|---:|---:|---:|---:|---:|---:|
| 30 | 10 | 170 | 30.9 | 0.87 | 0.93 |
| 60 | 15 | 80 | 25.8 | 0.93 | 0.93 |
| 150 | 30 | 34 | 19.2 | 0.93 | 1.00 |

150/30 obtient hit@3 1,00 contre 0,93 pour 60/15; les deux tailles ont hit@1 0,93. 60/15 est retenu pour la livraison. Ces durées ne mesurent ni la latence des réponses ni leur qualité.

## Alternatives écartées
30/10 : hit@1 plus bas (0,87). 150/30 : hit@3 supérieur (1,00 contre 0,93), mais morceaux plus longs; 60/15 est retenu.

## Conséquences
Des morceaux plus longs réduisent le nombre de morceaux et le temps mesuré de construction; 60/15 reste le choix livré.
