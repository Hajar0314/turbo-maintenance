# ADR 004 : validation des entrées

- **Statut :** proposé
- **Date :** 22/12/2026

## Contexte
Une valeur impossible ne doit pas atteindre le modèle.

## Décision
Champs inconnus ou manquants : 422. Plages physiques larges par capteur (`BORNES` dans schemas.py), écart-type positif. Modèle absent : 503.

## Alternatives écartées
Bornes copiées des données : un moteur un peu différent serait refusé. Refuser de démarrer sans modèle : on perdrait /health et l'assistant.

## Conséquences
Les bornes sont à valider sur les vraies données (tests/test_surveillance.py).
