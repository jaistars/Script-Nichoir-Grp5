
# =====================================================
#  BONUS : le direct vidéo  (script FOURNI : rien à compléter)
#  Le Raspberry devient un petit serveur web qui envoie la vidéo de la caméra.
#  L'explication de A à Z est aussi dans : 5_flux_video.md
#
#  Lancer : python3 5_flux_video.py   —   Arrêter : Ctrl + C
#  Puis, depuis un PC du même Wi-Fi : http://IP-DU-RASPBERRY:8080
#
#  ⚠️ La caméra ne sert qu'à un script à la fois :
#     arrêtez 4_nichoir.py avant (Ctrl + C, ou : pkill -f 4_nichoir.py).
# =====================================================

# ---------- Les outils (imports) ----------

# io : les « flux » d'octets. Pourquoi ? La caméra a besoin d'un endroit où ÉCRIRE ses images.
import io

# socket : la connexion réseau de bas niveau. Pourquoi ? Pour trouver l'adresse IP du Raspberry.
import socket

# server : un petit serveur web déjà prêt dans Python (pas besoin de Flask ici).
from http import server

# ThreadingMixIn : permet de servir plusieurs navigateurs EN MÊME TEMPS (un « fil » chacun).
from socketserver import ThreadingMixIn

# Condition : un « signal » partagé. Pourquoi ? Pour prévenir les navigateurs qu'une nouvelle image est prête.
from threading import Condition

# La caméra, l'encodeur MJPEG (il transforme chaque image vidéo en JPEG) et la sortie vers un fichier/objet.
from picamera2 import Picamera2
from picamera2.encoders import MJPEGEncoder
from picamera2.outputs import FileOutput


# ---------- Les réglages ----------

# Le « numéro de porte » du direct. Pourquoi 8080 ? L'API utilise déjà 8000 : chacun sa porte.
PORT = 8080

# Petite taille d'image. Pourquoi ? Un Raspberry Pi 3 reste fluide en 640 x 480, pas en Full HD.
TAILLE_VIDEO = (640, 480)

# La page web d'accueil du Raspberry : http://IP-DU-RASPBERRY:8080
# Elle contient juste un titre et une image <img> dont la source est le flux vidéo.
# Pourquoi .encode("utf-8") ? On envoie des octets sur le réseau, pas du texte Python.
PAGE = """<!DOCTYPE html>
<html lang="fr"><head><meta charset="UTF-8"><title>Nichoir en direct</title></head>
<body style="background:#F4EEDF;font-family:sans-serif;text-align:center">
<h1>Nichoir en direct</h1>
<img src="/stream.mjpg" width="640" height="480" alt="Le direct du nichoir">
</body></html>
""".encode("utf-8")


# ---------- La « boîte » qui garde la dernière image ----------

# class = un modèle d'objet. Celle-ci « est » un flux d'octets (io.BufferedIOBase) :
# la caméra peut donc écrire dedans comme dans un fichier.
class DerniereImage(io.BufferedIOBase):
    """Garde la dernière image JPEG donnée par la caméra, et prévient quand une nouvelle arrive."""

    # __init__ s'exécute à la création de l'objet : on prépare ses variables.
    def __init__(self):
        # Pas encore d'image au démarrage.
        self.image = None
        # Le signal « nouvelle image ! » que les navigateurs vont attendre.
        self.nouvelle = Condition()

    # La caméra appelle write(...) à chaque nouvelle image (environ 30 fois par seconde).
    def write(self, image):
        # with self.nouvelle : on prend le « verrou ». Pourquoi ? Personne ne lit l'image pendant qu'on la remplace.
        with self.nouvelle:
            # On garde UNIQUEMENT la dernière image. Pourquoi ? Un direct n'a pas besoin des anciennes.
            self.image = image
            # On réveille tous les navigateurs qui attendent une image.
            self.nouvelle.notify_all()


# ---------- Le « guichet » qui répond aux navigateurs ----------

