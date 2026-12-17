
import cv2
from pathlib import Path
from plates import read_plate

for path in sorted(Path(".").glob("*plate*.png")):
    image = cv2.imread(str(path))

    if image is None:
        print(path.name, "IMAGE ERROR")
        continue

    result = read_plate(image)
    print(path.name, "=>", result)
