import sys
import cv2
from warp import warp_board
from slots import load_slots, cars_to_slots
from detect_stub import detect
from plates import crop_plate, read_plate, VARIANTS
from plate_fix import add_read, best_plate

TRUTH = {"S1": "DL3CBA4321", "S2": "MP04EF9012", "S3": "MP07GH3456",
         "S4": "MP07CD5678", "S5": "MP07AB1234", "S6": "HR12EF1010",
         "S7": "KA03CD5678"}

slots = load_slots()
single_ok = single_total = 0
for path in sys.argv[1:]:
    img = cv2.imread(path)
    cars = detect(img)
    flat, M = warp_board(img)
    where = cars_to_slots(cars, M, slots)
    for c in cars:
        slot = where[c["track_id"]][0]
        first = read_plate(crop_plate(img, c["box"]))[0]
        single_total += 1
        single_ok += first == TRUTH.get(slot)
        for m, s, k in VARIANTS:
            plate = read_plate(crop_plate(img, c["box"], m, s, k))[0]
            if plate:
                add_read(slot, plate)
        print(path, slot, "single read:", first)
print("BEFORE (single read):", single_ok, "/", single_total)
after = 0
for slot, true in TRUTH.items():
    got = best_plate(slot)
    after += got == true
    print(slot, "voted:", got, "| truth:", true, "|", "OK" if got == true else "WRONG")
print("AFTER (voting):", after, "/", len(TRUTH))