# TurboAI — maintenance prédictive de turboréacteurs

Projet de maintenance prédictive sur les données NASA N-CMAPSS : détection de dégradation, type de dégradation, estimation de la durée de vie restante (RUL) et assistant documentaire. L'application propose les rôles technicien, responsable et administrateur.

Conception détaillée : [docs/etude-de-conception.md](docs/etude-de-conception.md).

## Démarrage rapide

Le parcours recommandé est :

1. Installer Python et les dépendances.
2. Télécharger les trois fichiers NASA depuis le dossier Drive et construire `data/flights.parquet`.
3. Récupérer les modèles entraînés (ils ne sont pas inclus dans Git).
4. Configurer `.env`, puis lancer l'application avec Docker Compose.

> **À savoir :** les fichiers de données et les modèles sont volontairement exclus de GitHub. Le dépôt seul ne suffit pas à lancer des prédictions.

## 1. Prérequis

- Windows 10/11, Python 3.11 ou plus récent et Docker Desktop en mode conteneurs Linux.
- Ollama installé et démarré sur le PC pour l'assistant documentaire.
- Accès au dossier Drive des données NASA.

Toutes les commandes ci-dessous sont à exécuter depuis la racine du projet, dans `cmd`.

## 2. Installer le projet

```bat
python -m venv .venv
.venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements.txt
pip install -e .
python -m pytest
```

## 3. Télécharger et préparer les données

Télécharger depuis le [dossier Google Drive des données NASA N-CMAPSS](https://drive.google.com/drive/folders/1231PMXaKEVMfwWzwnjujIUzULdjiYC1c) les trois fichiers suivants, puis les placer dans `data/` sans les renommer :

```text
N-CMAPSS_DS01-005.h5
N-CMAPSS_DS02-006.h5
N-CMAPSS_DS03-012.h5
```

Construire le tableau d'apprentissage, une ligne par vol :

```bat
python -m turboai.data
```

Le jeu complet utilisé par le projet contient **34 moteurs** : 24 pour le développement et 10 pour le test final. Vérifier le résumé affiché et l'absence de messages `ATTENTION`. Si un fichier DS01 ou DS03 manque, le programme peut continuer avec un jeu réduit : ne pas comparer alors les résultats avec ceux de ce README.

Les fichiers HDF5 bruts et `data/flights.parquet` ne sont pas stockés dans GitHub.

## 4. Entraînement et test

Pour comparer les modèles sur la validation, sans utiliser le test final :

```bat
python -m turboai.train --relative 10 --relative-for rul type --cycle-for rul
```

Lire les résultats **par moteur**, pas seulement les moyennes, et ne retenir un modèle que s'il bat la baseline en validation.

> **Ne relancez pas `--final`.** Le test final a déjà été utilisé : le modèle de type a été évalué sur ce test, puis les modèles de santé et de RUL. Pour consulter les résultats enregistrés, utilisez `python -m turboai.report` lorsqu'ils sont disponibles.

Les artefacts nécessaires à l'inférence (`models/health.joblib`, `models/type.joblib`, `models/rul.joblib`) ne sont pas versionnés et ne sont pas présents dans un nouveau clone. Les récupérer depuis la machine d'entraînement ou une sauvegarde fiable. Ne relancez pas le test final pour les recréer.

### Résultats mesurés

Le test final porte sur 779 vols de 10 moteurs tenus à l'écart (4 DS01 et 6 DS03).

| Tâche | Résultat test | Baseline / critère | Conclusion |
|---|---:|---:|---|
| Santé | rappel 0,856 ; spécificité 0,969 ; ROC-AUC 0,952 | seuils globaux atteints | Le rappel varie de 0,652 à 1,000 selon le moteur. |
| Type | F1 macro 0,588 | baseline 0,358 ; cible 0,80 | Amélioration, mais résultat indicatif et cible non atteinte. |
| RUL | RMSE 7,77 | baseline 10,22 ; amélioration attendue 30 % | Amélioration d'environ 24 %, critère non atteint. |

La RUL ne doit pas servir seule à décider d'une dépose. Pour le détail par moteur et la méthode, voir [l'étude de conception](docs/etude-de-conception.md).

## 5. Configurer et lancer l'application

Les modèles entraînés et `data/flights.parquet` doivent être présents avant le démarrage.

Créer le fichier de configuration local :

```bat
copy .env.example .env
notepad .env
```

Dans `.env`, remplacer les trois valeurs `changez-moi` par des clés distinctes et privées :

- `TURBOAI_API_KEY_TECHNICIEN`
- `TURBOAI_API_KEY_RESPONSABLE`
- `TURBOAI_API_KEY_ADMIN`

Ne publiez pas `.env` et ne partagez pas ces clés. L'interface demande la clé correspondant au rôle choisi.

Préparer les dossiers locaux et figer les dépendances de l'image :

```bat
python -m turboai.pin
mkdir index
mkdir logs
mkdir mlruns
python -c "from pathlib import Path; Path('mlflow.db').touch(exist_ok=True)"
```

