# Décisions d'architecture (ADR)

Les ADR consignent les décisions structurantes, leur contexte et leurs compromis. Une décision acceptée reste l'historique du choix, même si ses résultats ou limites évoluent.

| ADR | Statut | Décision |
|---|---|---|
| [001 — Persistance de l'alarme santé et seuil robuste](001-persistance-alarme-sante.md) | Accepté | Seuil réglé sur la validation par moteur et alarme après deux dépassements consécutifs. |
| [002 — Fusion des sous-jeux et isolation du test final](002-fusion-datasets-test-final.md) | Accepté | Fusion DS01/DS02/DS03 avec identifiants uniques et test final limité aux moteurs DS01/DS03 jamais utilisés. |

[Modèle vierge d'ADR](000-modele.md).
