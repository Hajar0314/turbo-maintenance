# ADR 005 : clés et origines

- **Statut :** accepté
- **Date :** 24/12/2026

## Contexte
Trois rôles utilisent l'API.

## Décision
Une clé distincte par rôle est lue depuis l'environnement (`.env` en local) et transmise dans `X-API-Key`. Les routes contrôlent ensuite le rôle minimal requis. Les secrets ne sont ni inclus dans les réponses ni écrits dans les journaux. CORS n'autorise que les origines configurées; le joker `*` empêche le démarrage.

Vérification : tests d'accès anonyme et par rôle, clés mal configurées, CORS et absence des clés dans les réponses/journaux; 209 tests passent dans l'environnement de développement. Les clés temporaires créées pour le test Compose ont été supprimées et n'ont pas été commitées.

## Alternatives écartées
Clé dans l'URL : elle finirait dans les journaux. Origine « * » : n'importe quelle page pourrait appeler l'API.

## Conséquences
Les clés sont partagées par rôle et ne donnent pas d'identité individuelle. Il n'y a pas de limitation de débit. L'audit ciblé n'a détecté aucun secret de production, mais ne constitue pas une preuve générale d'absence de secrets ni un audit d'intrusion. Les clés de démonstration doivent être remplacées au déploiement.