Démarrer l'API, l'interface et MLflow avec une seule commande :

```bat
docker compose up -d --build
docker compose ps
docker compose logs api ui mlflow
```

| Service | Adresse |
|---|---|
| Interface | [http://localhost:8501](http://localhost:8501) |
| API interactive (Swagger) | [http://localhost:8000/docs](http://localhost:8000/docs) |
| Santé de l'API | [http://localhost:8000/health](http://localhost:8000/health) |
| MLflow | [http://localhost:5000](http://localhost:5000) |

Les ports sont liés à `127.0.0.1` : les services sont destinés à être utilisés depuis ce PC. Docker Compose configure l'API pour joindre Ollama via `host.docker.internal:11434`. Si l'assistant ne répond pas, vérifier qu'Ollama est démarré et que le modèle configuré dans `.env` est installé.

Arrêter les services :

```bat
docker compose down
```

Les prédictions et décisions sont journalisées dans `logs/`. Les conversations de l'assistant restent en mémoire de session et ne sont pas conservées après fermeture.

## 6. Assistant documentaire (RAG)

Vérifier les modèles Ollama présents avec `ollama list`. Installer ceux qui manquent :

```bat
ollama pull llama3.2:3b
ollama pull gemma3:4b
ollama pull bge-m3
ollama pull nomic-embed-text
```

Avec Ollama démarré, construire l'index puis évaluer la recherche et comparer les modèles :

```bat
python -m turboai.rag.index
python -m turboai.rag.evaluate --scores
python -m turboai.rag.compare
```

Le critère de recherche est `hit@3 >= 0,80` ; la dernière mesure enregistrée est `0,93` avec `bge-m3`. Les tests d'injection et de contrôle d'accès ont donné 0 réussite sur 4. Ces résultats ne garantissent pas l'absence d'erreurs factuelles : vérifier les réponses dans les documents sources avant toute action de maintenance.

## 7. MLflow et DVC

MLflow démarre avec Docker Compose sur le port 5000. Pour enregistrer un entraînement effectué depuis le terminal, ajouter `--track` à la commande et vérifier l'expérience `turboai`.

Le pointeur DVC `data/flights.parquet.dvc` est suivi par Git ; le fichier Parquet ne l'est pas. Le dossier Drive utilisé comme **source des fichiers HDF5** ci-dessus est distinct du remote DVC configuré dans `.dvc/config`.

Le remote DVC n'a pas encore reçu le Parquet. L'application OAuth DVC par défaut est actuellement bloquée par Google (`disabled_client`). Pour configurer votre propre client OAuth Google Cloud, activer l'API Google Drive et suivre la [documentation DVC](https://dvc.org/doc/user-guide/data-management/remote-storage/google-drive#using-a-custom-google-cloud-project-recommended). Enregistrer les identifiants uniquement dans la configuration locale :

```bat
dvc remote modify gdrive --local gdrive_client_id "VOTRE_CLIENT_ID"
dvc remote modify gdrive --local gdrive_client_secret "VOTRE_CLIENT_SECRET"
dvc push data/flights.parquet.dvc
```

Remplacer les deux valeurs par celles du client OAuth. `--local` écrit dans `.dvc/config.local`, exclu de Git. Ne pas publier les identifiants ni les jetons. Tant que le premier `dvc push` n'a pas réussi, `dvc pull` ne peut pas récupérer le Parquet depuis ce remote.

## 8. Vérifications

```bat
python -m pytest
ruff check .
```

La dernière exécution de tests a réussi (180 tests). `ruff check .` signale actuellement des problèmes de style dans des notebooks et d'autres fichiers non liés au démarrage de l'application.

## Version 1.0

- Fiche du modèle : [docs/model_card.md](docs/model_card.md).
- Explication d'un vol : `POST /v1/explain` (même corps et mêmes clés que `/v1/predict`).
- Importance globale : `python -m turboai.explain`. Seuil par le coût : `python -m turboai.cost`.

### Vérification sur une machine propre

1. Cloner au tag `v1.0.0`, puis suivre les sections 2, 3 et 5.
2. Copier `health.joblib`, `type.joblib` et `rul.joblib` dans `models/` depuis la sauvegarde de l'équipe.
3. Lancer `docker compose up -d --build`, ouvrir http://localhost:8501 et jouer le scénario de démonstration.
4. Noter toute étape manquante et corriger ce README.

## Surveillance, mesures et déploiement

- `GET /stats` : requêtes, codes et durée moyenne. `python -m turboai.monitoring` : dérive.
- `python -m turboai.rag.mesures` : tailles de morceaux et attaques (Ollama requis).
- PC de déploiement : copier `deploy/`, créer `.env` depuis `.env.example`, ajouter `models`, `data`, `corpus`, `index`, `logs`.
- Essai du paquet : `pip install build`, `python -m build`, installer le `.whl` dans un environnement neuf, lancer `turboai-requete --help`.
