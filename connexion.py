# =====================================================
#  Se connecter à l'API avant d'envoyer des photos  (script FOURNI)
#  Utilisé par 3_envoyer_une_photo.py et 4_nichoir.py
#
#  On se connecte UNE fois et on garde le jeton. Quand la session expire,
#  l'API répond 401 : on se reconnecte (se_connecter(nouvelle=True)) et on réessaie.
# =====================================================

# Path sert à manipuler des chemins de fichiers.
# Pourquoi ? Pour trouver le fichier secret .env, où qu'on lance le script.
from pathlib import Path

# requests envoie des demandes HTTP (GET, POST…) à un site web.
# Pourquoi ? Pour parler à l'API, exactement comme le faisait le navigateur jeudi.
import requests

# On lit l'adresse de l'API et le nom du compte dans NOTRE fichier config.py.
# Pourquoi ? Pour ne les écrire qu'à un seul endroit.
from config import API_URL, UTILISATEUR

# Le chemin complet du fichier secret : le dossier de CE script + "/.env".
# __file__ = ce fichier-ci ; .resolve() = son chemin complet ; .parent = son dossier.
# Pourquoi pas juste ".env" ? Ça ne marcherait que si on lance le script depuis le dossier raspberry
# (au démarrage automatique, le dossier courant peut être un autre).
FICHIER_SECRET = Path(__file__).resolve().parent / ".env"

# La « carte d'accès » de la session en cours. None = « pas encore connecté ».
# Pourquoi une variable ici, en dehors des fonctions ? Pour la GARDER entre deux photos
# et ne pas se reconnecter à chaque envoi (le _ devant veut dire : « à usage interne »).
_entete = None


# def = on crée une fonction : un bloc de code avec un nom, qu'on peut appeler plusieurs fois.
def lire_mot_de_passe():
    # Le texte entre triples guillemets décrit la fonction (une « docstring »).
    """Lit MOT_DE_PASSE=… dans raspberry/.env (le fichier secret, jamais sur GitHub)."""

    # Si le fichier .env n'existe pas…
    if not FICHIER_SECRET.exists():
        # … on arrête tout avec un message qui dit QUOI faire.
        # Pourquoi raise ? Sans mot de passe, la connexion échouerait de toute façon.
        raise RuntimeError("Fichier secret absent : faites  cp .env.example .env  puis mettez le mot de passe dedans")

    # On lit tout le fichier, et on le parcourt ligne par ligne.
    # Pourquoi encoding="utf-8" ? Pour lire correctement les accents éventuels.
    for ligne in FICHIER_SECRET.read_text(encoding="utf-8").splitlines():
        # On coupe la ligne au premier "=" : "MOT_DE_PASSE=abc" → ("MOT_DE_PASSE", "=", "abc").
        # Pourquoi partition ? S'il n'y a pas de "=", egal est vide et rien ne plante.
        cle, egal, valeur = ligne.partition("=")

        # Est-ce la bonne ligne ? strip() enlève les espaces autour.
        if cle.strip() == "MOT_DE_PASSE" and egal:
            # On nettoie la valeur : espaces, puis guillemets éventuels autour.
            # Pourquoi ? Certains écrivent MOT_DE_PASSE="abc" : les guillemets ne font pas partie du mot de passe.
            valeur = valeur.strip().strip('"').strip("'")

            # On refuse une valeur vide ou l'exemple « remplacez-moi ».
            if valeur and valeur != "remplacez-moi":
                # return = la fonction s'arrête et renvoie le mot de passe.
                return valeur

    # Si on arrive ici, aucune ligne valable n'a été trouvée : on le dit clairement.
    raise RuntimeError("Mettez le vrai mot de passe dans raspberry/.env (ligne MOT_DE_PASSE=…)")


# nouvelle=False : un paramètre avec une valeur par défaut.
# se_connecter() réutilise la session ; se_connecter(nouvelle=True) en force une nouvelle.
def se_connecter(nouvelle=False):
    """Renvoie l'en-tête de connexion. Demande une nouvelle session si besoin (POST /auth/login)."""

    # global : on va MODIFIER la variable _entete du haut du fichier, pas en créer une nouvelle.
    global _entete

    # Déjà connecté, et on ne demande pas de nouvelle session ?
    if _entete is not None and not nouvelle:
        # Alors on renvoie la carte d'accès qu'on a déjà. Pourquoi ? Pas besoin de se reconnecter à chaque photo.
        return _entete

    # On envoie le nom et le mot de passe à l'API : POST /auth/login.
    reponse = requests.post(
        # L'adresse : par ex. "http://192.168.1.50:8000" + "/auth/login".
        f"{API_URL}/auth/login",
        # json= : on envoie un objet JSON, c'est le format qu'attend cette route de l'API.
        json={"username": UTILISATEUR, "password": lire_mot_de_passe()},
        # On attend au maximum 90 secondes. Pourquoi ? Render peut mettre 1 minute à se réveiller.
        timeout=90,
    )

    # 200 = « OK, connecté ». Tout autre code est un refus (401 mauvais mot de passe, 429 trop d'essais…).
    if reponse.status_code != 200:
        # On arrête avec un message qui dit quoi vérifier.
        raise RuntimeError(
            f"Connexion refusée ({reponse.status_code}) : vérifiez UTILISATEUR dans config.py et MOT_DE_PASSE dans .env"
        )

    # L'API a renvoyé {"token": "…", …}. On fabrique l'en-tête « Authorization: Bearer <jeton> ».
    # Pourquoi « Bearer » ? C'est le mot standard qui veut dire « le porteur de ce jeton ».
    _entete = {"Authorization": f"Bearer {reponse.json()['token']}"}

    # On renvoie la carte d'accès : le script la mettra dans headers= de chaque envoi.
    return _entete