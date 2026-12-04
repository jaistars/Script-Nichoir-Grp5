# =====================================================
#  Le nichoir connecté complet  (script FOURNI : rien à compléter)
#  Le détecteur voit un mouvement → la caméra prend une photo → la photo part à l'API
#  Il réunit vos missions 1 et 2 et le test du détecteur.
#  L'explication par blocs est aussi dans : 4_nichoir.md
#  Lancer : python3 4_nichoir.py   —   Arrêter : Ctrl + C
# =====================================================

# ---------- Les outils (imports) ----------

# time : pour faire des pauses (sleep) et afficher l'heure.
import time

# datetime : la date ET l'heure du moment. Pourquoi ? Pour donner un nom unique à chaque photo.
from datetime import datetime

# Path : pour manipuler les dossiers et les fichiers (créer le dossier photos, construire un chemin…).
from pathlib import Path

# requests : pour envoyer les photos à l'API (une demande POST, comme le formulaire du site).
import requests

# MotionSensor : le détecteur de mouvement, déjà tout prêt dans gpiozero.
from gpiozero import MotionSensor

# Picamera2 : la bibliothèque officielle pour piloter la caméra du Raspberry en Python.
from picamera2 import Picamera2

# Tous nos réglages viennent de config.py.
# Pourquoi ? Pour que chaque groupe change SES réglages sans toucher à ce script.
from config import API_URL, NICHOIR_ID, PAUSE_APRES_PHOTO, PIR_GPIO, TAILLE_PHOTO

# La fonction qui se connecte au site et renvoie la « carte d'accès » (voir connexion.py).
from connexion import se_connecter


# ---------- Le dossier des photos ----------

# Le dossier « photos », à côté du script.
# Pourquoi garder une copie sur le Raspberry ? Si l'API est injoignable, la photo n'est pas perdue.
DOSSIER_PHOTOS = Path("photos")

# On crée le dossier. exist_ok=True : pas d'erreur s'il existe déjà (au 2e lancement, par exemple).
DOSSIER_PHOTOS.mkdir(exist_ok=True)


# ---------- Prendre une photo (votre mission 1) ----------

# La fonction reçoit la caméra déjà allumée.
# Pourquoi ne pas l'allumer ici ? L'allumer prend du temps : on le fait une seule fois, au début.
def prendre_photo(camera):
    """Prend une photo et renvoie le chemin du fichier."""

    # Un nom basé sur l'instant présent, par ex. "2026-12-04_09-15-32.jpg".
    # Pourquoi ? Deux photos n'ont jamais le même nom, donc aucune n'écrase la précédente.
    nom = datetime.now().strftime("%Y-%m-%d_%H-%M-%S") + ".jpg"

    # Le chemin complet : "photos/2026-12-04_09-15-32.jpg". Le / colle le dossier et le nom.
    chemin = DOSSIER_PHOTOS / nom

    # La caméra prend la photo et l'enregistre dans ce fichier.
    # Pourquoi str(...) ? capture_file attend le chemin sous forme de texte.
    camera.capture_file(str(chemin))

    # On renvoie le chemin. Pourquoi ? La fonction d'envoi doit savoir QUEL fichier envoyer.
    return chemin


# ---------- Envoyer la photo (votre mission 2) ----------

def envoyer_photo(chemin):
    """Envoie la photo à l'API (c'est la mission 2). Renvoie True si elle est bien arrivée."""

    # try : on essaie d'envoyer. Si quelque chose casse, on saute dans le bon except.
    # Pourquoi ? Une erreur réseau ne doit PAS arrêter le nichoir : il doit continuer à surveiller.
    try:
        # On se connecte (ou on réutilise la session déjà ouverte) puis on envoie la photo.
        reponse = envoyer(chemin, se_connecter())

        # 401 = « je ne te connais pas » : la session a expiré (au bout de 8 h par défaut).
        if reponse.status_code == 401:
            # On demande une NOUVELLE session, et on renvoie la même photo une seconde fois.
            # Pourquoi une seule fois ? Si ça rate encore, c'est un vrai problème : inutile d'insister.
            reponse = envoyer(chemin, se_connecter(nouvelle=True))

    # RuntimeError : nos propres messages de connexion.py (fichier .env absent, mot de passe refusé…).
    except RuntimeError as erreur:
        # On affiche le message, puis on renvoie False : « la photo n'est pas arrivée ».
        print("   ✗", erreur)
        return False

    # RequestException : tous les soucis réseau (API éteinte, mauvais Wi-Fi, délai dépassé…).
    except requests.RequestException as erreur:
        print("   ✗ API injoignable :", erreur)
        return False

    # 201 = « créé » : l'API a bien enregistré la photo.
    if reponse.status_code == 201:
        # On affiche le numéro que la base de données a donné à la photo.
        print("   ✓ Photo enregistrée, n°", reponse.json()["id"])
        return True

    # Tout autre code (400, 413…) = l'API a reçu la photo mais l'a refusée.
    # Pourquoi afficher reponse.text ? L'API y explique POURQUOI (ex. « Le nichoir n°9 n'existe pas »).
    print("   ✗ L'API a refusé la photo :", reponse.status_code, reponse.text)
    return False


