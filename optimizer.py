"""
Q-learning guided Adaptive Large Neighbourhood Search (QL-ALNS) for exam seating.

Problem
    Place students on the seats of rectangular rooms so that the weighted number of
    "similar" neighbouring pairs is as small as possible:

        cost = sum over neighbouring seat pairs (u, v) of  W[direction] * S[type_u][type_v]

    A "type" is a (subject, branch) pair. Students of one type are interchangeable
    for the objective, so the search assigns types to seats and roll numbers are
    filled in afterwards, in order.

The weights below are modelling assumptions. State them in any write-up.
"""
import math
import random
import time
from collections import defaultdict

# side-by-side copying is the worst case, so it is penalised far above diagonal
W_DIR = {"side": 20.0, "front": 4.0, "diagonal": 1.0}
SIM_SAME_SUBJECT = 1.0
SIM_SAME_BRANCH = 0.3          # same branch, different subject
EPS = 1e-9


class Problem:
    def __init__(self, students, rooms, compact=True, w_dir=W_DIR):
        """
        students : objects with .roll .branch .subject
        rooms    : dicts {"room_no", "rows", "cols"}, in the order they should be filled
        compact  : use only as many leading rooms as are needed to seat everyone
        """
        n = len(students)
        capacity = sum(r["rows"] * r["cols"] for r in rooms)
        if n > capacity:
            raise ValueError(f"{n} students but only {capacity} seats selected")

        if compact:
            used, total = [], 0
            for room in rooms:
                if total >= n:
                    break
                used.append(room)
                total += room["rows"] * room["cols"]
            rooms = used

        members = defaultdict(list)
        for s in students:
            members[(s.subject, s.branch)].append(s)
        # type 0 is "empty seat"
        keys = sorted(members, key=lambda k: (-len(members[k]), k))
        self.members = [[]] + [sorted(members[k], key=lambda s: s.roll) for k in keys]
        self.T = len(self.members)

        self.S = [[0.0] * self.T for _ in range(self.T)]
        for a, (sub_a, br_a) in enumerate(keys, 1):
            for b, (sub_b, br_b) in enumerate(keys, 1):
                if sub_a == sub_b:
                    self.S[a][b] = SIM_SAME_SUBJECT
                elif br_a == br_b:
                    self.S[a][b] = SIM_SAME_BRANCH

        self.seats, index = [], {}          # column-major, room by room
        for k, room in enumerate(rooms):
            for c in range(room["cols"]):
                for r in range(room["rows"]):
                    index[(k, r, c)] = len(self.seats)
                    self.seats.append((f"R{room['room_no']}", r, c, k))
        self.n_seats = len(self.seats)

        self.adj = [[] for _ in range(self.n_seats)]
        self.edges = []
        steps = ((0, 1, "side"), (1, 0, "front"), (1, 1, "diagonal"), (1, -1, "diagonal"))
        for (k, r, c), u in index.items():
            for dr, dc, name in steps:
                v = index.get((k, r + dr, c + dc))
                if v is not None and w_dir[name] > 0:
                    w = w_dir[name]
                    self.adj[u].append((v, w))
                    self.adj[v].append((u, w))
                    self.edges.append((u, v, w, name))

        self.room_seats = defaultdict(list)
        for i, seat in enumerate(self.seats):
            self.room_seats[seat[3]].append(i)

    # -- evaluation ----------------------------------------------------------
    def cost(self, lab):
        S = self.S
        return sum(w * S[lab[u]][lab[v]] for u, v, w, _ in self.edges)

    def report(self, lab):
        out = {"cost": round(self.cost(lab), 2)}
        for name in ("side", "front", "diagonal"):
            out[f"same_subject_{name}"] = sum(
                1 for u, v, _, d in self.edges
                if d == name and self.S[lab[u]][lab[v]] == SIM_SAME_SUBJECT)
        return out

    # -- conversion ----------------------------------------------------------
    def to_assignment(self, lab):
        """Return {roll: (room_id, row, col)}; rolls ascend in seat order per type."""
        cursor = [0] * self.T
        out = {}
        for i, t in enumerate(lab):
            if t:
                room, r, c, _ = self.seats[i]
                out[self.members[t][cursor[t]].roll] = (room, r, c)
                cursor[t] += 1
        return out

    # -- starting solution ---------------------------------------------------
    def constructive(self):
        """Fill alternate seats first, largest type first. Fast, strong baseline."""
        order = sorted(range(self.n_seats),
                       key=lambda i: ((self.seats[i][1] + self.seats[i][2]) % 2,
                                      self.seats[i][2] % 2, i))
        pool = [t for t in range(1, self.T) for _ in self.members[t]]
        # keep the unused seats spread over the last room(s)
        lab = [0] * self.n_seats
        for i, t in zip(order, pool):
            lab[i] = t
        return lab


