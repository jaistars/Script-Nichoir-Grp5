# =====================================================
#  Les réglages de VOTRE nichoir : c'est le seul fichier à modifier
#  Les autres scripts lisent ces valeurs avec : from config import ...
#  Pourquoi un fichier à part ? Pour changer un réglage à UN seul endroit,
#  sans toucher au code des autres scripts.
# =====================================================

# L'adresse de l'API qui reçoit les photos.
#  - API sur le PC du prof, dans la classe : "http://192.168.1.50:8000"  (remplacez par l'IP du PC)
#  - API en ligne sur Render             : "https://nichoir-api.onrender.com"
# Pourquoi entre guillemets ? C'est du texte (une chaîne de caractères), pas un nombre.
# Pourquoi pas de / à la fin ? Les scripts ajoutent eux-mêmes "/photos" ou "/auth/login" derrière.
API_URL = "http://10.10.23.69:8000"

# Le compte du SITE utilisé par le Raspberry pour envoyer les photos.
# Pourquoi ? L'API refuse les photos des visiteurs : il faut être connecté.
# Le mot de passe n'est PAS ici : il est dans le fichier secret raspberry/.env.
# Pourquoi ? Ce fichier-ci est sur GitHub, que tout le monde peut lire ; .env, lui, n'y va jamais.
UTILISATEUR = "eleve"

# Le numéro de VOTRE nichoir (regardez la liste sur le site, ou GET /nichoirs).
# Pourquoi ? L'API doit savoir dans quel carnet ranger chaque photo.
# Pas de guillemets : c'est un nombre entier.
NICHOIR_ID = 5

# La broche GPIO où est branché le fil OUT (jaune) du détecteur de mouvement.
# GPIO 17 = la broche physique n° 11.
# Pourquoi deux numéros ? gpiozero compte en numéros « GPIO » (la puce),
# pas en numéros de position sur le connecteur (1 à 40).
PIR_GPIO = 17

# Combien de secondes attendre après une photo avant d'en reprendre une.
# Pourquoi ? Un oiseau qui bouge déclencherait sinon des dizaines de photos d'affilée.
PAUSE_APRES_PHOTO = 10

# Taille des photos en pixels (largeur, hauteur).
# Pourquoi 1296 x 972 ? Assez net pour reconnaître l'oiseau, assez léger pour l'envoi
# (l'API refuse les photos de plus de 5 Mo).
# Les parenthèses forment un « tuple » : deux valeurs rangées ensemble.
TAILLE_PHOTO = (1296, 972)