# BaseHTTPRequestHandler : le modèle de Python pour répondre aux demandes HTTP.
class Guichet(server.BaseHTTPRequestHandler):
    """Répond aux navigateurs : la page d'accueil, ou le flux vidéo."""

    # do_GET est appelée à chaque demande GET (quand un navigateur ouvre une adresse).
    def do_GET(self):
        # self.path = la partie de l'adresse après le port. "/" = la page d'accueil.
        if self.path == "/":
            # 200 = « OK, voici la page ».
            self.send_response(200)
            # On dit au navigateur que c'est du HTML, avec les accents en UTF-8.
            self.send_header("Content-Type", "text/html; charset=utf-8")
            # La taille de la page en octets. Pourquoi ? Le navigateur sait quand la page est complète.
            self.send_header("Content-Length", str(len(PAGE)))
            # Fin des en-têtes : la suite, c'est le contenu.
            self.end_headers()
            # On envoie la page.
            self.wfile.write(PAGE)

        # "/stream.mjpg" = le flux vidéo lui-même (c'est la source de l'image <img> de la page).
        elif self.path == "/stream.mjpg":
            # MJPEG = une suite d'images JPEG envoyées les unes après les autres, sans fin.
            self.send_response(200)
            # Pas de cache. Pourquoi ? Le navigateur doit toujours afficher l'image du moment, jamais une vieille.
            self.send_header("Cache-Control", "no-cache, private")
            # « multipart/x-mixed-replace » : chaque nouvelle partie REMPLACE la précédente à l'écran.
            # boundary=IMAGE : le mot qui sépare deux images dans le flux.
            self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=IMAGE")
            self.end_headers()

            # try : si le navigateur ferme la page, l'envoi échoue → on saute dans le except.
            try:
                # On envoie des images tant que le navigateur regarde.
                while True:
                    # On prend le verrou du signal…
                    with sortie.nouvelle:
                        # … et on attend la prochaine image (le script dort jusqu'au notify_all).
                        sortie.nouvelle.wait()
                        # On copie l'image reçue. Pourquoi dans le with ? Elle ne peut pas changer pendant la copie.
                        image = sortie.image
                    # Le séparateur entre deux images.
                    self.wfile.write(b"--IMAGE\r\n")
                    # Cette partie est une image JPEG…
                    self.send_header("Content-Type", "image/jpeg")
                    # … de cette taille.
                    self.send_header("Content-Length", str(len(image)))
                    self.end_headers()
                    # L'image elle-même.
                    self.wfile.write(image)
                    # Un retour à la ligne de fin, exigé par le format multipart.
                    self.wfile.write(b"\r\n")

            # Le navigateur a fermé la page ou l'onglet : c'est normal, on s'arrête sans erreur.
            except (BrokenPipeError, ConnectionResetError):
                pass

        # Toute autre adresse n'existe pas.
        else:
            # 404 = « page introuvable », comme sur n'importe quel site.
            self.send_error(404)

    # On remplace la fonction qui écrit une ligne dans le terminal à chaque demande.
    def log_message(self, *args):
        # pass = « ne rien faire ». Pourquoi ? Sinon 30 lignes par seconde inonderaient le terminal.
        pass


# ---------- Le serveur web ----------

# Un serveur HTTP (server.HTTPServer) capable de servir plusieurs navigateurs à la fois (ThreadingMixIn).
class Serveur(ThreadingMixIn, server.HTTPServer):
    # On peut relancer le script tout de suite après Ctrl + C.
    # Pourquoi ? Sans ça, le port 8080 reste « occupé » une minute après l'arrêt.
    allow_reuse_address = True
    # Chaque navigateur a son « fil ». daemon = ces fils s'arrêtent avec le script.
    # Pourquoi ? Sinon Ctrl + C attendrait que tous les navigateurs ferment leur page.
    daemon_threads = True


# ---------- Trouver l'adresse IP du Raspberry ----------

def mon_adresse_ip():
    """L'adresse du Raspberry sur le Wi-Fi (la même que « hostname -I »)."""
    # Une « prise » réseau (socket) en mode UDP (SOCK_DGRAM).
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        # On fait semblant de viser 8.8.8.8 (un serveur de Google). En UDP, rien n'est réellement envoyé.
        # Pourquoi ? Le système choisit alors la carte réseau qui mène à Internet : celle du Wi-Fi.
        s.connect(("8.8.8.8", 80))
        # On lit l'adresse de CETTE carte réseau : c'est l'IP du Raspberry.
        return s.getsockname()[0]
    except OSError:
        # Pas de réseau du tout : on affiche un texte à remplacer, plutôt que de planter.
        return "IP-DU-RASPBERRY"
    finally:
        # finally s'exécute dans tous les cas : on referme la prise.
        s.close()


# ---------- Le démarrage ----------

# On crée l'objet caméra.
camera = Picamera2()

# On la règle en mode VIDÉO, en petite taille. Pourquoi « video » ? Il est fait pour des images en continu.
camera.configure(camera.create_video_configuration(main={"size": TAILLE_VIDEO}))

# La boîte qui gardera la dernière image (les navigateurs viendront la lire).
sortie = DerniereImage()

# La caméra filme, l'encodeur transforme chaque image en JPEG, et le résultat est écrit dans « sortie ».
camera.start_recording(MJPEGEncoder(), FileOutput(sortie))

# On cherche l'IP du Raspberry pour afficher les bonnes adresses.
ip = mon_adresse_ip()

# Les adresses à ouvrir. Pourquoi les afficher ? Pas besoin de taper hostname -I ni de deviner.
print("Direct lancé !")
print(f"  Page de test     : http://{ip}:{PORT}")
print(f"  Adresse du flux  : http://{ip}:{PORT}/stream.mjpg   <- à mettre dans front/commun.js")
print("Ctrl + C pour arrêter.")

try:
    # On ouvre la porte 8080 sur toutes les cartes réseau ("") et on sert les navigateurs… pour toujours.
    Serveur(("", PORT), Guichet).serve_forever()
except KeyboardInterrupt:
    # Ctrl + C : on arrête proprement.
    print("\nDirect arrêté.")
finally:
    # Dans tous les cas, on arrête la caméra. Pourquoi ? Sinon elle resterait « occupée » pour le prochain script.
    camera.stop_recording()