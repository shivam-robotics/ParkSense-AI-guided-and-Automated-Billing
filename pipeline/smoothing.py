SLOT_NAMES = [f"S{i}" for i in range(1, 9)]

class SlotSmoother:
    def __init__(self, n=15):
        self.n = n
        self.occupied = {s: False for s in SLOT_NAMES}
        self.count = {s: 0 for s in SLOT_NAMES}

    def update(self, seen):
        events = []
        for s in SLOT_NAMES:
            now = s in seen
            if now == self.occupied[s]:
                self.count[s] = 0
                continue
            self.count[s] += 1
            if self.count[s] >= self.n:
                self.occupied[s] = now
                self.count[s] = 0
                events.append(("parked" if now else "left", s))
        return events

class SlotSmootherWindow:
    def __init__(self, n=15, need=12):
        self.n, self.need = n, need
        self.occupied = {s: False for s in SLOT_NAMES}
        self.history = {s: [] for s in SLOT_NAMES}

    def update(self, seen):
        events = []
        for s in SLOT_NAMES:
            h = self.history[s]
            h.append(s in seen)
            if len(h) > self.n:
                h.pop(0)
            opposite = sum(1 for x in h if x != self.occupied[s])
            if opposite >= self.need:
                self.occupied[s] = not self.occupied[s]
                self.history[s] = []
                events.append(("parked" if self.occupied[s] else "left", s))
        return events