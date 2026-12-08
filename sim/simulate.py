#!/usr/bin/env python3
"""Two-week replay test for Kingdom Day's recommender.

Vibe-coded by ALR.

1. Builds a synthetic but realistic 14-day wait-time dataset (5-minute steps,
   9:00 to 22:00) calibrated on each ride's typical midday wait, with a daily
   curve, weekend lift, a 3 pm parade dip in the west of the park, random
   breakdowns and Disney-style rounding to 5 minutes.
2. Replays a family's ride list through three strategies from random start
   points and start times: the app's recommender (same scoring as index.html),
   a sensible pre-planned clockwise route, and a random order.
3. Writes waits.json, results.json and report.html next to this file.

Run: python3 simulate.py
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
PACE = 78  # m/min, the app's "Normal"
WALK_WEIGHT = 8  # same constant as index.html

def dist(a, b):
    R = 6371000; toR = math.radians
    dLat = toR(b[0] - a[0]); dLon = toR(b[1] - a[1])
    x = math.sin(dLat / 2) ** 2 + math.cos(toR(a[0])) * math.cos(toR(b[0])) * math.sin(dLon / 2) ** 2
    return 2 * R * math.asin(math.sqrt(x))
def walk_m(a, b): return dist(a, b) * 1.35          # path factor, as in the app
def walk_min(a, b): return max(1, round(walk_m(a, b) / PACE))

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
def build_dataset():
    data = {}
    for day_i, day in enumerate(DAYS):
        wd = day_i % 7  # 2026-11-24 is a Tuesday; index 4,5 are Sat/Sun
        dayf = random.uniform(1.15, 1.4) if wd in (4, 5) else random.uniform(.8, 1.05)
        data[day] = {}
        for a in ATT.values():
            ridef = random.uniform(.85, 1.15)
            waits, status = [], []
            down_until, noise = -1, 0.0
            if random.random() < .12 and a["kind"] in ("thrill", "dark"):
                ds = random.choice(SLOTS[12:-30]); down_until = ds + random.choice([30, 45, 60]); down_from = ds
            else: down_from = None
            for t in SLOTS:
                noise = .75 * noise + random.gauss(0, .08)
                base = a["typ"] * profile(t, a["land"]) * dayf * ridef * (1 + noise)
                w = max(5, int(round(base / 5.0)) * 5) if a["kind"] not in ("play", "transit") else 5
                if a["kind"] in ("show", "meet"): w = min(w, 30)
                if down_from is not None and down_from <= t < down_until: status.append("DOWN"); waits.append(None)
                else: status.append("OPERATING"); waits.append(w)
            data[day][a["id"]] = {"w": waits, "s": status}
    return data

# ---- 2. strategies ----
def wait_at(data, day, rid, t):
    i = min(len(SLOTS) - 1, max(0, (t - OPEN) // STEP))
    rec = data[day][rid]; return rec["s"][i], rec["w"][i]

def app_pick(data, day, pos, t, todo, wants):
    """Same scoring as candidates() in index.html."""
    best = None
    for rid in todo:
        a = ATT[rid]; st, w = wait_at(data, day, rid, t)
        if st != "OPERATING": continue
        walk = walk_min(pos, (a["lat"], a["lon"]))
        value = 3 if wants[rid] == 2 else 1.6
        deal = min(2, max(.5, (a["typ"] + 5) / (w + 5)))
        score = value * deal / (w + WALK_WEIGHT * walk + a["dur"] + 4)
        if w <= 10: score *= 1.25
        if best is None or score > best[0]: best = (score, rid)
    return best[1] if best else None

ROUTE_ORDER = ["adv", "front", "lib", "fant", "circus", "tomo", "main"]
def fixed_route(todo, start):
    """Clockwise through the lands, nearest-neighbour inside each land. Ignores waits."""
    order = []; pos = start
    for land in ROUTE_ORDER:
        pool = [r for r in todo if ATT[r]["land"] == land]
        while pool:
            nxt = min(pool, key=lambda r: dist(pos, (ATT[r]["lat"], ATT[r]["lon"])))
            order.append(nxt); pool.remove(nxt); pos = (ATT[nxt]["lat"], ATT[nxt]["lon"])
    return order

def run(data, day, strategy, wants, start, t0, rng):
    todo = set(wants); pos = start; t = t0
    walk_total = wait_total = ride_total = 0.0; done = []; log = []
    order = fixed_route(list(wants), start) if strategy == "route" else (list(wants) if strategy == "random" else None)
    if strategy == "random": rng.shuffle(order)
    while todo and t < CLOSE:
        if strategy == "app":
            rid = app_pick(data, day, pos, t, todo, wants)
            if rid is None: t += 10; continue           # everything on the list is down: wait 10 min
        else:
            rid = next((r for r in order if r in todo), None)
            st, _ = wait_at(data, day, rid, t)
            if st != "OPERATING":                       # fixed/random plans skip a down ride and come back later
                alt = next((r for r in order if r in todo and wait_at(data, day, r, t)[0] == "OPERATING"), None)
                if alt is None: t += 10; continue
                rid = alt
        a = ATT[rid]; wm = walk_min(pos, (a["lat"], a["lon"])); walk_total += walk_m(pos, (a["lat"], a["lon"]))
        t += wm; pos = (a["lat"], a["lon"])
        st, w = wait_at(data, day, rid, t)
        if st != "OPERATING":                            # went down while walking there
            t += 5; continue
        wait_total += w; t += w + a["dur"]; ride_total += a["dur"]
        todo.discard(rid); done.append(rid); log.append((rid, wm, w))
    return dict(walk_m=round(walk_total), wait_min=round(wait_total), ride_min=round(ride_total),
                finish=t if not todo else None, elapsed=(t - t0), done=len(done), log=log)

WANTS = {  # the family's list: 12 rides, two musts
    "9d4d5229-7142-44b6-b4fb-528920969a2c": 2,  # Seven Dwarfs
    "b2260923-9315-40fd-9c6b-44dd811dbe64": 2,  # Space Mountain
    "de3309ca-97d5-4211-bffe-739fed47e92f": 1,  # Big Thunder
    "352feb94-e52e-45eb-9c92-e4b44c6b1a9d": 1,  # Pirates
    "2551a77d-023f-4ab1-9a19-8afec0190f39": 1,  # Haunted Mansion
    "86a41273-5f15-4b54-93b6-829f140e5161": 1,  # Peter Pan
    "796b0a25-c51e-456e-9bb8-50a324e301b3": 1,  # Jungle Cruise
    "72c7343a-f7fb-4f66-95df-c91016de7338": 1,  # Buzz
    "0d94ad60-72f0-4551-83a6-ebaecdd89737": 1,  # Pooh
    "f5aad2d4-a419-4384-bd9a-42f86385c750": 1,  # small world
    "0aae716c-af13-4439-b638-d75fb1649df3": 1,  # Tea Party
    "ffcfeaa2-1416-4920-a1ed-543c1a1695c4": 1,  # PeopleMover
}

def main():
    data = build_dataset()
    json.dump({"days": DAYS, "slots": SLOTS, "rides": {r: ATT[r]["name"] for r in ATT}, "data": data}, open(os.path.join(HERE, "waits.json"), "w"))
    rows = []
    for day in DAYS:
        for k in range(10):
            rng = random.Random(hash((day, k)) & 0xffff)
            start = LANDS[rng.choice(list(LANDS))]; start = (start[0] + rng.uniform(-.0003, .0003), start[1] + rng.uniform(-.0003, .0003))
            t0 = rng.choice([9 * 60, 9 * 60 + 30, 10 * 60, 11 * 60, 12 * 60, 13 * 60])
            res = {s: run(data, day, s, WANTS, start, t0, random.Random(k)) for s in ("app", "route", "random")}
            for s, r in res.items():
                rows.append(dict(day=day, k=k, start_t=t0, strategy=s, **{x: r[x] for x in ("walk_m", "wait_min", "ride_min", "elapsed", "done", "finish")}))
            if day == DAYS[0] and k == 0:
                sample = {s: res[s]["log"] for s in res}
    # summary
    summ = {}
    for s in ("app", "route", "random"):
        rs = [r for r in rows if r["strategy"] == s]
        summ[s] = dict(walk_m=statistics.mean(r["walk_m"] for r in rs), wait_min=statistics.mean(r["wait_min"] for r in rs),
                       elapsed=statistics.mean(r["elapsed"] for r in rs), done=statistics.mean(r["done"] for r in rs),
                       finished_pct=100 * sum(1 for r in rs if r["finish"]) / len(rs),
                       elapsed_p10=sorted(r["elapsed"] for r in rs)[len(rs) // 10], elapsed_p90=sorted(r["elapsed"] for r in rs)[9 * len(rs) // 10])
    # paired wins
    wins = {"route": 0, "random": 0}; n = 0
    by = {}
    for r in rows: by.setdefault((r["day"], r["k"]), {})[r["strategy"]] = r
    for key, d in by.items():
        n += 1
        for s in wins:
            if d["app"]["elapsed"] < d[s]["elapsed"]: wins[s] += 1
    out = dict(rows=rows, summary=summ, wins={s: 100 * wins[s] / n for s in wins}, n=n, sample=sample, names={r: ATT[r]["name"] for r in WANTS},
               by_day={day: {s: statistics.mean(r["elapsed"] for r in rows if r["day"] == day and r["strategy"] == s) for s in ("app", "route", "random")} for day in DAYS})
    json.dump(out, open(os.path.join(HERE, "results.json"), "w"))
    for s in summ: print(s, {k: round(v, 1) for k, v in summ[s].items()})
    print("app faster than route in %.0f%% of runs, than random in %.0f%% (n=%d)" % (out["wins"]["route"], out["wins"]["random"], n))

if __name__ == "__main__": main()
