# Audit de sécurité (revue statique), 24/12/2026

Périmètre : lecture du code et de la configuration, vérification ciblée de l'historique Git et tests existants. Ce n'est ni un test d'intrusion ni une analyse exhaustive des dépendances.

| Domaine | État | Preuve, résultat ou action restante |
|---|---|---|
| Authentification | Vérifié par tests | Clés par rôle dans `turboai/api/security.py`; tests d'accès dans `tests/test_api.py`. Les clés de démonstration restent à remplacer au déploiement. |
| Autorisation | Vérifié par tests | `require_min` protège les routes de rôle; filtrage des documents avant recherche. |
| Secrets | Vérification ciblée sans secret de production détecté | `.env` et `deploy/.env` ne sont pas dans l'historique parcouru; exemples à valeurs factices. Le workflow contient des clés de test `ci-*`. Ce contrôle des seules références `TURBOAI_API_KEY_*` ne prouve pas l'absence de tout type de secret. |
| Entrées | Vérifié par tests | Pydantic, limite de texte, clés de variables attendues et bornes physiques larges; tests dans `tests/test_surveillance.py`. |
| Journaux et données | Risque résiduel | Les prédictions journalisent les caractéristiques du vol; les décisions peuvent contenir un commentaire libre. Données du projet simulées. Restreindre l'accès et la rétention des journaux avant tout usage réel. |
| Dépendances | Partiellement maîtrisé | `requirements-docker.txt` fixe les versions de l'image; les dépendances de développement de `pyproject.toml` ont des bornes minimales. Aucun audit CVE/SBOM n'a été exécuté. |
| Modèles | Risque résiduel documenté | `joblib` peut exécuter du code à la lecture : ne charger que les modèles de confiance. Volumes de modèles en lecture seule dans Compose. |
| Exposition réseau | À traiter avant déploiement | `/health` et `/stats` sont publics; pas de limitation de débit ni de TLS configurés. Restreindre l'accès aux ports publiés et à Ollama (11434) au réseau de confiance. |
| Publication GHCR | Vérifiée pour les tags livrés | Publication relancée avec succès pour l'ancien `v1.0`, publiée pour `v1.0.1`, puis tag `v1.0` déplacé sur `aa514df`; CI verte. Pull final `v1.0` : `sha256:12c7db1bc6fc2ce5facf952a8bbcc0ec01291f998328d0b4fbdd41fccf47c68c`. Cela ne constitue pas un audit de vulnérabilités des images. |
| Déploiement Compose | Partiellement vérifié | Les deux images ont servi `/health` et `/v1/explain` (200); l'interface a affiché l'écran de connexion (200). Connexion UI non testée; l'essai sur une machine séparée avec actifs copiés reste à faire. |
| Disponibilité Ollama | Partiellement vérifiée | Ollama Windows était joignable depuis WSL à `172.26.96.1:11434` lors des mesures RAG. La connectivité du conteneur vers `host.docker.internal:11434` et l'isolation réseau d'Ollama n'ont pas été testées dans le déploiement. |

Les conclusions restantes empêchent de considérer l'audit comme une approbation de mise en production.
