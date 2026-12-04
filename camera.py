import json
import subprocess

SEUIL_LUX = 10  # à ajuster après tes essais

subprocess.run(["rpicam-still", "-o", "test.jpg",
                "--metadata", "meta.json",
                "--metadata-format", "json"], check=True)

with open("meta.json") as f:
    lux = json.load(f)["Lux"]

print("Luminosité :", lux)

if lux < SEUIL_LUX:
    subprocess.run(["rpicam-still", "--saturation", "0",
                    "-o", "test.jpg"], check=True)
    print("Mode nuit : noir et blanc")