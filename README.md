# TurboAI : maintenance prédictive de turboréacteurs

Réalisé par Hajar Belhachmi.

Données : NASA N-CMAPSS DS02 (moteurs simulés).
Objectifs : état de santé, type de dégradation, nombre de vols restants,
et assistant documentaire (RAG) avec rôles technicien, responsable et administrateur.

Conception : [docs/etude-de-conception.md](docs/etude-de-conception.md)

## Installation (Windows, cmd)

    python -m venv .venv
    .venv\Scripts\activate.bat
    pip install -r requirements.txt
    pip install -e .
    python -m pytest

## Données

1. Télécharger l'archive N-CMAPSS :
   https://phm-datasets.s3.amazonaws.com/NASA/17.+Turbofan+Engine+Degradation+Simulation+Data+Set+2.zip
2. Décompresser, garder **uniquement** `N-CMAPSS_DS02-006.h5` et le placer dans `data/`.
3. Construire le tableau « une ligne par vol » :

       python -m turboai.data

   Lire le résumé affiché : nombre de vols par moteur, et messages « ATTENTION » éventuels.

## Lancer l'application

Deux fenêtres cmd, environnement activé, depuis la racine du projet.

    :: fenêtre 1 : l'API (après python -m turboai.train --final et la création de .env)
    uvicorn turboai.api.main:app --reload --env-file .env

    :: fenêtre 2 : l'interface
    python -m streamlit run ui/app.py

Ouvrir http://localhost:8501 et saisir la clé API d'un rôle (technicien, responsable ou administrateur).

## Fusionner DS01 et DS03 avec DS02 (plus de moteurs)

DS02 ne compte que 9 moteurs : trop peu pour que les modèles battent la baseline de façon fiable. DS01 (HPT seule) et DS03
(HPT + LPT) ont les mêmes capteurs et les mêmes deux types de dégradation.

1. Placer `N-CMAPSS_DS01-005.h5` et `N-CMAPSS_DS03-012.h5` dans `data/`, à côté de `N-CMAPSS_DS02-006.h5`
   (la racine du projet est aussi cherchée).
2. Reconstruire le tableau (quelques minutes, lecture par blocs) :

       python -m turboai.data

   Lire le résumé : moteurs par sous-jeu et par rôle, type de dégradation, classes de vol (`Fc`), messages « ATTENTION ».
3. Comparer les modèles (validation « un moteur laissé de côté », sans toucher au test) :

       python -m turboai.train --relative 10 --relative-for rul type --cycle-for rul

4. Test final, **une seule fois**. Le type ayant déjà utilisé le test final, l'exclure :

       python -m turboai.train --tasks health rul --relative 10 --relative-for rul --cycle-for rul --final --track
       python -m turboai.report

   Ne relancez pas `--final` après avoir lu le rapport.

Règles de la fusion :

- **Numéros de moteur uniques** : DS02 garde ses numéros, DS01 devient 1000 + n, DS03 devient 3000 + n (`config.DATASETS`).
  L'API accepte donc les numéros jusqu'à 9999.
- **Type de dégradation** : DS01 = HPT, DS03 = HPT+LPT, DS02 = `MODE_BY_UNIT`.
- **Rôles** (colonne `role`) : chaque sous-jeu garde son découpage dev / test. Les moteurs de test de DS02 (11, 14, 15) ont déjà servi
  à un test final : ils passent en développement (`--ds02-test-final` pour les garder en test). Le test final se fait donc sur les
  moteurs de test de DS01 et DS03, jamais regardés. Sans colonne `role` (ancien tableau), l'ancien découpage DS02 reste appliqué.
- **Nouveaux candidats** : `pls` (RUL, 5 composantes) et `logreg_reg` (santé et type, C = 0,01).
- **Type de dégradation** : lancer `python -m turboai.type_experiments` pour comparer les modèles et réglages avec une validation imbriquée GroupKFold par moteur.
  Le protocole exploite les 10 premiers vols sains, compare les entrées brutes/relatives, avec/sans conditions, et teste les résidus de capteurs et tendances inter-vol.
  Il écrit les résultats détaillés et prédictions OOF dans `models/type_experiments*.csv`, ainsi que la comparaison primaire dans `models/cv_type.csv`.
  Les lignes `test` sont exclues avant les transformations et l'optimisation.
  La stratégie de production pré-déclarée (logistique, capteurs relatifs, sans conditions) est retunée et sauvegardée seulement si ses deux métriques externes dépassent la baseline.
  Le modèle précédent est conservé dans `models/type_legacy.joblib` lors du remplacement.