class State:
    """Labelling plus M[i][t] = cost seat i would incur if it held type t."""

    def __init__(self, p, lab):
        self.p = p
        self.lab = list(lab)
        self.M = [[0.0] * p.T for _ in range(p.n_seats)]
        for i in range(p.n_seats):
            for j, w in p.adj[i]:
                for t in range(p.T):
                    self.M[i][t] += w * p.S[t][self.lab[j]]
        self.cost = p.cost(self.lab)
        self.bad = set()            # seats currently in a conflict
        self.bad_list = None
        for i in range(p.n_seats):
            self._flag(i)

    def _flag(self, i):
        if self.M[i][self.lab[i]] > EPS:
            if i not in self.bad:
                self.bad.add(i)
                self.bad_list = None
        elif i in self.bad:
            self.bad.remove(i)
            self.bad_list = None

    def random_bad(self, rng):
        if not self.bad:
            return rng.randrange(self.p.n_seats)
        if self.bad_list is None:
            self.bad_list = list(self.bad)
        return rng.choice(self.bad_list)

    def set(self, i, t):
        old = self.lab[i]
        if old == t:
            return
        self.cost += self.M[i][t] - self.M[i][old]
        self.lab[i] = t
        S, M = self.p.S, self.M
        for j, w in self.p.adj[i]:
            row = M[j]
            for x in range(1, self.p.T):
                row[x] += w * (S[x][t] - S[x][old])
            self._flag(j)
        self._flag(i)

    def swap_delta(self, i, j):
        a, b = self.lab[i], self.lab[j]
        Mi, Mj, S = self.M[i], self.M[j], self.p.S
        d = Mi[b] - Mi[a] + Mj[a] - Mj[b]
        for k, w in self.p.adj[i]:
            if k == j:
                d += w * (2 * S[a][b] - S[a][a] - S[b][b])
                break
        return d

    def swap(self, i, j):
        a, b = self.lab[i], self.lab[j]
        self.set(i, b)
        self.set(j, a)


# ---------------------------------------------------------------------------
# destroy operators: choose k seats whose students will be re-seated
# ---------------------------------------------------------------------------
def _fill(seats, k, n, rng):
    while len(seats) < min(k, n):
        seats.add(rng.randrange(n))
    return list(seats)


def d_random(st, k, rng):
    return _fill(set(), k, st.p.n_seats, rng)


