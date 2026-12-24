# ADR 008 : déploiement et retour arrière

- **Statut :** proposé
- **Date :** 22/12/2026

## Contexte
Un PC sans le code doit pouvoir lancer TurboAI.

## Décision
Image publiée sur ghcr.io au tag v*, deploy/compose.yaml, modèles copiés depuis la sauvegarde. Retour arrière : ancien tag dans TURBOAI_IMAGE (essai et durée : à compléter).
Vérification locale du 24/12/2026 : `docker compose up -d --build` a construit `turboai:1.0.0`; les trois services étaient sains. Le test du retour arrière avec `deploy/compose.yaml` et la durée restent à faire après publication.

## Alternatives écartées
Construire sur place : version non garantie.

| Plateforme | Apport | Coût | Utile quand |
|---|---|---|---|
| Compose (retenu) | simple, local | une seule machine | un prototype |
| Kubeflow Pipelines | pipelines planifiés sur Kubernetes | un cluster à gérer | beaucoup de modèles et d'équipes |
| Azure ML | service géré | facturation, dépendance au fournisseur | organisation déjà sur Azure |

## Conséquences
Une version antérieure à 1.0.0 n'a pas d'image publiée.
