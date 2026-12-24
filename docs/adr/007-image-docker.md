# ADR 007 : contenu de l'image

- **Statut :** proposé
- **Date :** 22/12/2026

## Contexte
Le code change moins souvent que les modèles et les données.

## Décision
Image : code et bibliothèques figées. Modèles, données, corpus, index, journaux et secrets fournis au lancement.

## Alternatives écartées
Modèle dans l'image : déploiement plus simple, mais une image à reconstruire à chaque modèle.

## Conséquences
Il faut transmettre les modèles séparément.
