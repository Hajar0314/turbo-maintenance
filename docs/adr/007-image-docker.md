# ADR 007 : contenu de l'image

- **Statut :** accepté
- **Date :** 24/12/2026

## Contexte
Le code change moins souvent que les modèles et les données.

## Décision
Image : code et bibliothèques figées. Modèles, données, corpus, index, journaux et secrets fournis au lancement.

## Alternatives écartées
Modèle dans l'image : déploiement plus simple, mais une image à reconstruire à chaque modèle.

## Conséquences
Il faut transmettre les modèles séparément.
Vérification : l'image locale `turboai:1.0.0` a démarré avec Compose; `/health`, `/stats` et `/v1/explain` ont répondu. La publication GHCR de `v1.0` a ensuite réussi; après déplacement du tag final, `docker pull` a vérifié l'image `v1.0` au digest `sha256:12c7db1bc6fc2ce5facf952a8bbcc0ec01291f998328d0b4fbdd41fccf47c68c`. La CI du tag final est verte. Aucun secret ni modèle n'est incorporé à l'image.
