# ADR 008 : déploiement et retour arrière

- **Statut :** proposé
- **Date :** 24/12/2026

## Contexte
Un PC sans le code doit pouvoir lancer TurboAI.

## Décision
Publier l'image sur GHCR avec les tags `v*`; lancer `deploy/compose.yaml` avec les modèles et données présents dans les dossiers attendus. Pour revenir en arrière, remettre l'ancien tag dans `TURBOAI_IMAGE` puis recréer les services.

Le 24/12/2026, l'exécution GHCR de l'ancien tag `v1.0` (commit `c16f25b`, run `51660316312`) a été relancée avec `--failed` et la publication a réussi. Le tag `v1.0.1`, vérifié absent localement et sur origin, a été créé sur le commit `578864f` et publié par la CI `51674258454`.

Lors de l'essai de retour arrière, avant le déplacement final du tag `v1.0`, les deux images tirées de GHCR avaient des digests distincts :

| Tag | Digest GHCR |
|---|---|
| `v1.0` (ancien commit `c16f25b`) | `sha256:e46568632b65ee91813228f4957b926b7c7a946f0c09753d0cf6db20733939cc` |
| `v1.0.1` (commit `578864f`) | `sha256:c7f8aa8b0d18b5437b1143f51f48c6d8c14753bbb6c5d314d13e7e20d2ca9847` |

Après le commit de documentation `aa514df`, le tag `v1.0` a été déplacé explicitement depuis `c16f25b`; la CI et la publication du nouveau tag ont réussi (run `51677471165`). Le clone propre et le pull de cette image finale ont confirmé le commit `aa514df` et le digest `sha256:12c7db1bc6fc2ce5facf952a8bbcc0ec01291f998328d0b4fbdd41fccf47c68c`. Le tag `v1.0.1` reste sur `578864f` et son image vérifiée avait le digest `sha256:c7f8aa8b0d18b5437b1143f51f48c6d8c14753bbb6c5d314d13e7e20d2ca9847`.

Essai du 24/12/2026 avec ces deux images publiées et `deploy/compose.yaml` : pour chaque image, `/health` a répondu 200 avec `model_loaded=true`, `/v1/explain` a répondu 200 avec un résumé de vol réel, et Streamlit a répondu 200 et affiché l'écran de connexion. L'authentification de l'interface et le tableau de bord après connexion n'ont pas été testés. Les deux images annoncent la version applicative `1.0.0`; les digests, et non ce champ, distinguent les images.

Retour de `v1.0.1` vers `v1.0` : 5,96 s entre le début de la recréation Compose avec `v1.0` et le premier `/health` sain avec le modèle chargé. Les conteneurs ont ensuite été arrêtés. Le `.env` temporaire à clés générées et les liens temporaires vers les dossiers locaux ont été supprimés sans être commités.

## Alternatives écartées
Construire sur place : version non garantie.

| Plateforme | Apport | Coût | Utile quand |
|---|---|---|---|
| Compose (retenu) | simple, local | une seule machine | un prototype |
| Kubeflow Pipelines | pipelines planifiés sur Kubernetes | un cluster à gérer | beaucoup de modèles et d'équipes |
| Azure ML | service géré | facturation, dépendance au fournisseur | organisation déjà sur Azure |

## Conséquences
Une version antérieure à 1.0.0 n'a pas d'image publiée.
L'accès GHCR et le retour arrière entre deux images publiées sont vérifiés. L'ADR reste proposé : le scénario sur une machine de déploiement séparée, avec les seuls fichiers de déploiement et les actifs copiés, ainsi que l'authentification de l'interface, reste à valider.
