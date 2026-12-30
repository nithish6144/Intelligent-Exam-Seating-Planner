"""Exact branch-and-bound on small rooms, to check how close the search gets."""
from run_benchmark import Problem, optimize, synthetic, rooms


def exact(p, upper):
    left = [p.n_seats - sum(len(m) for m in p.members)] + [len(m) for m in p.members[1:]]
    lab = [0] * p.n_seats
    back = [[(j, w) for j, w in p.adj[i] if j < i] for i in range(p.n_seats)]
    best = [upper + 1e-6]

    def go(i, cost):
        if i == p.n_seats:
            best[0] = min(best[0], cost)
            return
        for t in range(p.T):
            if left[t]:
                c = cost + sum(w * p.S[t][lab[j]] for j, w in back[i])
                if c < best[0] - 1e-9 or (c <= best[0] and i < p.n_seats - 1):
                    left[t] -= 1
                    lab[i] = t
                    go(i + 1, c)
                    left[t] += 1

    go(0, 0.0)
    return best[0]


CASES = [([10, 5, 5], 4, 5), ([12, 4, 4], 4, 5), ([8, 6, 4, 2], 4, 5),
         ([13, 6, 5], 4, 6), ([9, 7, 5, 3], 4, 6), ([14, 6, 4], 4, 6)]

if __name__ == "__main__":
    hits = total = 0
    for sizes, r, c in CASES:
        p = Problem(synthetic(sizes), rooms(1, r, c))
        found = [optimize(p, max_iters=1500, seed=s)[1]["cost"] for s in range(5)]
        opt = exact(p, min(found))
        ok = sum(f - opt < 1e-6 for f in found)
        hits, total = hits + ok, total + len(found)
        print(f"sizes={sizes} room={r}x{c}: optimum {opt:.1f}, reached in {ok}/5 runs, "
              f"worst {max(found):.1f}", flush=True)
    print(f"optimal in {hits}/{total} runs")
