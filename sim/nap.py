#!/usr/bin/env python3
"""Princess day with a toddler's nap, 21 December 2026.

Vibe-coded by ALR.

The family leaves Davenport at 8:00: about 35 min to the Magic Kingdom car park in Christmas-week traffic,
then tram, security and monorail or ferry, so they tap in around 9:15. The little one has been awake since
about 6:30 and lasts roughly seven hours, so she needs to be asleep by about 13:15.

Three ways to spend that:
  none       no nap (the earlier replay, for reference)
  stroller   she sleeps in the stroller in the park 13:15 to 14:45; nothing on her list, then the 15:00 parade
  apartment  drive back at 13:00, sleep, return by 16:30; the parade and castle show are physically lost,
             the 18:15 Frozen castle show is the evening anchor instead
Each ordered by the app, by the written plan and at random, with Multi Pass (windows are never booked into the
nap, as a person would not). Also the stroller case with a 9:00 tap-in (leave Davenport at 7:40).

Run: python3 nap.py   -> nap.json
"""
import json, os, random, statistics, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import simulate as sm, princess as pr

NAP = None   # dict(start, end, lat, lon) ; lat None = asleep in the stroller wherever we are
_walk_m, _walk_min, _ll_earliest, _go_show = sm.walk_m, sm.walk_min, sm.ll_earliest, sm.Party.go_show
def walk_m(a, b): return 0 if None in a or None in b else _walk_m(a, b)
def walk_min(a, b): return 0 if None in a or None in b else _walk_min(a, b)
def ll_earliest(rid, t, dayf):
    s = _ll_earliest(rid, t, dayf)
    if s is None: return None
    for _ in range(3):   # a person picks a window that does not collide with the nap or a show
        if NAP and NAP["start"] - 50 < s < NAP["end"]: s = NAP["end"]
        for sh in sm.SHOWS:
            if sh["id"] != "nap" and sh["start"] - 45 < s < sh["start"] + sh["dur"]: s = sh["start"] + sh["dur"] + 5
    return None if s > sm.CLOSE - 60 else s
def go_show(self, s):
    if s["id"] != "nap": return _go_show(self, s)
    if s["lat"] is not None:
        self.walk += _walk_m(self.pos, (s["lat"], s["lon"])); self.t += _walk_min(self.pos, (s["lat"], s["lon"])); self.pos = (s["lat"], s["lon"])
    self.t = max(self.t, s["start"]) + s["dur"]; self.shows_todo.remove(s)
sm.walk_m, sm.walk_min, sm.ll_earliest, sm.Party.go_show = walk_m, walk_min, ll_earliest, go_show

PARADE = dict(id="parade", name="Festival of Fantasy Parade", lat=28.4189, lon=-81.5838, start=15 * 60, dur=20, early=10)
CASTLE = dict(id="castle", name="Mickey's Magical Friendship Faire", lat=28.4190, lon=-81.5812, start=16 * 60, dur=22, early=10)
FROZEN = dict(id="frozen", name="Frozen Holiday Surprise", lat=28.4190, lon=-81.5812, start=18 * 60 + 15, dur=15, early=10)
def hm(m): return f"{m // 60}:{m % 60:02d}"
def nap_show(start, end, where=None):
    return dict(id="nap", name="Nap", lat=where[0] if where else None, lon=where[1] if where else None, start=start, dur=end - start, early=0)
SCENARIOS = {
    "none":      dict(t0=9 * 60 + 15, nap=None, shows=[PARADE, CASTLE]),
    "stroller":  dict(t0=9 * 60 + 15, nap=(13 * 60 + 15, 14 * 60 + 45, None), shows=[PARADE, CASTLE]),
    "apartment": dict(t0=9 * 60 + 15, nap=(13 * 60, 16 * 60 + 30, pr.GATE), shows=[FROZEN]),
    "stroller_9":dict(t0=9 * 60, nap=(13 * 60 + 15, 14 * 60 + 45, None), shows=[PARADE, CASTLE]),
}

