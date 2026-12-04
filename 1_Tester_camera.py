from pathlib import Path
from time import sleep

from picamera2 import Picamera2

# La photo est enregistrée dans le même dossier que ce script (raspberry)
PHOTO = Path(__file__).resolve().parent / "test.jpg"

camera = Picamera2()

try:
    # 1. Allumer la caméra, réglée pour la photo
    camera.configure(camera.create_still_configuration())
    camera.start()
    sleep(2)  # laisse le temps à la caméra de régler la luminosité et les couleurs

    # 2 et 3. Prendre la photo et l'enregistrer sous le nom test.jpg
    camera.capture_file(str(PHOTO))
finally:
    # 4. Éteindre la caméra, même en cas d'erreur
    camera.stop()
    camera.close()

# 5. Afficher un message (seulement si la photo a réussi)
print(f"Photo prise et enregistrée : {PHOTO}")