#!/usr/bin/env python3
"""Two-week replay test for Kingdom Day's recommender, with Lightning Lane Multi Pass and shows.

Vibe-coded by ALR.

Dataset: a synthetic but realistic 14-day wait-time table (5-minute steps, 9:00 to 22:00)
calibrated on each ride's typical midday wait, with a daily curve, weekend lift, the 3 pm
parade dip in the west of the park, random breakdowns and Disney-style rounding to 5 minutes.
No public source offers two weeks of real history. waits.json is reused when present.

Replay: a family's list of 12 rides plus the 3 pm parade and the 9 pm fireworks, through
  app     the recommender's scoring (same formula as index.html), live waits, deadline-aware
  route   a sensible pre-planned clockwise route that ignores waits
  random  a random order
each with and without Lightning Lane Multi Pass, from 140 random start spots and times.

Multi Pass model (off-site guests): book three selections at 7:00 for staggered windows after
arrival, one per attraction per day, rebook one right after using one. The earliest return
window offered when booking at time t drifts later with the ride's popularity:
  earliest = park open + (t - 7:00) x g(ride),  g from 0.4 (quiet) to about 2.6 (Peter Pan)
and a ride is sold out once that passes an hour before close. Lightning Lane queue: 8 minutes.

Every strategy may read the posted wait at the entrance, so none of them joins a queue that
would make them miss a show or a booked window: the app's edge is only in choosing the order.

Run: python3 simulate.py   -> waits.json, results.json
"""
import json, math, random, os, re, statistics
HERE = os.path.dirname(os.path.abspath(__file__))
random.seed(2026)

# ---- attractions: coordinates from the API dump, knowledge copied from index.html ----
html = open(os.path.join(HERE, "..", "index.html")).read()
known_src = html.split("const KNOWN={")[1].split("\n};")[0]
KNOWN = {}
for m in re.finditer(r'"([0-9a-f-]{36})":\{land:"(\w+)",kind:"(\w+)",minIn:(\d+),typ:(\d+),dur:(\d+)', known_src):
    KNOWN[m.group(1)] = dict(land=m.group(2), kind=m.group(3), minIn=int(m.group(4)), typ=int(m.group(5)), dur=int(m.group(6)))
raw = json.load(open(os.path.join(HERE, "attractions_raw.json")))["children"]
ATT = {}
for e in raw:
    if e["id"] in KNOWN and e.get("location"):
        ATT[e["id"]] = dict(id=e["id"], name=e["name"], lat=e["location"]["latitude"], lon=e["location"]["longitude"], **KNOWN[e["id"]])
LANDS = {"main": (28.4172, -81.5813), "adv": (28.4183, -81.5836), "front": (28.4195, -81.5845), "lib": (28.4199, -81.5826),
         "fant": (28.4204, -81.5808), "circus": (28.4209, -81.5786), "tomo": (28.4186, -81.5790)}
PACE = 78            # m/min, the app's "Normal"
WALK_WEIGHT = 8      # minutes of queue one minute of walking is worth at a 50/50 blend
LL_WAIT = 8          # minutes in the Lightning Lane queue
BOOK_OPEN = 7 * 60   # off-site guests book from 7:00 on the day
# rides that sell Multi Pass at Magic Kingdom (RETURN_TIME in the live feed); Seven Dwarfs and TRON are paid singles
LL_RIDES = {"f5aad2d4-a419-4384-bd9a-42f86385c750", "de3309ca-97d5-4211-bffe-739fed47e92f", "72c7343a-f7fb-4f66-95df-c91016de7338",
            "890fa430-89c0-4a3f-96c9-11597888005e", "2551a77d-023f-4ab1-9a19-8afec0190f39", "796b0a25-c51e-456e-9bb8-50a324e301b3",
            "0aae716c-af13-4439-b638-d75fb1649df3", "7c5e1e02-3a44-4151-9005-44066d5ba1da", "e8f0b426-7645-4ea3-8b41-b94ae7091a41",
            "86a41273-5f15-4b54-93b6-829f140e5161", "352feb94-e52e-45eb-9c92-e4b44c6b1a9d", "b2260923-9315-40fd-9c6b-44dd811dbe64",
            "924a3b2c-6b4b-49e5-99d3-e9dc3f2e8a48", "96455de6-f4f1-403c-9391-bf8396979149", "0d94ad60-72f0-4551-83a6-ebaecdd89737",
            "f163ddcd-43e1-488d-8276-2381c1db0a39", "3cba0cb4-e2a6-402c-93ee-c11ffcb127ef"}