def batch(data, dayfs, strategy, ll, sc):
    rows = []
    for day in sm.DAYS:
        for k in range(10):
            r = sm.run(data, day, dayfs[day], strategy, pr.WANTS, pr.GATE, sc["t0"], ll, "saving", .4, random.Random(k))
            nap = (sc["nap"][1] - sc["nap"][0]) if sc["nap"] else 0
            rows.append(dict(day=day, k=k, done_at=(sc["t0"] + r["elapsed"]) if r["elapsed"] is not None else None, idle_min=(r["idle_min"] - nap) if r["idle_min"] is not None else None,
                             **{x: r[x] for x in ("walk_m", "wait_min", "rides_done", "elapsed", "busy_min", "shows_seen", "shows_missed", "ll_used", "ll_lost")}))
    return rows
def paired(A, B, key):
    a = {(r["day"], r["k"]): r for r in A}; b = {(r["day"], r["k"]): r for r in B}
    d = [b[k][key] - a[k][key] for k in a if a[k][key] is not None and b[k][key] is not None]
    return dict(median=statistics.median(d), mean=statistics.mean(d), wins_pct=100 * sum(1 for x in d if x > 0) / len(d))

def main():
    global NAP
    W = json.load(open(os.path.join(HERE, "waits.json"))); data = pr.christmas(W["data"], W["dayfs"]); dayfs = W["dayfs"]
    out = {"scenarios": {}, "paired": {}}
    for name, sc in SCENARIOS.items():
        NAP = dict(start=sc["nap"][0], end=sc["nap"][1]) if sc["nap"] else None
        sm.SHOWS = sc["shows"] + ([nap_show(*sc["nap"])] if sc["nap"] else [])
        out["scenarios"][name] = {}
        for strat in ("app", "plan", "random"):
            for ll in (True, False):
                key = f"{strat}{'+ll' if ll else ''}"; rows = batch(data, dayfs, strat, ll, sc)
                fin = [r for r in rows if r["done_at"] is not None]; m = lambda k, rs=rows: statistics.mean(r[k] for r in rs)
                s = dict(done_at=m("done_at", fin) if fin else None, finished_pct=100 * len(fin) / len(rows), rides_done=m("rides_done"), busy_min=m("busy_min"), walk_m=m("walk_m"), wait_min=m("wait_min"),
                         idle_min=m("idle_min", fin) if fin else None, shows_missed=m("shows_missed"), ll_used=m("ll_used"), ll_lost=m("ll_lost"))
                out["scenarios"][name][key] = dict(summary=s, rows=rows)
                if ll: print(f"{name:11s} {key:10s} done by {hm(round(s["done_at"])) if s['done_at'] else '--':6s} ({s['finished_pct']:.0f}% finish, {s['rides_done']:.1f} of 12)  busy {s['busy_min']:.0f}  idle {s['idle_min']:.0f}  walk {s['walk_m']:.0f} m  queue {s['wait_min']:.0f}  shows missed {s['shows_missed']:.2f}  LL used {s['ll_used']:.1f} lost {s['ll_lost']:.1f}")
        for a, b in (("app+ll", "plan+ll"), ("app+ll", "random+ll"), ("app", "plan")):
            out["paired"][f"{name}:{a}_vs_{b}"] = {k: paired(out["scenarios"][name][a]["rows"], out["scenarios"][name][b]["rows"], k) for k in ("done_at", "busy_min", "walk_m")}
            p = out["paired"][f"{name}:{a}_vs_{b}"]["done_at"]; print(f"   {a} vs {b}: {b} done {p['median']:+.0f} min later (median), {a} first on {p['wins_pct']:.0f}% of days")
    json.dump(out, open(os.path.join(HERE, "nap.json"), "w"))

if __name__ == "__main__": main()
