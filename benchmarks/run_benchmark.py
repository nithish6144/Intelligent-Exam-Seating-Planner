"""
Compare seating methods under an equal time budget.

    python benchmarks/run_benchmark.py --time 5 --seeds 10
"""
import argparse, copy, csv, os, random, statistics, sys, time
from collections import namedtuple

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE)]
from optimizer import Problem, optimize          # noqa: E402
import original_greedy                           # noqa: E402

Student = namedtuple("Student", "roll branch year subject")


class MStudent:
    def __init__(self, roll, branch, year, subject):
        self.roll, self.branch, self.year, self.subject = roll, branch, year, subject


def real_students():
    codes = {"22": 4, "23": 3, "24": 2, "25": 1}
    path = os.path.join(os.path.dirname(HERE), "static", "assignments.csv")
    with open(path, encoding="utf-8") as f:
        return [MStudent(r["roll"], r["branch"], codes.get(r["roll"][:2], 0), r["subject"])
                for r in csv.DictReader(f)]


def synthetic(sizes):
    return [MStudent(f"B{b}-{i:04d}", f"B{b}", 3, f"SUB{b}")
            for b, n in enumerate(sizes) for i in range(n)]


def rooms(n, rows=6, cols=8):
    return [{"room_no": i + 1, "rows": rows, "cols": cols} for i in range(n)]


INSTANCES = {
    "real_tight": (real_students, rooms(35)),                  # 1660 students, 1680 seats
    "real_spare": (real_students, rooms(38)),                  # 1660 students, 1824 seats
    "skewed": (lambda: synthetic([140, 40, 30, 30]), rooms(5)),
    "hard_mixed": (lambda: synthetic([200, 90, 60, 50, 40, 30, 10]), rooms(10)),
    "balanced": (lambda: synthetic([60] * 4), rooms(5)),
    "many_groups": (lambda: synthetic([45, 40, 35, 30, 30, 25, 20, 10]), rooms(5)),
}


def original_labels(p, students, room_list):
    studs = [copy.copy(s) for s in students]
    groups = original_greedy.group_students(studs)
    exams = {f"{s.branch}_Y{s.year}": s.subject for s in studs}
    assigns, _ = original_greedy.generate_seating(groups, exams, room_list)
    type_of = {s.roll: t for t in range(1, p.T) for s in p.members[t]}
    index = {(s[0], s[1], s[2]): i for i, s in enumerate(p.seats)}
    lab = [0] * p.n_seats
    for roll, seat in assigns.items():
        lab[index[(seat.room, seat.r, seat.c)]] = type_of[roll]
    return lab, len(assigns)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--time", type=float, default=5.0)
    ap.add_argument("--seeds", type=int, default=10)
    ap.add_argument("--only", nargs="*", default=list(INSTANCES))
    ap.add_argument("--methods", nargs="*", default=["sa", "uniform", "roulette", "qlearning"])
    a = ap.parse_args()
    for name in a.only:
        make, room_list = INSTANCES[name]
        students = make()
        p = Problem(students, room_list, compact=False)
        print(f"\n== {name}: {len(students)} students, {p.n_seats} seats, {p.T - 1} groups")
        t = time.perf_counter()
        lab, placed = original_labels(p, students, room_list)
        dt = time.perf_counter() - t
        print(f"  original   {p.report(lab)}  placed {placed}/{len(students)}  {dt:.2f}s")
        print(f"  pattern    {p.report(p.constructive())}")
        for m in a.methods:
            runs = [optimize(p, time_limit=a.time, seed=s, method=m) for s in range(a.seeds)]
            costs = [info["cost"] for _, info in runs]
            reps = [p.report(lab) for lab, _ in runs]
            print(f"  {m:10s} mean {statistics.mean(costs):8.2f}  sd {statistics.pstdev(costs):6.2f}"
                  f"  best {min(costs):8.2f}  side {statistics.mean(r['same_subject_side'] for r in reps):.1f}"
                  f"  front {statistics.mean(r['same_subject_front'] for r in reps):.1f}"
                  f"  diag {statistics.mean(r['same_subject_diagonal'] for r in reps):.1f}"
                  f"  iters {statistics.mean(i['iterations'] for _, i in runs):.0f}", flush=True)