SHOWS = [dict(id="parade", name="Festival of Fantasy Parade", lat=28.4189, lon=-81.5838, start=15 * 60, dur=20, early=10),
         dict(id="fireworks", name="Happily Ever After", lat=28.4186, lon=-81.5812, start=21 * 60, dur=18, early=20)]

def dist(a, b):
    R = 6371000; toR = math.radians
    dLat = toR(b[0] - a[0]); dLon = toR(b[1] - a[1])
    x = math.sin(dLat / 2) ** 2 + math.cos(toR(a[0])) * math.cos(toR(b[0])) * math.sin(dLon / 2) ** 2
    return 2 * R * math.asin(math.sqrt(x))
# walking follows the park's hub-and-spoke paths: lands that do not touch are joined through the castle hub
HUB = (28.4186, -81.5812)
ADJ = {"main": ["hub"], "hub": ["main", "adv", "lib", "fant", "tomo"], "adv": ["hub", "front"], "front": ["adv", "lib"],
       "lib": ["hub", "front", "fant"], "fant": ["hub", "lib", "circus", "tomo"], "circus": ["fant", "tomo"], "tomo": ["hub", "fant", "circus"]}
PATH = 1.2           # paths still wind within a land
LOC_LAND = {(a["lat"], a["lon"]): a["land"] for a in ATT.values()}
_land_cache = {}
def land_of(p):
    l = LOC_LAND.get(p)
    if l: return l
    if p not in _land_cache: _land_cache[p] = min(LANDS, key=lambda k: dist(p, LANDS[k]))
    return _land_cache[p]
def _bfs(la, lb):
    prev = {la: None}; q = [la]
    while q:
        u = q.pop(0)
        if u == lb: break
        for v in ADJ[u]:
            if v not in prev: prev[v] = u; q.append(v)
    path = []; u = lb
    while u is not None: path.insert(0, u); u = prev[u]
    return [HUB if x == "hub" else LANDS[x] for x in path[1:-1]]
ROUTE = {(a, b): _bfs(a, b) for a in LANDS for b in LANDS if a != b}
def walk_m(a, b):
    la, lb = land_of(a), land_of(b)
    pts = [a] + (ROUTE[(la, lb)] if la != lb else []) + [b]
    return sum(dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)) * PATH
def walk_min(a, b): return max(1, round(walk_m(a, b) / PACE))
def loc(rid): a = ATT[rid]; return (a["lat"], a["lon"])

# ---- 1. dataset ----
DAYS = ["2026-11-%02d" % d for d in range(24, 31)] + ["2026-12-%02d" % d for d in range(1, 8)]
OPEN, CLOSE, STEP = 9 * 60, 22 * 60, 5
SLOTS = list(range(OPEN, CLOSE + 1, STEP))
WEST = {"adv", "front", "lib"}
def profile(t, land):
    h = t / 60
    pts = [(9, .3), (10, .65), (11.5, 1.0), (13, 1.1), (14.5, 1.05), (15, .7 if land in WEST else 1.05), (16, 1.05), (17.5, 1.0), (19, .85), (20.5, .6), (22, .3)]
    for (h0, v0), (h1, v1) in zip(pts, pts[1:]):
        if h0 <= h <= h1: return v0 + (v1 - v0) * (h - h0) / (h1 - h0)
    return .3
def is_weekend(day_i): return day_i % 7 in (4, 5)   # 2026-11-24 is a Tuesday
def build_dataset():
    data, dayfs = {}, {}
    for day_i, day in enumerate(DAYS):
        dayf = random.uniform(1.15, 1.4) if is_weekend(day_i) else random.uniform(.8, 1.05)
        dayfs[day] = dayf; data[day] = {}
        for a in ATT.values():
            ridef = random.uniform(.85, 1.15)
            waits, status = [], []
            noise, down_from, down_until = 0.0, None, -1
            if random.random() < .12 and a["kind"] in ("thrill", "dark"):
                down_from = random.choice(SLOTS[12:-30]); down_until = down_from + random.choice([30, 45, 60])
            for t in SLOTS:
                noise = .75 * noise + random.gauss(0, .08)
                base = a["typ"] * profile(t, a["land"]) * dayf * ridef * (1 + noise)
                w = max(5, int(round(base / 5.0)) * 5) if a["kind"] not in ("play", "transit") else 5
                if a["kind"] in ("show", "meet"): w = min(w, 30)
                if down_from is not None and down_from <= t < down_until: status.append("DOWN"); waits.append(None)
                else: status.append("OPERATING"); waits.append(w)
            data[day][a["id"]] = {"w": waits, "s": status}
    return data, dayfs

