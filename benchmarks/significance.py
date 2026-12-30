"""
Paired comparison of search methods over many seeds (needs scipy).

    python benchmarks/significance.py run  <instance> [seconds] [seeds]
    python benchmarks/significance.py test
"""
import csv, os, statistics, sys
from collections import defaultdict

from run_benchmark import INSTANCES, Problem, optimize, HERE

OUT = os.path.join(HERE, "results.csv")
METHODS = ["sa", "uniform", "roulette", "qlearning"]

if sys.argv[1] == "run":
    name = sys.argv[2]
    secs = float(sys.argv[3]) if len(sys.argv) > 3 else 1.0
    seeds = int(sys.argv[4]) if len(sys.argv) > 4 else 20
    make, room_list = INSTANCES[name]
    p = Problem(make(), room_list, compact=False)
    new = not os.path.exists(OUT)
    with open(OUT, "a", newline="") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["instance", "method", "seed", "seconds", "cost"])
        for seed in range(seeds):
            for m in METHODS:
                _, info = optimize(p, time_limit=secs, seed=seed, method=m)
                w.writerow([name, m, seed, secs, round(info["cost"], 3)])
else:
    from scipy.stats import wilcoxon
    data = defaultdict(dict)
    with open(OUT) as f:
        for r in csv.DictReader(f):
            data[(r["instance"], r["method"])][int(r["seed"])] = float(r["cost"])
    for name in sorted({k[0] for k in data}):
        q = data[(name, "qlearning")]
        print(name)
        for m in METHODS:
            x = data[(name, m)]
            line = f"  {m:10s} mean {statistics.mean(x.values()):8.2f} sd {statistics.pstdev(x.values()):.2f}"
            if m != "qlearning":
                d = [q[s] - x[s] for s in sorted(q)]
                pv = wilcoxon(d).pvalue if any(abs(v) > 1e-6 for v in d) else 1.0
                line += f"   qlearning-{m}: {statistics.mean(d):+.2f}  p={pv:.3f}"
            print(line)
