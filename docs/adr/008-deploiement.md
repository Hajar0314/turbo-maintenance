# ADR 008 : déploiement et retour arrière

- **Statut :** proposé
- **Date :** 22/12/2026

## Contexte
Un PC sans le code doit pouvoir lancer TurboAI.

## Décision
Image publiée sur ghcr.io au tag v*, deploy/compose.yaml, modèles copiés depuis la sauvegarde. Retour arrière : ancien tag dans TURBOAI_IMAGE (essai et durée : à compléter).
Vérification locale du 24/12/2026 : `docker compose up -d --build` a construit `turboai:1.0.0`; les trois services étaient sains. Le push GHCR du tag `v1.0` a échoué avec `error from registry: denied` pendant la publication du manifeste; aucun tag `v1.0.1` n'a donc été publié.

Essai local, sans publication : `deploy/compose.yaml` a lancé les alias locaux `v1.0.1` puis `v1.0`, tous deux pointant vers la même image `turboai:1.0.0`. Temps jusqu'à l'état sain API + interface : 3,06 s puis 4,87 s. Les deux réponses API annonçaient `1.0.0`; cela ne valide pas un vrai retour arrière entre deux images distinctes.

## Alternatives écartées
Construire sur place : version non garantie.

| Plateforme | Apport | Coût | Utile quand |
|---|---|---|---|
| Compose (retenu) | simple, local | une seule machine | un prototype |
| Kubeflow Pipelines | pipelines planifiés sur Kubernetes | un cluster à gérer | beaucoup de modèles et d'équipes |
| Azure ML | service géré | facturation, dépendance au fournisseur | organisation déjà sur Azure |

## Conséquences
Une version antérieure à 1.0.0 n'a pas d'image publiée.
ADR proposé : l'accès GHCR doit être corrigé et le retour arrière retesté sur deux images réellement publiées avant acceptation.
