<!-- acces: administrateur -->
# Mettre à jour les modèles (document réservé)

Après la décision de réentraîner, l'administrateur entraîne avec le suivi MLflow activé : chaque exécution garde ses paramètres, ses métriques et l'empreinte md5 du tableau des vols, qui relie le modèle à ses données. Les variantes se comparent sans toucher aux moteurs de test ; le test final n'est lancé qu'une seule fois, puis son rapport se lit sans réentraîner. Après remplacement des fichiers du dossier des modèles, l'administrateur relance l'API, vérifie les versions renvoyées par le point de santé et note la date et le motif de la mise à jour.