def wait_at(data, day, rid, t):
    i = min(len(SLOTS) - 1, max(0, (t - OPEN) // STEP))
    rec = data[day][rid]; return rec["s"][i], rec["w"][i]
def expected_wait(rid, t, dayf):   # what a guest would guess from the typical curve (no live data)
    a = ATT[rid]; return a["typ"] * profile(min(max(t, OPEN), CLOSE), a["land"]) * dayf

# ---- Lightning Lane ----
def popularity(rid, dayf): return (0.4 + 2.3 * (ATT[rid]["typ"] / 70.0) ** 1.5) * (1.1 if dayf > 1.1 else 1.0)
def ll_earliest(rid, t, dayf):
    s = max(t + 10, OPEN + (t - BOOK_OPEN) * popularity(rid, dayf))
    return None if s > CLOSE - 60 else s

STAGGER = 30   # minutes between the three morning windows booked at 7:00 (sweep below)
class Party:
    def __init__(self, wants, start, t0, use_ll, heuristic, dayf, rng):
        self.todo = set(wants); self.wants = wants; self.pos = start; self.t = t0; self.t0 = t0
        self.use_ll = use_ll; self.heur = heuristic; self.dayf = dayf; self.rng = rng
        self.bookings = {}; self.booked_ever = set(); self.ll_used = 0; self.ll_lost = 0
        self.walk = self.wait = self.ride = 0.0; self.done = []; self.shows_seen = []; self.shows_missed = []
        self.shows_todo = [dict(s) for s in SHOWS]; self.rides_finish = None; self.log = []
        if use_ll: self.book(BOOK_OPEN, initial=True)
    # --- booking ---
    def candidates_to_book(self):
        return [r for r in self.todo if r in LL_RIDES and r not in self.booked_ever and r not in self.bookings]
    def book(self, t, initial=False):
        k = 0
        while len(self.bookings) < 3:
            pool = self.candidates_to_book()
            offers = {r: ll_earliest(r, t, self.dayf) for r in pool}
            pool = [r for r in pool if offers[r] is not None]
            if not pool: return
            if initial:  # at 7:00 everyone can pick the window they like: stagger after arrival
                want = self.t0 + 40 + STAGGER * len(self.bookings)
                offers = {r: max(offers[r], want) for r in pool}
            if self.heur == "typ": best = max(pool, key=lambda r: ATT[r]["typ"])
            elif self.heur == "soonest": best = min(pool, key=lambda r: offers[r])
            else:  # "saving": largest expected standby wait at the window, minus the LL queue
                best = max(pool, key=lambda r: expected_wait(r, offers[r] + 20, self.dayf) - LL_WAIT)
            s = offers[best]
            if s > CLOSE - 30: return
            self.bookings[best] = (s, s + 60); self.booked_ever.add(best); k += 1
    def expire(self):
        for r, (s, e) in list(self.bookings.items()):
            if e < self.t: del self.bookings[r]; self.ll_lost += 1
        if self.use_ll and len(self.bookings) < 3: self.book(self.t)
    # --- obligations ---
    def next_show(self):
        due = [s for s in self.shows_todo if s["start"] + 5 >= self.t]
        return min(due, key=lambda s: s["start"]) if due else None
    def deadlines(self):
        """(latest moment to leave current spot, destination) for every open commitment"""
        d = []
        for r, (s, e) in self.bookings.items():
            d.append((e, loc(r)))
        for s in self.shows_todo:
            if s["start"] + 5 >= self.t: d.append((s["start"] - s["early"], (s["lat"], s["lon"])))
        return d
    def feasible(self, rid, w):
        """joining this standby queue now still lets us reach every commitment in time"""
        a = ATT[rid]; finish = self.t + walk_min(self.pos, loc(rid)) + w + a["dur"]
        for due, where in self.deadlines():
            if rid in self.bookings and where == loc(rid): continue
            if finish + walk_min(loc(rid), where) > due: return False
        return True
    # --- actions ---
    def go_show(self, s):
        wm = walk_min(self.pos, (s["lat"], s["lon"])); self.walk += walk_m(self.pos, (s["lat"], s["lon"])); self.pos = (s["lat"], s["lon"]); self.t += wm
        if self.t > s["start"] + 5: self.shows_missed.append(s["id"])
        else: self.t = max(self.t, s["start"]) + s["dur"]; self.shows_seen.append(s["id"])
        self.shows_todo.remove(s)
    def do_ride(self, rid, data, day, via_ll):
        a = ATT[rid]; wm = walk_min(self.pos, loc(rid)); self.walk += walk_m(self.pos, loc(rid)); self.t += wm; self.pos = loc(rid)
        st, w = wait_at(data, day, rid, self.t)
        if st != "OPERATING": self.t += 5; return False
        w = LL_WAIT if via_ll else w
        self.wait += w; self.t += w + a["dur"]; self.ride += a["dur"]
        self.todo.discard(rid); self.done.append(rid); self.log.append((a["name"], wm, w, via_ll))
        if rid in self.bookings:
            del self.bookings[rid]
            if via_ll: self.ll_used += 1
            if self.use_ll: self.book(self.t)
        if not self.todo and self.rides_finish is None: self.rides_finish = self.t
        return True

def run(data, day, dayf, strategy, wants, start, t0, use_ll, heuristic="typ", alpha=0.5, rng=None, deal_mode="typ", horizon=120, fill=False, lookahead=False):
    P = Party(wants, start, t0, use_ll, heuristic, dayf, rng)
    order = fixed_route(list(wants), start) if strategy == "route" else list(wants)
    if strategy == "random": rng.shuffle(order)
    guard = 0
    while (P.todo or P.shows_todo) and P.t < CLOSE and guard < 400:
        guard += 1; P.expire()
        # 1. a show that is due now
        s = P.next_show()
        if s and P.t >= s["start"] - s["early"] - walk_min(P.pos, (s["lat"], s["lon"])):
            P.go_show(s); continue
        if not P.todo:  # only shows left: wait near the show
            P.t += 5; continue
        # 2. an open Lightning Lane window: everyone uses it
        open_ll = [r for r, (st, e) in P.bookings.items() if r in P.todo and st <= P.t + walk_min(P.pos, loc(r)) <= e]
        if open_ll:
            if strategy == "app":
                r = min(open_ll, key=lambda r: walk_min(P.pos, loc(r)))
            else: r = open_ll[0]
            P.do_ride(r, data, day, True); continue
        # 3. choose a standby ride
        choice = None
        if strategy == "app":
            def cands(pos, t, todo, exclude=None):
                out = []
                for rid in todo:
                    if rid == exclude: continue
                    a = ATT[rid]; st, w = wait_at(data, day, rid, t)
                    if st != "OPERATING": continue
                    if rid in P.bookings and w > 15: continue      # hold the booking unless standby is trivial
                    walk = walk_min(pos, loc(rid)); finish = t + walk + w + a["dur"]
                    ok = True
                    for due, where in P.deadlines():
                        if rid in P.bookings and where == loc(rid): continue
                        if finish + walk_min(loc(rid), where) > due: ok = False; break
                    if not ok: continue
                    out.append((rid, w, walk, finish))
                return out
            def waste(rid, finish, others_min):
                """slack left before the next commitment that is too short for anything else"""
                dl = [due - walk_min(loc(rid), where) for due, where in P.deadlines() if not (rid in P.bookings and where == loc(rid))]
                if not dl: return 0
                slack = min(dl) - finish
                return max(0, slack) if 0 <= slack < others_min else 0
            cs = cands(P.pos, P.t, P.todo)
            best = None
            for rid, w, walk, finish in cs:
                a = ATT[rid]
                value = 3 if wants[rid] == 2 else 1.6
                if deal_mode == "typ": deal = min(2, max(.5, (a["typ"] + 5) / (w + 5)))
                elif deal_mode == "future": deal = min(2.5, max(.4, (expected_wait(rid, P.t + horizon, dayf) + 5) / (w + 5)))
                else: deal = 1
                cost = 2 * (alpha * w + (1 - alpha) * WALK_WEIGHT * walk) + a["dur"] + 4
                if fill:
                    others = [walk_min(loc(rid), loc(o)) + wo + ATT[o]["dur"] for o, wo, _, _ in cs if o != rid]
                    cost += waste(rid, finish, min(others) if others else 10)
                if lookahead:
                    nxt = cands(loc(rid), finish, P.todo - {rid})
                    if nxt:
                        cost += min(2 * (alpha * w2 + (1 - alpha) * WALK_WEIGHT * wk2) + ATT[r2]["dur"] for r2, w2, wk2, _ in nxt) * .5
                    elif len(P.todo) > 1:
                        cost += 30            # nothing would fit afterwards: likely idle
                score = value * deal / cost
                if w <= 10: score *= 1.25
                if best is None or score > best[0]: best = (score, rid)
            choice = best[1] if best else None
        else:
            for rid in order:
                if rid not in P.todo: continue
                st, w = wait_at(data, day, rid, P.t)
                if st != "OPERATING" or rid in P.bookings or not P.feasible(rid, w): continue
                choice = rid; break
        if choice is None:
            # nothing fits before the next commitment: walk to the nearest one and wait for it
            dl = P.deadlines()
            if dl:
                due, where = min(dl, key=lambda x: x[0]); P.walk += walk_m(P.pos, where); P.t += walk_min(P.pos, where); P.pos = where
            P.t += 5; continue
        P.do_ride(choice, data, day, False)
    for s in P.shows_todo: P.shows_missed.append(s["id"])
    return dict(walk_m=round(P.walk), wait_min=round(P.wait), ride_min=round(P.ride), rides_done=len(P.done),
                rides_finish=P.rides_finish, elapsed=(P.rides_finish - t0) if P.rides_finish else None, idle_min=round((P.rides_finish - t0) - P.walk / PACE - P.wait - P.ride) if P.rides_finish else None, busy_min=round(P.walk / PACE + P.wait + P.ride),
                shows_seen=len(P.shows_seen), shows_missed=len(P.shows_missed), ll_used=P.ll_used, ll_lost=P.ll_lost, log=P.log)

ROUTE_ORDER = ["adv", "front", "lib", "fant", "circus", "tomo", "main"]
def fixed_route(todo, start):
    order = []; pos = start
    for land in ROUTE_ORDER:
        pool = [r for r in todo if ATT[r]["land"] == land]
        while pool:
            nxt = min(pool, key=lambda r: dist(pos, loc(r))); order.append(nxt); pool.remove(nxt); pos = loc(nxt)
    return order

WANTS = {  # the family's list: 12 rides, two musts
    "9d4d5229-7142-44b6-b4fb-528920969a2c": 2, "b2260923-9315-40fd-9c6b-44dd811dbe64": 2, "de3309ca-97d5-4211-bffe-739fed47e92f": 1,
    "352feb94-e52e-45eb-9c92-e4b44c6b1a9d": 1, "2551a77d-023f-4ab1-9a19-8afec0190f39": 1, "86a41273-5f15-4b54-93b6-829f140e5161": 1,
    "796b0a25-c51e-456e-9bb8-50a324e301b3": 1, "72c7343a-f7fb-4f66-95df-c91016de7338": 1, "0d94ad60-72f0-4551-83a6-ebaecdd89737": 1,
    "f5aad2d4-a419-4384-bd9a-42f86385c750": 1, "0aae716c-af13-4439-b638-d75fb1649df3": 1, "ffcfeaa2-1416-4920-a1ed-543c1a1695c4": 1}
START_TIMES = [9 * 60, 9 * 60 + 30, 10 * 60, 11 * 60, 12 * 60, 13 * 60]

def starts():
    out = []
    for day in DAYS:
        for k in range(10):
            rng = random.Random(hash((day, k)) & 0xffff)
            st = LANDS[rng.choice(list(LANDS))]; st = (st[0] + rng.uniform(-.0003, .0003), st[1] + rng.uniform(-.0003, .0003))
            out.append((day, k, st, rng.choice(START_TIMES)))
    return out

def batch(data, dayfs, config):
    rows = []
    for day, k, st, t0 in starts():
        r = run(data, day, dayfs[day], config["strategy"], WANTS, st, t0, config["ll"], config.get("heur", "typ"), config.get("alpha", .5), random.Random(k), config.get("deal", "typ"), config.get("horizon", 120), config.get("fill", False), config.get("lookahead", False))
        rows.append(dict(day=day, k=k, start_t=t0, **{x: r[x] for x in ("walk_m", "wait_min", "ride_min", "rides_done", "elapsed", "idle_min", "busy_min", "shows_seen", "shows_missed", "ll_used", "ll_lost")}))
    return rows

def summarise(rows):
    fin = [r for r in rows if r["elapsed"] is not None]
    m = lambda key, rs=rows: statistics.mean(r[key] for r in rs) if rs else None
    el = sorted(r["elapsed"] for r in fin)
    return dict(walk_m=m("walk_m"), wait_min=m("wait_min"), elapsed=m("elapsed", fin), idle_min=m("idle_min", fin), busy_min=m("busy_min"), rides_done=m("rides_done"),
                finished_pct=100 * len(fin) / len(rows), shows_seen=m("shows_seen"), shows_missed=m("shows_missed"), ll_used=m("ll_used"), ll_lost=m("ll_lost"),
                elapsed_p10=el[len(el) // 10] if el else None, elapsed_p90=el[9 * len(el) // 10] if el else None)

ALPHAS = (.9, .8, .7, .6, .5, .4, .3, .2)
def main():
    global STAGGER
    wp = os.path.join(HERE, "waits.json")
    if os.path.exists(wp):
        W = json.load(open(wp)); data = W["data"]; dayfs = W.get("dayfs") or {}
    else: data, dayfs = None, {}
    if data is None or not dayfs:
        data2, dayfs = build_dataset()
        if data is None: data = data2
        json.dump({"days": DAYS, "slots": SLOTS, "rides": {r: ATT[r]["name"] for r in ATT}, "dayfs": dayfs, "data": data}, open(wp, "w"))
    APP = dict(strategy="app", ll=True, heur="saving", alpha=.4)
    configs = {}
    for st in ("app", "route", "random"):
        for ll in (False, True): configs[f"{st}{'+ll' if ll else ''}"] = dict(strategy=st, ll=ll, heur="saving", alpha=.4)
    for a in ALPHAS: configs[f"alpha{a}"] = dict(APP, alpha=a)
    for h in ("typ", "saving", "soonest"):
        configs[f"heur_app_{h}"] = dict(APP, heur=h); configs[f"heur_route_{h}"] = dict(strategy="route", ll=True, heur=h)
    out = {"configs": {}, "n": 140, "alphas": list(ALPHAS), "stagger": STAGGER, "walk_weight": WALK_WEIGHT}
    def add(name, cfg, rows=None):
        rows = rows if rows is not None else batch(data, dayfs, cfg); out["configs"][name] = dict(cfg=cfg, summary=summarise(rows), rows=rows)
        sm = out["configs"][name]["summary"]; print(f"{name:20s} elapsed {sm['elapsed']:.0f}  busy {sm['busy_min']:.0f}  idle {sm['idle_min']:.0f}  walk {sm['walk_m']:.0f}  wait {sm['wait_min']:.0f}  fin {sm['finished_pct']:.0f}%  shows missed {sm['shows_missed']:.2f}")
    for name, cfg in configs.items(): add(name, cfg)
    for stag in (0, 30, 60, 100):
        STAGGER = stag; add(f"stagger{stag}_app", APP); add(f"stagger{stag}_route", dict(strategy="route", ll=True, heur="saving"))
    STAGGER = 30
    def paired(a, b, key="elapsed"):
        A = {(r["day"], r["k"]): r for r in out["configs"][a]["rows"]}; B = {(r["day"], r["k"]): r for r in out["configs"][b]["rows"]}
        d = [B[k][key] - A[k][key] for k in A if A[k][key] is not None and B[k][key] is not None]
        return dict(diffs=d, median=statistics.median(d), mean=statistics.mean(d), wins_pct=100 * sum(1 for x in d if x > 0) / len(d))
    out["paired"] = {}
    for a, b in (("app", "route"), ("app", "random"), ("app+ll", "route+ll"), ("app+ll", "random+ll"), ("app+ll", "app"), ("route+ll", "route")):
        out["paired"][f"{a}_vs_{b}"] = dict(elapsed=paired(a, b), busy=paired(a, b, "busy_min"), walk=paired(a, b, "walk_m"))
    out["by_start"] = {name: {t0: statistics.mean(r["elapsed"] for r in out["configs"][name]["rows"] if r["start_t"] == t0 and r["elapsed"] is not None) for t0 in START_TIMES} for name in ("app", "route", "app+ll", "route+ll")}
    out["by_day"] = {name: {day: statistics.mean(r["elapsed"] for r in out["configs"][name]["rows"] if r["day"] == day and r["elapsed"] is not None) for day in DAYS} for name in ("app", "route", "app+ll", "route+ll")}
    out["weekend_days"] = [d for i, d in enumerate(DAYS) if is_weekend(i)]
    out["names"] = {r: ATT[r]["name"] for r in WANTS}
    json.dump(out, open(os.path.join(HERE, "results.json"), "w"))
    print("app+ll vs route+ll: median", out["paired"]["app+ll_vs_route+ll"]["elapsed"]["median"], "min, app wins", round(out["paired"]["app+ll_vs_route+ll"]["elapsed"]["wins_pct"]), "%")

if __name__ == "__main__": main()
