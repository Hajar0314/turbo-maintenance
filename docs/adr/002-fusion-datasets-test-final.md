# ADR 002 — Fusion des sous-jeux et isolation du test final

- **Statut :** accepté
- **Date :** 20/12/2026

## Contexte

DS02 seul ne contient que neuf moteurs. De plus, ses moteurs 11, 14 et 15 avaient déjà servi à une mesure finale antérieure. Continuer à les utiliser comme test pour les nouveaux modèles ferait perdre l'indépendance du test.

DS01 et DS03 apportent des moteurs supplémentaires et les variables nécessaires à la chaîne de traitement. Les identifiants de moteur se répètent entre sous-jeux ; ils ne peuvent donc pas être fusionnés sans distinguer leur origine.

## Décision

1. Construire le tableau à partir de DS01, DS02 et DS03 lorsque les trois fichiers sont disponibles.
2. Conserver les identifiants DS02, ajouter 1000 aux identifiants DS01 et 3000 aux identifiants DS03.
3. Enregistrer le sous-jeu dans `dataset` et le rôle d'évaluation dans `role`.
4. Conserver les découpages `dev`/`test` d'origine pour DS01 et DS03. Lorsque ces sous-jeux sont présents, affecter tous les moteurs DS02 au développement, y compris 11, 14 et 15.
5. Réserver les 10 moteurs de test DS01/DS03 au test final. La validation et la sélection des modèles se font uniquement sur les moteurs `dev`, groupés par moteur.

Cette règle est implémentée dans `turboai.config.DATASETS`, `turboai.data.assign_roles` et `turboai.config.split_roles`. `--ds02-test-final` existe pour reproduire l'ancien découpage, mais n'est pas le protocole retenu.

## Alternatives écartées

- **DS02 seul :** seulement neuf moteurs, donc une généralisation très incertaine.
- **Garder DS02 11/14/15 comme test :** réutiliserait des moteurs déjà consultés lors d'une évaluation antérieure.
- **Découper aléatoirement les vols :** permettrait à des vols d'un même moteur d'apparaître à la fois en entraînement et en test, ce qui ferait fuiter des caractéristiques propres au moteur.
- **Fusionner les identifiants sans offset :** rendrait les moteurs de sous-jeux différents indiscernables.

## Conséquences

- Le tableau vérifié contient 34 moteurs et 2 643 vols : 24 moteurs (1 864 vols) en développement et 10 moteurs (779 vols) en test final.
- Les fichiers doivent présenter les mêmes colonnes de variables ; le constructeur arrête la fusion si ce n'est pas le cas.
- Le test final ne contient que des vols dégradés HPT+LPT. La performance du type HPT seul est donc évaluée en validation, pas au test final.
- Si DS01 ou DS03 manque, `turboai.data` peut produire un tableau réduit ; ses résultats ne sont pas comparables aux métriques publiées.
- Le test final a été utilisé. Toute nouvelle sélection de modèle exige un nouveau jeu de test indépendant.

Voir [l'étude de conception — données et protocole](../etude-de-conception.md#3-données-et-protocole).
