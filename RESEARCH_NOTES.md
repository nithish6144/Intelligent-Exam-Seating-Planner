# Method and results (QL-ALNS for exam seating)

## Formulation
Seats form a grid per room. A group is a (subject, branch) pair. Minimise
`sum over neighbouring seats of W[direction] * S[group_u][group_v]`, with
W: side 20, front/back 4, diagonal 1, and S: same subject 1.0, same branch with a
different subject 0.3, otherwise 0. The weights are chosen, not learned or validated.

## Algorithm
1. Start: fill alternate seats, largest group first ("pattern").
2. Adaptive Large Neighbourhood Search: re-seat 6-24 students at a time using
   4 destroy x 3 repair operators, plus a conflict-directed swap move.
3. Tabular Q-learning (epsilon-greedy) picks the move. State = (stagnation level,
   search phase). The reward is the improvement in cost.
4. Simulated-annealing acceptance.
This is online learning on each instance. There is no training set or neural network.

## Results, 5 s budget, 5 seeds
Same-subject neighbour pairs (side / front / diagonal).

| Instance (students/seats) | Original greedy | Pattern | QL-ALNS (mean) |
|---|---|---|---|
| real_tight (1660/1680) | 363 / 350 / 1090 | 0 / 0 / 660 | 0 / 0 / 461 |
| real_spare (1660/1824) | 363 / 350 / 1090 | 0 / 0 / 555 | 0 / 0 / 304 |
| skewed (240/240), synthetic | 86 / 83 / 167 | 34 / 34 / 175 | 20 / 30 / 175 |
| hard_mixed (480/480), synthetic | 101 / 95 / 344 (2 unseated) | 0 / 0 / 238 | 0 / 0 / 193 |

## Does the learning help? Ablation, 1 s budget, 20 paired seeds
Mean weighted cost (lower is better). p: Wilcoxon signed-rank, QL against that method.

| Instance | Swap SA | ALNS uniform | ALNS roulette | QL-ALNS |
|---|---|---|---|---|
| real_tight | 483.2 (p<0.001) | 461.0 (p=0.24) | 460.4 (p=0.73) | 459.5 |
| real_spare | 343.5 (p<0.001) | 317.5 (p=0.001) | 315.4 (p=0.012) | 311.0 |
| skewed | 696.2 (p=0.18) | 695.8 (p=0.45) | 695.0 (p=0.32) | 695.3 |
| hard_mixed | 196.7 (p<0.001) | 193.9 (p=0.17) | 194.1 (p=0.07) | 193.3 |

**Supported:** ALNS beats plain swap annealing on three of four instances, and both
beat the original greedy by a wide margin.
**Weakly supported:** Q-learning beats other operator-selection rules on one instance
only (about 1-2%). With 12 tests, a Bonferroni threshold is about 0.004.
**Not supported:** "Q-learning is generally superior".

## Optimality check
On six small rooms (20-24 seats) exact branch-and-bound was matched in 30/30 runs.
This says nothing about optimality on large instances.

## Limits to state in a paper
- One institution's data; the "subject" mix is from one generated plan.
- Wall-clock budgets depend on the machine, so exact numbers will vary.
- ALNS with Q-learning operator selection is an existing technique. The
  contribution is its application, the formulation and the evaluation.
- OR-Tools CP-SAT was not available for comparison. Add it as an exact baseline.

## Reproduce
    python benchmarks/run_benchmark.py --time 5 --seeds 5
    python benchmarks/significance.py run real_spare 1 20   # repeat per instance
    python benchmarks/significance.py test                  # needs scipy
    python benchmarks/check_optimality.py
