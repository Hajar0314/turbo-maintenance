# Décisions d'architecture (ADR)

Les ADR consignent les décisions structurantes, leur contexte et leurs compromis. Une décision acceptée reste l'historique du choix, même si ses résultats ou limites évoluent.

| ADR | Statut | Décision |
|---|---|---|
| [001 — Persistance de l'alarme santé et seuil robuste](001-persistance-alarme-sante.md) | Accepté | Seuil réglé sur la validation par moteur et alarme après deux dépassements consécutifs. |
| [002 — Fusion des sous-jeux et isolation du test final](002-fusion-datasets-test-final.md) | Accepté | Fusion DS01/DS02/DS03 avec identifiants uniques et test final limité aux moteurs DS01/DS03 jamais utilisés. |
| [003 — Seuil santé choisi par le coût](003-seuil-par-le-cout.md) | Accepté | Seuil le moins cher sous rappel ≥ 0,85 et spécificité ≥ 0,80. |
| [004 : validation des entrées](004-validation.md) | Accepté | Schémas, bornes larges et erreurs 422/503 testés; bornes destinées aux données simulées. |
| [005 : clés et origines](005-securite.md) | Accepté | Clés par rôle, autorisations et CORS par liste d'origines vérifiés; pas d'identité individuelle ni de limitation de débit. |
| [006 : choix des modèles](006-choix-du-modele.md) | proposé | Modèles livrés documentés; Type et RUL n'atteignent pas leurs critères, approbation explicite requise. |
| [007 : contenu de l'image](007-image-docker.md) | Accepté | Image publiée et vérifiée par pull; aucun modèle ni secret dans l'image. |
| [008 : déploiement et retour arrière](008-deploiement.md) | proposé | CI et image finale `v1.0` vérifiées; essai autonome sur une autre machine et connexion UI à valider. |
| [009 : taille des morceaux](009-taille-des-morceaux.md) | Accepté | 60/15 retenu; 150/30 atteint hit@3 1,00 contre 0,93. |
| [010 : réponses et citations](010-reponses-et-citations.md) | Accepté | 0 attaque réussie sur 4, avec et sans filtre; 1 phrase retirée. |

[Modèle vierge d'ADR](000-modele.md).
