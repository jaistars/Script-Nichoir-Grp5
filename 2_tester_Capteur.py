import time

from gpiozero import MotionSensor
from config import PIR_GPIO

detecteur = MotionSensor(PIR_GPIO)
compteur = 0

try:
    while True:
        detecteur.wait_for_motion()
        compteur = compteur + 1
        print(time.strftime("%H:%M:%S"), "Mouvement détecté ! Total :", compteur)
        detecteur.wait_for_no_motion()
except KeyboardInterrupt:
    print("Arrêt demandé.")
finally:
    detecteur.close()