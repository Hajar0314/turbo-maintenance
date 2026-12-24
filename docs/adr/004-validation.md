# ADR 004 : validation des entrées

- **Statut :** accepté
- **Date :** 24/12/2026

## Contexte
Une valeur impossible ne doit pas atteindre le modèle.

## Décision
Les requêtes refusent les champs manquants, supplémentaires ou inconnus (422). `FlightIn` applique des bornes physiques volontairement larges par capteur dans `turboai/api/schemas.py`; un écart-type doit être positif. Si le modèle nécessaire à la route n'est pas chargé, la route de prédiction ou d'explication répond 503, tandis que `/health` reste disponible.

Vérification : la suite complète compte 209 tests réussis dans l'environnement contenant les artefacts locaux. Les tests couvrent valeurs hors bornes, champ inconnu, absence de modèle et validation des vols disponibles (`tests/test_surveillance.py`, `tests/test_explain_api.py`, `tests/test_api.py`). Les bornes excluent des valeurs physiquement impossibles; elles ne certifient pas les mesures de moteurs réels.

## Alternatives écartées
Bornes copiées des données : un moteur un peu différent serait refusé. Refuser de démarrer sans modèle : on perdrait /health et l'assistant.

## Conséquences
Les bornes sont adaptées aux données simulées NASA N-CMAPSS et sont testées sur les vols disponibles. Elles devront être réévaluées avant toute utilisation avec des moteurs réels ou des capteurs différents.
