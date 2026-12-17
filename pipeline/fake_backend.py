import json
from http.server import BaseHTTPRequestHandler, HTTPServer

SLOTS = {f"S{i}": {"slot_id": f"S{i}", "status": "free", "plate": None,
                   "parked_since": None} for i in range(1, 9)}
RESERVED = {}

class Handler(BaseHTTPRequestHandler):
    def reply(self, data):
        body = json.dumps(data).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        self.reply(list(SLOTS.values()))

    def do_POST(self):
        size = int(self.headers.get("Content-Length", 0))
        data = json.loads(self.rfile.read(size))
        if self.path == "/entry":
            taken = set(RESERVED.values())
            free = [s for s, v in SLOTS.items()
                    if v["status"] == "free" and s not in taken]
            slot = free[0] if free else None
            RESERVED[data["plate"]] = slot
            print("ENTRY", data, "->", slot)
            self.reply({"assigned_slot": slot})
        elif self.path == "/event":
            s = SLOTS[data["slot_id"]]
            if data["status"] == "parked":
                s.update(status="occupied", plate=data["plate"], parked_since="now")
            else:
                s.update(status="free", plate=None, parked_since=None)
            print("EVENT", data)
            self.reply({"ok": True})

    def log_message(self, *args):
        pass

HTTPServer(("0.0.0.0", 8000), Handler).serve_forever()