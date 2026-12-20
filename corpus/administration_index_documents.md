<!-- acces: administrateur -->
# Administrer l'index des documents (document réservé)

Pour ajouter un document, l'administrateur dépose un fichier .md dans le dossier du corpus. Sa première ligne peut porter le niveau d'accès, responsable ou administrateur, dans un commentaire « acces » ; sans cette ligne, le document est lisible par tous. Un niveau inconnu fait échouer la reconstruction. Il lance ensuite « Reconstruire l'index » dans la page Administration : le résultat donne le nombre de morceaux et le nombre de phrases retirées par le filtre anti-injection. Toute phrase retirée se relit, car elle peut révéler un document piégé. Aucune clé d'accès ni aucun secret ne se place dans le corpus.
