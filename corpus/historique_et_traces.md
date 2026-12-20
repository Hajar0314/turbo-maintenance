# Historique et traces

L'historique de la page Historique ne garde que les diagnostics enregistrés pendant la session : il disparaît à la fermeture de la page, mais on peut l'exporter en CSV avant. Séparément, chaque prédiction envoyée à l'API est journalisée sur le serveur avec l'heure, le moteur, le vol, le résultat et les mesures, sans la clé d'accès. Les décisions du responsable sont journalisées de la même façon, avec la fonction de son auteur, la décision et le commentaire. Ces journaux sont complétés à chaque appel, jamais réécrits, et alimentent le bilan mensuel.