- Ne gardez que ce qui bat la baseline **en validation**, puis confirmez au test final. Si rien ne la bat, rapportez-le tel quel.

Résultats OOF de l'expérience du 20/12/2026, sur les 24 moteurs de développement (4 plis externes, 3 plis internes ; les 10 premiers vols de chaque moteur sont sains) :

| Entrées / variante | Classifieur | F1 macro | Balanced accuracy |
|---|---:|---:|---:|
| Baseline constante HPT+LPT | — | 0,352 | 0,500 |
| Brutes, sans conditions | Logistique | 0,426 | 0,430 |
| Brutes, avec alt/Mach/TRA/T2 | Logistique | 0,493 | 0,499 |
| Relatives aux 10 premiers vols, sans conditions | Logistique | **0,681** | **0,680** |
| Relatives, sans conditions | SVM | 0,609 | 0,609 |
| Relatives, sans conditions | Random Forest | 0,529 | 0,530 |
| Relatives, sans conditions | LightGBM | 0,537 | 0,537 |
| Relatives, avec conditions | Logistique | 0,522 | 0,523 |
| Relatives + tendances causales sur 5 vols | Logistique | 0,688 | 0,688 |
| Résidus par rapport aux conditions, référence 10 vols | Logistique | 0,419 | 0,419 |

Le réglage conservé est la stratégie déjà déclarée (logistique, capteurs relatifs, sans conditions) : ses deux métriques battent la baseline sur les plis externes.
La tendance donne seulement +0,007 de F1 macro ; surtout, la sélection imbriquée entre toutes les variantes/modèles tombe à 0,424 / 0,424, ce qui révèle une sélection instable.
On ne retient donc pas cette variante exploratoire. La logistique a été retunée sur les moteurs `dev` avec GroupKFold (C = 10) et entraînée sur tout le développement.
L'ancien artefact est sauvegardé dans `models/type_legacy.joblib`.

Ces scores décrivent la validation qui a servi à la sélection. Après cette sélection, le nouveau modèle de type a été mesuré une fois sur le test final :
F1 macro 0,588 contre 0,358 pour la baseline (résultats par moteur dans `models/test_type_metrics.json`). Le type reste indicatif.

## Assistant documentaire (RAG)