def d_conflict(st, k, rng):
    seats = {st.random_bad(rng) for _ in range(k // 2)}
    return _fill(seats, k, st.p.n_seats, rng)


def d_block(st, k, rng):
    """A seat in conflict plus its surroundings, topped up with random seats."""
    start = st.random_bad(rng)
    seats, frontier = {start}, [start]
    while frontier and len(seats) < (2 * k) // 3:
        u = frontier.pop(rng.randrange(len(frontier)))
        for v, _ in st.p.adj[u]:
            if v not in seats and len(seats) < (2 * k) // 3:
                seats.add(v)
                frontier.append(v)
    return _fill(seats, k, st.p.n_seats, rng)


def d_two_rooms(st, k, rng):
    """Mix seats of a conflicting room with seats of another room."""
    rs = st.p.room_seats
    a = st.p.seats[st.random_bad(rng)][3]
    b = rng.randrange(len(rs))
    pool = rs[a] + (rs[b] if b != a else [])
    return rng.sample(pool, min(k, len(pool)))


DESTROY = (d_random, d_conflict, d_block, d_two_rooms)


# ---------------------------------------------------------------------------
# repair operators: put the removed types back on the freed seats
# ---------------------------------------------------------------------------
def _remove(st, seats):
    types = [st.lab[i] for i in seats]
    for i in seats:
        st.set(i, 0)
    return types


def r_greedy(st, seats, rng, noise=0.0):
    types = _remove(st, seats)
    # most constrained first: large classes before small ones, empties last
    types.sort(key=lambda t: (t == 0, t, rng.random()))
    free = list(seats)
    for t in types:
        if t == 0:
            break
        best = min(free, key=lambda i: st.M[i][t] + noise * rng.random())
        st.set(best, t)
        free.remove(best)


def r_noisy(st, seats, rng):
    r_greedy(st, seats, rng, noise=1.5)


def r_regret(st, seats, rng):
    """Fill next the seat that loses most if it does not get its best type."""
    count = defaultdict(int)
    for t in _remove(st, seats):
        count[t] += 1
    free = list(seats)
    while free:
        pick, pick_key = None, None
        for i in free:
            row = st.M[i]
            options = sorted((row[t], -count[t], t) for t in count if count[t])
            regret = options[1][0] - options[0][0] if len(options) > 1 else 0.0
            key = (regret, row[options[0][2]], rng.random())
            if pick_key is None or key > pick_key:
                pick, pick_key = (i, options[0][2]), key
        i, t = pick
        st.set(i, t)
        count[t] -= 1
        free.remove(i)


REPAIR = (r_greedy, r_noisy, r_regret)


def swap_burst(st, k, rng, temp, n_try=10):
    """Fine-grained move: k conflict-directed swaps, each accepted by annealing."""
    n = st.p.n_seats
    for _ in range(k * 4):
        i = st.random_bad(rng)
        best, bd = None, None
        for _ in range(n_try):
            j = rng.randrange(n)
            if st.lab[j] != st.lab[i]:
                d = st.swap_delta(i, j)
                if bd is None or d < bd:
                    best, bd = j, d
        if best is not None and (bd <= 0 or rng.random() < math.exp(-bd / temp)):
            st.swap(i, best)


ACTIONS = [(d, r) for d in range(len(DESTROY)) for r in range(len(REPAIR))] + ["swaps"]


# ---------------------------------------------------------------------------
# search
# ---------------------------------------------------------------------------
def optimize(p, time_limit=10.0, seed=0, method="qlearning", max_iters=None,
             t_start=1.5, t_end=0.05, alpha=0.1, gamma=0.8, eps=0.1):
    """
    method : "qlearning"  ALNS, operator chosen by epsilon-greedy Q-learning
             "uniform"    ALNS, operator chosen at random   (ablation)
             "roulette"   classic ALNS roulette wheel       (ablation)
             "sa"         plain swap simulated annealing    (baseline)
    Returns (best_labelling, info).

    With max_iters set, the run is reproducible for a given seed: cooling follows
    the iteration count instead of the clock.
    """
    rng = random.Random(seed)
    st = State(p, p.constructive())
    best, best_cost = list(st.lab), st.cost
    t0 = time.perf_counter()
    history = [(0.0, best_cost)]

    Q = defaultdict(lambda: [0.0] * len(ACTIONS))
    weights = [1.0] * len(ACTIONS)
    uses = [0] * len(ACTIONS)
    stall, it, temp, frac = 0, 0, t_start, 0.0

    def state_key():
        return (0 if stall < 20 else 1 if stall < 100 else 2, min(2, int(frac * 3)))

    while best_cost > EPS and p.n_seats > 1:
        if max_iters is not None:
            if it >= max_iters:
                break
            frac = it / max_iters
        elif it % 16 == 0 or method != "sa":
            frac = (time.perf_counter() - t0) / time_limit
            if frac >= 1:
                break
        temp = t_start * (t_end / t_start) ** frac
        it += 1

        if method == "sa":
            i = st.random_bad(rng) if rng.random() < 0.8 else rng.randrange(p.n_seats)
            j = rng.randrange(p.n_seats)
            if st.lab[i] != st.lab[j]:
                d = st.swap_delta(i, j)
                if d <= 0 or rng.random() < math.exp(-d / temp):
                    st.swap(i, j)
        else:
            s = state_key()
            if method == "qlearning":
                if rng.random() < eps:
                    a = rng.randrange(len(ACTIONS))
                else:
                    top = max(Q[s])
                    a = rng.choice([x for x, q in enumerate(Q[s]) if q >= top - EPS])
            elif method == "roulette":
                a = rng.choices(range(len(ACTIONS)), weights)[0]
            else:
                a = rng.randrange(len(ACTIONS))
            uses[a] += 1

            k = rng.randint(6, 24)
            before, saved = st.cost, None
            if ACTIONS[a] == "swaps":
                saved = list(st.lab)
                swap_burst(st, k, rng, temp)
                seats = None
            else:
                d, r = ACTIONS[a]
                seats = DESTROY[d](st, k, rng)
                saved = [st.lab[i] for i in seats]
                REPAIR[r](st, seats, rng)
            delta = st.cost - before

            accepted = delta <= EPS or rng.random() < math.exp(-delta / temp)
            if not accepted:
                changed = range(p.n_seats) if seats is None else seats
                for i, t in zip(changed, saved):
                    st.set(i, t)

            reward = 0.0
            if st.cost < best_cost - EPS:
                reward = 5.0 + (best_cost - st.cost)
            elif accepted and delta < -EPS:
                reward = 1.0 - delta
            if method == "qlearning":
                stall_next = 0 if reward else stall + 1
                s2 = (0 if stall_next < 20 else 1 if stall_next < 100 else 2, s[1])
                Q[s][a] += alpha * (reward + gamma * max(Q[s2]) - Q[s][a])
            elif method == "roulette":
                weights[a] = 0.95 * weights[a] + 0.05 * (0.1 + reward)

        if st.cost < best_cost - EPS:
            best, best_cost = list(st.lab), st.cost
            history.append((time.perf_counter() - t0, best_cost))
            stall = 0
        else:
            stall += 1

    info = {"cost": p.cost(best), "iterations": it, "method": method,
            "seconds": time.perf_counter() - t0, "history": history,
            "operator_uses": uses}
    return best, info
