from pathlib import Path

import requests

from config import API_URL, NICHOIR_ID
from connexion import se_connecter

PHOTO = Path("test.jpg")

if not PHOTO.exists():
    print("Pas de photo test.jpg : lancez d'abord la mission 1.")
    raise SystemExit(1)

adresse = f"{API_URL}/photos"
print(f"Envoi de test.jpg vers {adresse} …")

entete = se_connecter()
print("Connecté au site !")

with open(PHOTO, "rb") as fichier:
    donnees = {"nichoir_id": NICHOIR_ID}
    fichiers = {"photo": ("test.jpg", fichier, "image/jpeg")}
    reponse = requests.post(adresse, data=donnees, files=fichiers, headers=entete, timeout=90)

print("Code reçu :", reponse.status_code)