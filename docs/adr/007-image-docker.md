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
Vérification : image `turboai:1.0.0` construite localement; les services Compose ont démarré sains et `/health`, `/stats`, `/v1/explain` ont répondu. Aucun secret ni modèle n'est incorporé à l'image.
