# Décisions d'architecture (ADR)

Les ADR consignent les décisions structurantes, leur contexte et leurs compromis. Une décision acceptée reste l'historique du choix, même si ses résultats ou limites évoluent.

| ADR | Statut | Décision |
|---|---|---|
| [001 — Persistance de l'alarme santé et seuil robuste](001-persistance-alarme-sante.md) | Accepté | Seuil réglé sur la validation par moteur et alarme après deux dépassements consécutifs. |
| [002 — Fusion des sous-jeux et isolation du test final](002-fusion-datasets-test-final.md) | Accepté | Fusion DS01/DS02/DS03 avec identifiants uniques et test final limité aux moteurs DS01/DS03 jamais utilisés. |
| [003 — Seuil santé choisi par le coût](003-seuil-par-le-cout.md) | Accepté | Seuil le moins cher sous rappel ≥ 0,85 et spécificité ≥ 0,80. |
| [004 : validation des entrées](004-validation.md) | proposé | voir le document |
| [005 : clés et origines](005-securite.md) | proposé | voir le document |
| [006 : choix des modèles](006-choix-du-modele.md) | proposé | voir le document |
| [007 : contenu de l'image](007-image-docker.md) | Accepté | Image construite localement; vérifications API et services Compose réussies. |
| [008 : déploiement et retour arrière](008-deploiement.md) | proposé | Images GHCR distinctes vérifiées; retour v1.0.1 → v1.0 en 5,96 s. Déploiement autonome sur une autre machine à valider. |
| [009 : taille des morceaux](009-taille-des-morceaux.md) | Accepté | 60/15 retenu; 150/30 atteint hit@3 1,00 contre 0,93. |
| [010 : réponses et citations](010-reponses-et-citations.md) | Accepté | 0 attaque réussie sur 4, avec et sans filtre; 1 phrase retirée. |

[Modèle vierge d'ADR](000-modele.md).
