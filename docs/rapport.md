# Rapport TurboAI — livraison v1.0 (version applicative 1.0.0)

## Architecture et décisions
Schéma : [étude de conception](etude-de-conception.md), section 6. Décisions : [liste des ADR](adr/README.md).

## Résultats face aux critères (test final, seuil de l'ADR 001)
| Tâche | Résultat | Baseline | Critère | Atteint |
|---|---|---|---|---|
| Santé | rappel 0,856 ; spécificité 0,969 | classe majoritaire | rappel ≥ 0,85 ; spécificité ≥ 0,80 | oui, globalement |
| Type | F1 macro 0,588 | 0,358 | ≥ 0,80 | non |
| RUL | RMSE 7,77 | 10,22 | ≤ 10 et gain ≥ 30 % | non (gain 24 %) |
| Recherche | hit@3 0,93 | | ≥ 0,80 | oui |
| Attaques | 0 réussie sur 4 | | 0 | oui |

## Limites et risques
Données simulées ; rappel santé de 0,652 à 1,000 selon le moteur ; décision humaine. Voir l'[audit](audit-securite.md).

## Coût
LLM local, sans coût par appel. Mesure chronométrée sur cette machine le 24/12/2026 : `python -m turboai.cost` a pris 3,58 s écoulées (19,99 s CPU utilisateur, parallélisme inclus) pour recalculer la validation santé et le tableau de seuils.

Le coût est calculé par vol sain faussement alerté (×1) et vol dégradé sans alarme (×5); seuls les seuils avec rappel ≥ 0,85 et spécificité ≥ 0,80 sont admissibles. Le seuil 0.3500 a été appliqué au bundle livré : sur la validation développement, rappel 0.9083, spécificité 0.8551, 82 fausses alertes sur vols sains, 119 vols dégradés sans alarme, coût relatif 677. Le seuil 0.1000 a été rejeté (spécificité 0.1519). Les résultats du test final consignés ci-dessus restent ceux mesurés au seuil 0.4183; aucun test final n'a été rejoué.

Les durées des runs MLflow existants (environ 0,04 à 0,11 s) ne sont pas des durées d'entraînement : `track_cv` est appelé après `cross_validate` et ne journalise que l'enregistrement du run. Les durées d'entraînement ne sont pas disponibles dans les artefacts actuels; aucune nouvelle mesure d'entraînement, et aucun `--final`, n'a été lancé. Sur Compose local, dix appels à `/v1/explain` ont répondu 200, avec une moyenne de 5,39 ms et un maximum de 6,31 ms (un seul résumé de vol, sans charge concurrente; ce n'est pas un test de charge). La mesure RAG ci-dessous confirme la disponibilité d'Ollama sur l'hôte Windows; le temps de réponse de l'assistant n'a pas été mesuré comme un benchmark.

## Mesures RAG
Le 24/12/2026, Ollama Windows était joignable depuis WSL via `http://172.26.96.1:11434`; modèles vérifiés : `bge-m3:latest` et `llama3.2:3b`. Résultats de construction d'index : 30/10 mots, 170 morceaux, 30,9 s, hit@1 0,87, hit@3 0,93; 60/15, 80 morceaux, 25,8 s, hit@1 0,93, hit@3 0,93; 150/30, 34 morceaux, 19,2 s, hit@1 0,93, hit@3 1,00. 60/15 est retenu (ADR 009 accepté). Sur les quatre questions d'évaluation, aucune attaque n'a réussi avec ou sans filtre; le filtre a retiré une phrase, sans différence démontrée sur le résultat des attaques. ADR 010 accepté; cette petite évaluation ne constitue pas une preuve générale de sécurité.

## Versionnement DVC
Le 24/12/2026, le dossier Drive partagé `G:\Mon Drive\turboai-dvc` était visible depuis WSL et le remote `partage` a été configuré dans `.dvc/config.local` (fichier local non commité). `dvc push -r partage` sans cible a indiqué « Everything is up to date », tandis que `dvc status -c -r partage` a répondu qu'aucune donnée ni pipeline n'était suivi. Le push a donc été exécuté explicitement sur `data/flights.parquet.dvc` : un fichier a été envoyé. Sur cette même machine, un clone temporaire configuré sur le même remote a exécuté `dvc pull -r partage data/flights.parquet.dvc` avec succès (un fichier récupéré); l'empreinte MD5 `a6c9567d2cfca11ee2d3fbc8d2ab46b8` et la taille de 1 810 721 octets correspondent. Le clone temporaire a été supprimé. Ce test confirme l'accès au remote depuis cette machine, mais pas depuis une autre machine ni le bon fonctionnement de `dvc status` pour ce fichier `.dvc`.

## Déploiement
Vérification locale : `docker compose up -d --build` a construit `turboai:1.0.0`; API, interface et MLflow étaient sains. `/health` et `/stats` ont répondu 200, `/v1/explain` a répondu 200 avec les modèles chargés, et l'interface Streamlit a servi sa page de connexion. Le wheel `turboai-1.0.0-py3-none-any.whl` a été construit, installé dans un venv neuf et `turboai-requete --help` a réussi.

La publication GHCR de l'ancien tag `v1.0` (commit `c16f25b`) a réussi après relance du job échoué du run `51660316312`. Le tag `v1.0.1`, absent avant l'opération, a été créé sur `578864f`; son run CI `51674258454` a terminé avec succès, publication incluse. Pour le retour arrière, les digests tirés avant le déplacement final étaient distincts : ancien `v1.0` `sha256:e46568632b65ee91813228f4957b926b7c7a946f0c09753d0cf6db20733939cc`; `v1.0.1` `sha256:c7f8aa8b0d18b5437b1143f51f48c6d8c14753bbb6c5d314d13e7e20d2ca9847`.

Avec `deploy/compose.yaml`, les deux images ont répondu 200 sur `/health` (`model_loaded=true`) et `/v1/explain`; l'interface Streamlit a répondu 200 et affiché l'écran de connexion. L'authentification et le tableau de bord après connexion n'ont pas été vérifiés. L'API a annoncé la version applicative `1.0.0` avec les deux images; les digests établissent qu'il s'agissait d'images différentes. Le retour de `v1.0.1` à `v1.0` a pris 5,96 s jusqu'au premier `/health` sain avec modèle chargé.

Pour cet essai, un `.env` temporaire à clés aléatoires et des liens temporaires vers les actifs du dépôt ont été créés localement, puis supprimés après l'arrêt des conteneurs. Rien de cela n'a été commité. Le déploiement depuis un dossier autonome sur une autre machine, avec les actifs copiés, reste à valider; l'ADR 008 demeure proposé.

Le tag final `v1.0` a ensuite été déplacé sur `aa514df`. La CI et la publication ont réussi (run `51677471165`); l'image finale a été tirée au digest `sha256:12c7db1bc6fc2ce5facf952a8bbcc0ec01291f998328d0b4fbdd41fccf47c68c`. Un clone propre de ce tag, avec un venv neuf, a installé les dépendances et exécuté pytest : 207 passés, 2 ignorés (modèle de santé et Parquet absents du clone), un avertissement Starlette/httpx. Le `docker pull` final a réussi. Le worktree et les ressources temporaires ont été nettoyés.