# Le POST lui-même est dans une petite fonction à part.
# Pourquoi ? On l'appelle à deux endroits (premier essai, puis réessai après le 401) : on ne l'écrit qu'une fois.
def envoyer(chemin, entete):
    """Le POST /photos lui-même, avec l'en-tête de connexion."""

    # On ouvre la photo en mode "rb" (lire des octets : une image n'est pas du texte).
    # Pourquoi with ? Le fichier est refermé tout seul à la fin du bloc, même en cas d'erreur.
    with open(chemin, "rb") as fichier:
        # On envoie et on renvoie directement la réponse de l'API.
        return requests.post(
            # L'adresse de la route qui crée une photo.
            f"{API_URL}/photos",
            # Les infos en texte : le numéro du nichoir (le nom "nichoir_id" est celui qu'attend l'API).
            data={"nichoir_id": NICHOIR_ID},
            # Le fichier : (nom du fichier, fichier ouvert, type d'image). "photo" = le nom qu'attend l'API.
            files={"photo": (chemin.name, fichier, "image/jpeg")},
            # La carte d'accès : sans elle, l'API répond 401 (elle refuse les visiteurs).
            headers=entete,
            # 90 secondes maximum. Pourquoi ? Render peut mettre 1 minute à se réveiller.
            timeout=90,
        )


# ---------- Le programme principal ----------

def main():
    # On crée l'objet caméra.
    camera = Picamera2()

    # On la règle pour des PHOTOS (« still ») à la taille choisie dans config.py.
    # Pourquoi « still » ? Ce réglage donne de meilleures photos que le mode vidéo.
    camera.configure(camera.create_still_configuration(main={"size": TAILLE_PHOTO}))

    # On l'allume une seule fois. Pourquoi ? L'allumage prend 1 à 2 secondes : l'oiseau serait parti.
    camera.start()

    # Le détecteur de mouvement, branché sur la broche choisie dans config.py.
    detecteur = MotionSensor(PIR_GPIO)

    # Des messages au démarrage. Pourquoi ? On voit tout de suite si les réglages sont les bons.
    print(f"Nichoir n°{NICHOIR_ID} prêt. Les photos partent vers {API_URL}")
    print("Le détecteur se réveille (1 minute)… puis on attend les oiseaux. Ctrl + C pour arrêter.")

    # Boucle sans fin. Pourquoi ? Un nichoir surveille tout le temps, pas une seule fois.
    while True:
        # Pause ici jusqu'au prochain mouvement (le processeur se repose en attendant).
        detecteur.wait_for_motion()

        # On note l'heure du mouvement dans le terminal (et dans nichoir.log au démarrage automatique).
        print(time.strftime("%H:%M:%S"), "Mouvement ! Photo…")

        # Mission 1 : on prend la photo et on récupère son chemin.
        chemin = prendre_photo(camera)

        # Mission 2 : on l'envoie à l'API.
        envoyer_photo(chemin)

        # On attend quelques secondes avant de surveiller à nouveau.
        # Pourquoi ? Pour ne pas prendre 50 photos du même oiseau.
        time.sleep(PAUSE_APRES_PHOTO)


# Ce bloc ne s'exécute que si on LANCE ce fichier (python3 4_nichoir.py).
# Pourquoi ? Si un autre script fait « import 4_nichoir », le nichoir ne démarre pas tout seul.
if __name__ == "__main__":
    # On lance le programme principal…
    try:
        main()
    # … et Ctrl + C l'arrête proprement, avec un message au lieu d'une erreur rouge.
    except KeyboardInterrupt:
        print("\nNichoir arrêté.")