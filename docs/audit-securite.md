# Audit de sécurité (jalon M7), 22/12/2026

| Domaine | État | Preuve ou action |
|---|---|---|
| Authentification | OK | `turboai/api/security.py`, `tests/test_api.py` |
| Autorisation | OK | `require_min`, filtre des documents avant la recherche |
| Secrets | À vérifier | `.env` ignoré ; lancer `git log -p \| findstr TURBOAI_API_KEY_` |
| Entrées | OK | Pydantic, texte limité à 500 caractères, plages physiques |
| Données | À surveiller | données simulées ; le commentaire libre d'une décision est journalisé |
| Dépendances | À corriger | l'image est figée (`requirements-docker.txt`), pas `requirements.txt` |
| Modèles | À surveiller | un fichier joblib peut exécuter du code : ne charger que les modèles de l'équipe |
| Débit | À corriger | aucune limite de requêtes ; `/health` et `/stats` sont publics |
| Ollama | À vérifier | le port 11434 ne doit pas être joignable depuis le réseau |
