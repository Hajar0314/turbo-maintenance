# ADR 005 : clés et origines

- **Statut :** proposé
- **Date :** 22/12/2026

## Contexte
Trois rôles utilisent l'API.

## Décision
Clé dans l'en-tête X-API-Key, une par rôle, lue dans .env. Liste d'origines CORS, joker interdit.

## Alternatives écartées
Clé dans l'URL : elle finirait dans les journaux. Origine « * » : n'importe quelle page pourrait appeler l'API.

## Conséquences
Clés partagées par rôle : pas d'identité individuelle. Pas de limite de débit.
