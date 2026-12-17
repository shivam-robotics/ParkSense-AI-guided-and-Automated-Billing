import cv2
import numpy as np

def split_page(path, prefix):
    page = cv2.imread(path)
    gray = cv2.cvtColor(page, cv2.COLOR_BGR2GRAY)
    mask = (gray < 245).astype(np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((15, 15), np.uint8))
    n, _, stats, _ = cv2.connectedComponentsWithStats(mask)
    boxes = [s[:4] for s in stats[1:] if s[4] > 100000]
    boxes.sort(key=lambda b: (b[1] > 1000, b[0]))
    for i, (x, y, w, h) in enumerate(boxes, 1):
        car = page[y:y + h, x:x + w]
        cv2.imwrite(f"{prefix}_car{i}.png", car)
        cv2.imwrite(f"{prefix}_plate{i}.png",
                    car[int(0.29 * 1660):int(0.76 * 1660),
                        int(0.35 * w):int(0.65 * w)])

split_page("print_cars_page_1.png", "p1")
split_page("print_cars_page_2.png", "p2")