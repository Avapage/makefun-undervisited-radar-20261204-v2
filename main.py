"""Undervisited Radar: rank the Roblox games under 25k visits most likely
to pass 100k visits within 30 days.

Method: per game, a Theil-Sen slope on log daily visits (robust to one-day
spikes) plus the fitted current daily level; a split logistic model (separate
fits for established games with 8+ nonzero days and for new launches) over
level, growth, visits still needed to reach 100k, favorites rate, average
session length and recent acceleration, fitted by ridge IRLS on the 12 public
practice snapshots. The expected number of breakouts E is the sum of the
probabilities; a week with E < 3.8 and falling platform drift answers the
empty list, otherwise the list holds about 0.85 * E picks, capped at 10.
Reads /input/<id>.in, writes /output/<id>.out. Stdlib only, deterministic.
"""
import json
import math
import os
import sys

# Fitted weights: [loglevel, slope, loggap, favrate, session, accel]
# mu/sd standardise each feature; w/b are the ridge-IRLS logistic fit
# (l2=8) on the 12 public practice snapshots, split by nonzero-day count.
EST = {
    "mu": [1.9129131521693015, 0.010128672575051005, 4.967409808644512,
           0.0524706189933198, 14.004379185986604, 0.14517192912599147],
    "sd": [0.6317801750416283, 0.07003747422056661, 0.03220016372996105,
           0.029637618968751656, 7.7375641122380285, 0.7090209539246167],
    "w": [1.3295274671235184, 1.001080270364755, -0.03701769313392977,
          0.45548102337943097, 0.21694513887694272, 0.14957890938391866],
    "b": -5.528105931712739,
}
NEW = {
    "mu": [2.530436567073953, -0.000496228781706984, 4.991334159264708,
           0.05244997864050972, 13.364583333333334, 3.871044247997844],
    "sd": [0.44371301138049296, 0.16904038656840004, 0.01074801945110892,
           0.0308834887205873, 7.779419686565459, 2.021143090473162],
    "w": [0.684107212579013, 0.3478369770400946, 0.24171571158603763,
          0.2748117731984816, 0.27999043089688697, 0.15429057559120252],
    "b": -3.447970771343367,
}
EMPTY_E = 3.8
LIST_FRAC = 0.85


def median(xs):
    xs = sorted(xs)
    n = len(xs)
    return xs[n // 2] if n % 2 else 0.5 * (xs[n // 2 - 1] + xs[n // 2])


def game_features(g):
    """Robust trend (Theil-Sen on log daily visits) + the six model features."""
    d = g["daily_visits"]
    n = len(d)
    nz = [(i, v) for i, v in enumerate(d) if v > 0]
    if len(nz) >= 2:
        slopes = []
        for a in range(len(nz)):
            la = math.log(nz[a][1])
            for b in range(a + 1, len(nz)):
                slopes.append((math.log(nz[b][1]) - la) / (nz[b][0] - nz[a][0]))
        slope = median(slopes)
        inter = median([math.log(v) - slope * i for i, v in nz])
        level = math.exp(inter + slope * (n - 1))
    elif nz:
        slope, level = 0.0, float(nz[0][1])
    else:
        slope, level = 0.0, 0.0
    last3 = sum(d[-3:]) / 3.0
    before = sum(d[:-3]) / (n - 3) if n > 3 else last3
    accel = math.log((last3 + 1.0) / (before + 1.0))
    gap = max(1, 100000 - g["visits"])
    feats = [
        math.log10(level + 1.0),
        slope,
        math.log10(gap),
        g["favorites"] / g["visits"] if g["visits"] else 0.0,
        g["avg_session_min"],
        accel,
    ]
    return len(nz), feats


def breakout_prob(nz, feats):
    m = EST if nz >= 8 else NEW
    z = m["b"]
    for j in range(6):
        z += m["w"][j] * (feats[j] - m["mu"][j]) / m["sd"][j]
    if z > 30:
        return 1.0
    if z < -30:
        return 0.0
    return 1.0 / (1.0 + math.exp(-z))


def rank_snapshot(snap):
    games = snap["games"]
    elig = [g for g in games if g["visits"] < 25000]
    scored = []
    total = 0.0
    for g in elig:
        nz, feats = game_features(g)
        p = breakout_prob(nz, feats)
        total += p
        scored.append((p, g["id"]))
    # Platform drift: established games (25k+ visits), second half vs first.
    estab = [g for g in games if g["visits"] >= 25000]
    if estab:
        h = len(estab[0]["daily_visits"]) // 2
        first = sum(sum(g["daily_visits"][:h]) for g in estab)
        second = sum(sum(g["daily_visits"][h:]) for g in estab)
        drift = second / first if first else 1.0
    else:
        drift = 1.0
    if total < EMPTY_E and drift < 1.0 and len(elig) >= 20:
        return []
    k = min(10, max(1, int(round(LIST_FRAC * total))))
    scored.sort(key=lambda t: (-t[0], t[1]))
    return [gid for _, gid in scored[:k]]


def run(in_path, out_path):
    with open(in_path, "r", encoding="utf-8") as f:
        snap = json.load(f)
    ranked = rank_snapshot(snap)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(json.dumps({"ranked": ranked}))


def main(argv):
    if len(argv) > 1 and os.path.isdir(argv[1]):
        in_dir = argv[1]
        out_dir = argv[2] if len(argv) > 2 else "/output"
        names = sorted(fn for fn in os.listdir(in_dir) if fn.endswith(".in"))
        for fn in names:
            run(os.path.join(in_dir, fn),
                os.path.join(out_dir, fn[:-3] + ".out"))
        return
    if len(argv) > 2:  # explicit input/output paths (local testing)
        run(argv[1], argv[2])
        return
    if len(argv) > 1 and os.path.isfile(argv[1]):
        cid = os.path.splitext(os.path.basename(argv[1]))[0]
        run(argv[1], os.path.join("/output", cid + ".out"))
        return
    in_dir = "/input"
    names = sorted(fn for fn in os.listdir(in_dir) if fn.endswith(".in"))
    for fn in names:
        cid = fn[:-3]
        run(os.path.join(in_dir, fn), os.path.join("/output", cid + ".out"))


if __name__ == "__main__":
    main(sys.argv)
