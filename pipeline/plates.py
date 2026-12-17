import sys
import cv2
import numpy as np
from rapidocr_onnxruntime import RapidOCR
from plate_fix import clean_plate

ENGINE = RapidOCR()
ROTATIONS = [(0, None), (90, cv2.ROTATE_90_CLOCKWISE),
             (180, cv2.ROTATE_180), (270, cv2.ROTATE_90_COUNTERCLOCKWISE)]
VARIANTS = [(m, s, k) for m in (0.15, 0.25) for s in (3, 5) for k in (False, True)]
SHARPEN = np.array([[0, -1, 0], [-1, 5, -1], [0, -1, 0]], np.float32)

def crop_plate(frame, box, margin=0.2, scale=4, sharpen=False):
    x1, y1, x2, y2 = box
    w, h = x2 - x1, y2 - y1
    crop = frame[y1 + int(margin * h):y2 - int(margin * h),
                 x1 + int(margin * w):x2 - int(margin * w)]
    crop = cv2.resize(crop, None, fx=scale, fy=scale,
                      interpolation=cv2.INTER_CUBIC)
    return cv2.filter2D(crop, -1, SHARPEN) if sharpen else crop

def read_once(img):
    result, _ = ENGINE(img)
    if not result:
        return "", 0.0
    result.sort(key=lambda r: r[0][0][0])
    text = "".join(r[1] for r in result)
    conf = sum(float(r[2]) for r in result) / len(result)
    return text, conf

def read_plate(crop):
    best, best_conf = (None, "", 0.0, 0), 0.0
    for angle, code in ROTATIONS:
        img = crop if code is None else cv2.rotate(crop, code)
        raw, conf = read_once(img)
        plate = clean_plate(raw)
        if plate and conf > best_conf:
            best, best_conf = (plate, raw, conf, angle), conf
        if plate and conf > 0.8:
            break
    return best

if __name__ == "__main__":
    print(read_plate(cv2.imread(sys.argv[1])))