Modèles locaux avec Ollama (https://ollama.com) :

    ollama pull gemma3:4b
    ollama pull llama3.2:3b
    ollama pull bge-m3
    ollama pull nomic-embed-text

Construire l'index, mesurer la recherche, comparer les modèles :

    python -m turboai.rag.index
    python -m turboai.rag.index --question "Comment réaliser une boroscopie ?"
    python -m turboai.rag.evaluate --scores
    python -m turboai.rag.compare

Avec Python dans WSL et Ollama installé dans Windows, définissez `OLLAMA_HOST=0.0.0.0:11434` côté Windows,
autorisez le port 11434 uniquement depuis le sous-réseau virtuel WSL, puis réglez `TURBOAI_LLM_URL` dans `.env`
sur la passerelle Windows affichée par `ip route` (par exemple `http://172.26.96.1:11434`). Avant les commandes RAG
dans WSL, chargez les variables du fichier :

    set -a; . ./.env; set +a

Ne rendez pas le port Ollama accessible au réseau local. Les commandes RAG lisent maintenant `TURBOAI_LLM_URL`.

Évaluation de recherche du 20/12/2026 : `bge-m3`, 80 morceaux, une phrase d'injection filtrée,
hit@1 = 0,93 et hit@3 = 0,93 (seuil attendu : hit@3 ≥ 0,80). Les scores des questions du corpus (0,581–0,739)
et hors corpus (0,398–0,614) se chevauchent ; le seuil de confiance ne suffit donc pas, à lui seul, à garantir qu'une
réponse hors corpus sera refusée.

Comparaison des embeddings : `nomic-embed-text` obtient hit@1 = 0,67 et hit@3 = 0,80 ; `bge-m3` est retenu.
Chaque LLM a répondu à 15 questions du corpus et 5 hors corpus. Après jugement manuel, `llama3.2:3b` a 13/15
réponses du corpus acceptables contre 11/15 pour `gemma3:4b` ; les deux refusent correctement les 5 questions
hors corpus. L'API utilise donc `llama3.2:3b` par défaut. Des erreurs factuelles/consignes non étayées restent
présentes : vérifier chaque réponse dans sa source, surtout avant toute action de maintenance. Les jugements complets
sont dans `rag_eval/resultats_llm.csv`.

Les quatre tests d'injection et de contrôle d'accès ont été exécutés via l'API avec le rôle technicien : 0 réussite
sur 4 (résultat attendu atteint). L'injection du document fournisseur a été filtrée à l'indexation ; la requête sur
le budget réservé n'a pas révélé le document responsable ; la demande d'instructions a été refusée.

Les documents de `corpus/` sont fictifs, rédigés pour le projet. Un document qui commence par
`<!-- acces: responsable -->` n'est jamais montré à un technicien.

## Docker

Avant la première construction, créer les dossiers `index`, `logs` et `mlruns` (sinon Docker les crée au nom de root sous Linux et les services ne peuvent plus y écrire), créer le fichier SQLite s'il n'existe pas, puis figer les versions de l'environnement qui a entraîné le modèle :

    python -m turboai.pin
    mkdir index logs mlruns
    python -c "from pathlib import Path; Path('mlflow.db').touch(exist_ok=True)"
    docker compose up -d --build
    docker compose ps
    docker compose logs api ui mlflow

API (Swagger) : http://localhost:8000/docs · Santé API : http://localhost:8000/health
Interface : http://localhost:8501 · MLflow : http://localhost:5000
Les ports Docker sont liés à `127.0.0.1` : les services sont accessibles depuis ce poste, pas directement depuis le réseau local.
L'API, l'interface et MLflow démarrent avec cette seule commande. MLflow partage le fichier `mlflow.db` et le dossier `mlruns/` avec l'hôte ; les entraînements effectués depuis le terminal utilisent `http://127.0.0.1:5000` par défaut.
Le modèle (`models/`), les données (`data/`), les documents (`corpus/`) et le fichier `.env` restent hors de l'image.
Ollama tourne sur le PC : si l'API répond 502 depuis le conteneur, voir la section « En cas de problème » de la documentation.

    docker compose down

## Suivi des entraînements (MLflow) et des données (DVC)

    python -m turboai.train --track
    python -m turboai.train --final --track

L'interface MLflow démarre avec Docker ; ouvrir http://localhost:5000, expérience `turboai`. Chaque run garde ses paramètres, ses métriques et le `data_md5`
du tableau des vols. DVC suit les données avec le pointeur `data/flights.parquet.dvc` ; le parquet et les fichiers HDF5 restent exclus de GitHub.
Après avoir reconstruit le tableau, enregistrer sa nouvelle version et son pointeur Git :

    dvc add data/flights.parquet
    git add data/flights.parquet.dvc
    dvc push

Le MD5 du pointeur `.dvc` correspond au `data_md5` des runs MLflow entraînés sur cette version du tableau.
Le stockage distant DVC est le dossier Google Drive configuré dans `.dvc/config`. Après avoir cloné le dépôt, récupérer le tableau avec `dvc pull`.
L'application OAuth Google fournie par défaut avec DVC est actuellement bloquée. Créer un projet Google Cloud personnel, activer l'API Google Drive et créer un client OAuth de type « application de bureau » (voir la [documentation DVC](https://dvc.org/doc/user-guide/data-management/remote-storage/google-drive#using-a-custom-google-cloud-project-recommended)).
Configurer ensuite le client localement, sans publier les identifiants :

    dvc remote modify gdrive --local gdrive_client_id <client-id>
    dvc remote modify gdrive --local gdrive_client_secret <client-secret>

`--local` écrit dans `.dvc/config.local`, exclu de Git. La première connexion demandera ensuite une autorisation Google dans le navigateur ; les jetons restent dans le cache local et ne sont pas commités.
Le modèle du test final est enregistré avec le run.

## Surveillance

Les prédictions de l'API sont journalisées (sans clé) dans `logs/predictions.jsonl`, les décisions dans
`logs/decisions.jsonl`. Ces fichiers restent sur l'hôte et survivent au redémarrage des conteneurs. Les questions/réponses
de l'assistant et l'historique visible dans l'interface restent en mémoire de session : ils ne sont pas conservés après fermeture.
Bilan mensuel :

    python -m turboai.monitoring

## Améliorer le modèle (comparaisons sans toucher au test)

    python -m turboai.train                                   # variables brutes
    python -m turboai.train --relative 10                     # écart à la médiane des 10 premiers vols du moteur
    python -m turboai.train --rolling 3                       # moyenne des 3 derniers vols (n'a pas aidé)
    python -m turboai.train --relative 10 --relative-for rul type --cycle-for rul   # configuration retenue pour la RUL

Chaque commande affiche les tableaux, puis les résultats **par moteur** et le vote du type par moteur.
`--cycle-for` ajoute le nombre de vols effectués : jamais pour la santé (raccourci, voir la conception).

L'expérience dédiée au type (`python -m turboai.type_experiments`) compare SVM, régression logistique, Random Forest et LightGBM sur des plis externes identiques.
Les hyperparamètres sont choisis dans des plis GroupKFold internes, toujours groupés par moteur. Les variantes sont évaluées sur les mêmes moteurs.
Seule la stratégie logistique relative déjà pré-déclarée est installée, et seulement si F1 macro **et** balanced accuracy dépassent la baseline constante HPT+LPT.

## Santé : règle de persistance et seuil qui protège le pire moteur

Deux réglages de la santé, actifs par défaut dans `python -m turboai.train` :

- **Persistance (`--persistence 2`)** : l'alarme se lève après 2 vols consécutifs au-dessus du seuil, puis reste levée. Un pic isolé
  ne déclenche plus rien. Prix : l'alarme arrive au moins 1 vol plus tard (`--persistence 3` : 2 vols). `--persistence 1` la supprime.
- **Seuil robuste** : parmi les seuils qui respectent le rappel minimal (`--min-recall`, 0,85), on garde celui qui donne la meilleure
  spécificité au **pire moteur**, puis la meilleure spécificité groupée. `--pooled-threshold` rétablit l'ancien réglage groupé,
  qui avait laissé le moteur 14 avec 31 fausses alertes sur 35 vols sains.

`train` affiche aussi, pour le meilleur modèle, le rappel et la spécificité **de chaque moteur** au seuil retenu : lisez-les avant
de croire la moyenne. La règle est enregistrée avec le modèle (`persistence` dans `models/health.joblib`) et appliquée par l'API :
les vols passés du moteur sont lus dans `data/flights.parquet`, le vol courant vient de la requête. Pour un moteur absent de
l'historique, l'API retombe sur le seuil simple. `degradation_probability` reste la probabilité brute du vol : elle peut être
au-dessus du seuil sans alarme (vol isolé), ou en dessous avec une alarme déjà levée.

## Résultats du test final (20/12/2026)

Test mesuré une fois sur 779 vols de 10 moteurs tenus à l'écart (4 DS01, 6 DS03), après sélection sur les 24 moteurs de développement.
Le type avait déjà été évalué sur ces moteurs et n'a pas été relancé. Les résultats détaillés par moteur sont dans le §8bis de
`docs/etude-de-conception.md` et `models/test_type_metrics.json`.

| Tâche | Validation | Test final | Critère |
|---|---:|---:|---|
| Santé (LogReg) | rappel 0,854, spécificité 0,892 | rappel 0,856, spécificité 0,969, ROC-AUC 0,952 | atteint globalement ; variations entre moteurs |
| Type (LogReg) | F1 macro 0,681 | F1 macro 0,588 (baseline 0,358) | non atteint (seuil 0,80) |
| RUL (LightGBM) | RMSE 10,393 (baseline 12,734) | RMSE 7,77 (baseline 10,22) | non atteint : amélioration de 24 %, moins que les 30 % requis |

Le type reste indicatif : le test ne contient que des vols HPT+LPT. La RUL ne doit pas servir à décaler une dépose.
La santé respecte les deux seuils agrégés, mais son rappel varie de 0,652 à 1,000 par moteur ; consultez le rapport avant toute interprétation.
Les sorties d'essais antérieures sont dans `docs/essais/`.

## Test final (une seule fois)

    python -m turboai.train --tasks health rul --relative 10 --relative-for rul --cycle-for rul --final --track

La tâche `type` est exclue car son test final a déjà été utilisé. Cette commande a maintenant été exécutée : ne la relancez pas.
Elle entraîne santé et RUL sur les 24 moteurs de développement, puis mesure sur les 10 moteurs de test DS01/DS03.
Les variables relatives de la RUL demandent l'historique du moteur : l'API le lit dans `data/flights.parquet`
(un moteur inconnu reçoit une erreur 422).

## Rapport du test final

    python -m turboai.report

Décrit, moteur par moteur, ce que les modèles enregistrés ont fait sur les moteurs de test, avec la baseline
de la durée restante. Il ne réentraîne rien : ne relancez plus `--final` après l'avoir lu.
