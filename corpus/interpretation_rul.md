# Interpréter la durée restante (RUL)

La RUL est le nombre de vols restants avant la fin de vie du moteur, estimé par le modèle. C'est une estimation avec une incertitude, pas une garantie. Une RUL trop optimiste est plus dangereuse qu'une RUL trop prudente, car elle peut conduire à déposer le moteur trop tard. La règle interne fictive impose une marge de sécurité de 10 vols : on ne repousse jamais une dépose au-delà de la RUL estimée moins 10 vols. Un moteur non signalé n'est pas garanti sain, et une RUL élevée ne dispense pas des inspections programmées.
