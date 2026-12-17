import requests
from smoothing import SlotSmoother
from api import post_entry, post_event

sm = SlotSmoother(n=15)
print("assigned:", post_entry("MP07AB1234", 3))
frames = [set()] * 5 + [{"S3"}] * 3 + [set()] * 2 + [{"S3"}] * 25 + [set()] * 20
for i, seen in enumerate(frames):
    for status, slot in sm.update(seen):
        print("frame", i, "->", status, slot)
        post_event("MP07AB1234", slot, status)
print(requests.get("http://127.0.0.1:8000/slots").json()[2])