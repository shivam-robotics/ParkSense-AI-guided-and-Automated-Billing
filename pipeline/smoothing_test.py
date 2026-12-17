import random
import cv2
from warp import warp_board
from slots import load_slots, cars_to_slots
from smoothing import SlotSmoother, SlotSmootherWindow, SLOT_NAMES
from detect_stub import detect

PHOTOS = ["48006.jpg", "48009.jpg", "48012.jpg", "48015.jpg"]
FRAMES, WARMUP = 600, 40
TRUTH = {s: s != "S8" for s in SLOT_NAMES}
slots = load_slots()
imgs = [cv2.imread(p) for p in PHOTOS]
Ms = [warp_board(im)[1] for im in imgs]
dets = [detect(im) for im in imgs]

def run(miss, fake):
    random.seed(1)
    smoothers = {"strict 15 in a row": SlotSmoother(15),
                 "window 12 of 15": SlotSmootherWindow(15, 12)}
    err = {"raw": 0, **{k: 0 for k in smoothers}}
    ev = {"raw": 0, **{k: 0 for k in smoothers}}
    checks, prev = 0, set()
    for i in range(FRAMES):
        k = random.randrange(len(imgs))
        cars = [c for c in dets[k] if random.random() > miss]
        seen = set(cars_to_slots(cars, Ms[k], slots)[c["track_id"]][0] for c in cars)
        if random.random() < fake:
            seen.add("S8")
        events = {name: sm.update(seen) for name, sm in smoothers.items()}
        if i >= WARMUP:
            for s in SLOT_NAMES:
                checks += 1
                err["raw"] += (s in seen) != TRUTH[s]
                for name, sm in smoothers.items():
                    err[name] += sm.occupied[s] != TRUTH[s]
            ev["raw"] += len(seen ^ prev)
            for name in smoothers:
                ev[name] += len(events[name])
        prev = seen
    print(f"detector misses {int(miss*100)}% / false S8 {int(fake*100)}%")
    for name in err:
        print("  ", name.ljust(20), "accuracy", round(100 * (1 - err[name] / checks), 1), "% | events", ev[name])

run(0.05, 0.03)
run(0.15, 0.08)