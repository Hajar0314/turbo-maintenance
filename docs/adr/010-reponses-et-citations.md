# ADR 010 : réponses et citations

- **Statut :** proposé
- **Date :** 22/12/2026

## Contexte
L'assistant doit citer ses sources et s'abstenir sinon.

## Décision
k = 3, seuil 0,45, JSON imposé, seules les sources fournies sont gardées, phrase fixe si rien n'est trouvé. Embedding bge-m3 (hit@3 0,93), LLM llama3.2:3b (13/15 acceptables, 5/5 refus hors corpus).
Ces chiffres étaient déjà consignés dans les documents copiés; la nouvelle exécution demandée n'a pas pu les reproduire, Ollama étant injoignable. Les jugements « acceptables » et « refus hors corpus » sont subjectifs et restent **à relire par l'équipe** avant acceptation.

## Alternatives écartées
gemma3:4b : 11/15. nomic-embed-text : hit@3 0,80.

## Conséquences
Une source citée ne prouve pas que la réponse est juste.
