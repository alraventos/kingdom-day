#!/usr/bin/env python3
"""Princess-day replay: a toddler's list on a Christmas-week Monday (21 Dec 2026, park 9:00 to 23:00).

Vibe-coded by ALR.

Compares, on the 14 synthetic days scaled to Christmas-week crowds (waits x1.35, princess meets up to 75 min):
  app     the recommender ordering the same list from live waits
  plan    the written schedule, followed in order whatever the waits say
  random  the list in a random order
each with and without Multi Pass (three bookings at 7:00, biggest-saving first, 30 min apart, rebook after use).
Commitments: Festival of Fantasy parade 15:00 (Frontierland side) and the castle stage show at 16:00.
Every party arrives at the Main Street gate at 9:00, 9:30 or 10:00. No hotel nap break is modelled: it would
shift every strategy by the same two hours.

Run: python3 princess.py   -> princess.json
"""
import json, os, random, statistics, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import simulate as sm

PLAN = [  # the schedule's order; 2 = must
    ("86a41273-5f15-4b54-93b6-829f140e5161", 1),  # Peter Pan's Flight
    ("273ddb8d-e7b5-4e34-8657-1113f49262a5", 1),  # Prince Charming Regal Carrousel
    ("cf4b2ba4-3626-4de7-9d07-abe8a65b1665", 2),  # Meet Cinderella and Tiana
    ("3cba0cb4-e2a6-402c-93ee-c11ffcb127ef", 1),  # Under the Sea
    ("012a211b-4c91-451c-8a0e-5e3ab398eda8", 1),  # Meet Ariel
    ("e76c93df-31af-49a5-8e2f-752c76c937c9", 2),  # Enchanted Tales with Belle
    ("0d94ad60-72f0-4551-83a6-ebaecdd89737", 1),  # Winnie the Pooh
    ("890fa430-89c0-4a3f-96c9-11597888005e", 1),  # Dumbo
    ("f5aad2d4-a419-4384-bd9a-42f86385c750", 1),  # it's a small world
    ("ffcfeaa2-1416-4920-a1ed-543c1a1695c4", 1),  # PeopleMover
    ("96455de6-f4f1-403c-9391-bf8396979149", 1),  # Magic Carpets
    ("40737d3d-0ff6-4a9e-a050-beb87bf90120", 1),  # Meet Visiting Princesses
]
WANTS = dict(PLAN)
sm.LL_RIDES |= {"e76c93df-31af-49a5-8e2f-752c76c937c9", "cf4b2ba4-3626-4de7-9d07-abe8a65b1665", "40737d3d-0ff6-4a9e-a050-beb87bf90120", "012a211b-4c91-451c-8a0e-5e3ab398eda8"}
sm.SHOWS = [dict(id="parade", name="Festival of Fantasy Parade", lat=28.4189, lon=-81.5838, start=15 * 60, dur=20, early=10),
            dict(id="castle", name="Mickey's Magical Friendship Faire", lat=28.4190, lon=-81.5812, start=16 * 60, dur=22, early=10)]
XMAS = 1.35
GATE = (28.4168, -81.5813)
START_TIMES = [9 * 60, 9 * 60, 9 * 60 + 30, 10 * 60]

def christmas(data, dayfs):
    out = {}
    for day, rides in data.items():
        out[day] = {}
        for rid, rec in rides.items():
            a = sm.ATT[rid]; ws = []
            for i, (w, st) in enumerate(zip(rec["w"], rec["s"])):
                if w is None: ws.append(None); continue
                if a["kind"] in ("show", "meet"):
                    base = max(w, a["typ"] * sm.profile(sm.SLOTS[i], a["land"]) * dayfs[day])
                    ws.append(min(75, max(5, int(round(base * XMAS / 5)) * 5)))
                else: ws.append(max(5, int(round(w * XMAS / 5)) * 5))
            out[day][rid] = {"w": ws, "s": rec["s"]}
    return out

def starts():
    for day in sm.DAYS:
        for k in range(10):
            rng = random.Random(hash((day, k, "princess")) & 0xffff)
            yield day, k, GATE, rng.choice(START_TIMES)

def batch(data, dayfs, strategy, ll):
    rows = []
    for day, k, st, t0 in starts():
        r = sm.run(data, day, dayfs[day], strategy, WANTS, st, t0, ll, "saving", .4, random.Random(k))
        rows.append(dict(day=day, k=k, start_t=t0, **{x: r[x] for x in ("walk_m", "wait_min", "ride_min", "rides_done", "elapsed", "idle_min", "busy_min", "shows_seen", "shows_missed", "ll_used", "ll_lost")}))
    return rows

def paired(A, B, key="elapsed"):
    a = {(r["day"], r["k"]): r for r in A}; b = {(r["day"], r["k"]): r for r in B}
    d = [b[k][key] - a[k][key] for k in a if a[k][key] is not None and b[k][key] is not None]
    return dict(median=statistics.median(d), mean=statistics.mean(d), wins_pct=100 * sum(1 for x in d if x > 0) / len(d), n=len(d))

def main():
    W = json.load(open(os.path.join(HERE, "waits.json"))); data = christmas(W["data"], W["dayfs"]); dayfs = W["dayfs"]
    out = {"n": 140, "xmas": XMAS, "configs": {}, "paired": {}, "names": {r: sm.ATT[r]["name"] for r in WANTS}, "plan_order": [r for r, _ in PLAN]}
    for strat in ("app", "plan", "random"):
        for ll in (False, True):
            name = f"{strat}{'+ll' if ll else ''}"; rows = batch(data, dayfs, strat, ll); s = sm.summarise(rows)
            out["configs"][name] = dict(summary=s, rows=rows)
            print(f"{name:10s} finish {s['elapsed']:.0f} min  busy {s['busy_min']:.0f}  idle {s['idle_min']:.0f}  walk {s['walk_m']:.0f} m  queue {s['wait_min']:.0f}  done {s['finished_pct']:.0f}%  shows missed {s['shows_missed']:.2f}  LL used {s['ll_used']:.1f}")
    C = out["configs"]
    for a, b in (("app", "plan"), ("app", "random"), ("app+ll", "plan+ll"), ("app+ll", "random+ll"), ("plan+ll", "plan"), ("app+ll", "app")):
        out["paired"][f"{a}_vs_{b}"] = {k: paired(C[a]["rows"], C[b]["rows"], k) for k in ("elapsed", "busy_min", "walk_m", "wait_min")}
        p = out["paired"][f"{a}_vs_{b}"]["elapsed"]; print(f"{a} vs {b}: {b} takes {p['median']:+.0f} min more (median), {a} faster on {p['wins_pct']:.0f}% of days")
    out["by_start"] = {n: {t0: statistics.mean(r["elapsed"] for r in C[n]["rows"] if r["start_t"] == t0 and r["elapsed"] is not None) for t0 in sorted(set(START_TIMES))} for n in C}
    # one typical day's log for the write-up: a 9:00 start on the busiest day, app+ll
    busiest = max(dayfs, key=dayfs.get)
    out["sample"] = {n: sm.run(data, busiest, dayfs[busiest], n.split("+")[0], WANTS, GATE, 9 * 60, "+ll" in n, "saving", .4, random.Random(1))["log"] for n in ("app+ll", "plan+ll")}
    out["sample_day"] = busiest
    json.dump(out, open(os.path.join(HERE, "princess.json"), "w"))

if __name__ == "__main__": main()
