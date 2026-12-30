"""solve_winding_min_cost_flow() of tl_solver.py, which needs nothing but the arcs: is what comes out the minimum? Beside every assignment of small graphs,
beside linear programming, and by the flows that prove it. And tl_circulation.h with one arc more after the solve, beside a new solve"""

import itertools
import os
import sys

import numpy as np
from scipy.optimize import linprog
from scipy.sparse import csr_matrix, hstack, identity

sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")]
from tl_solver import Solver, solve_winding_min_cost_flow


def cost(k, a, b, target, weight, side):
    r = k[..., b] - k[..., a] - target
    return (weight * np.where(side > 0, np.maximum(-r, 0), np.where(side < 0, np.maximum(r, 0), np.abs(r)))).sum(-1)


def proves(q, a, b, target, side, nodes):
    """Every flow within its bounds, at the bound where the arc is not met, and at every node as much comes in as goes out"""
    r, flow, c = q["winding"][b] - q["winding"][a] - target, q["flow"], q["capacity"]
    low, high = np.where(side > 0, 0, -c), np.where(side < 0, 0, c)
    balance = np.bincount(b, flow, nodes) - np.bincount(a, flow, nodes)
    return bool((flow >= low).all() and (flow <= high).all() and (flow[r > 0] == low[r > 0]).all() and (flow[r < 0] == high[r < 0]).all() and (balance == 0).all())


def main():
    rng = np.random.default_rng(5)
    every = np.array(list(itertools.product(range(-6, 7), repeat=4)))
    every = np.c_[np.zeros(len(every), int), every]
    for _ in range(60):
        m = rng.integers(3, 10)
        a = rng.integers(0, 5, m)
        b = (a + rng.integers(1, 5, m)) % 5
        target, weight, side = rng.integers(-2, 3, m), rng.integers(1, 5, m).astype(float), rng.choice([0, 0, 1, -1], m)
        q = solve_winding_min_cost_flow(5, a, b, target, weight, capacity_scale=1, side=side)
        assert q["quantized_objective"] == q["objective"] == cost(every, a, b, target, weight, side).min() and proves(q, a, b, target, side, 5)
    print("60 small graphs: the smallest cost of all assignments")

    n, m = 300, 1500
    a, b = rng.integers(0, n, m), rng.integers(0, n, m)
    a, b = a[a != b], b[a != b]
    true, side = rng.integers(-9, 10, n), rng.choice([0, 0, 0, 1, -1], len(a))
    target, weight = true[b] - true[a] + (rng.random(len(a)) < 0.2) * rng.integers(-3, 4, len(a)), rng.random(len(a)) * 3
    q = solve_winding_min_cost_flow(n, a, b, target, weight, side=side)
    row, one = np.arange(len(a)), np.ones(len(a))
    steps = csr_matrix((np.r_[one, -one], (np.r_[row, row], np.r_[b, a])), (len(a), n))
    slack = np.r_[np.where(side > 0, 0, 1), np.where(side < 0, 0, 1)] * np.r_[q["capacity"], q["capacity"]]
    best = linprog(np.r_[np.zeros(n), slack], A_eq=hstack([steps, -identity(len(a)), identity(len(a))]), b_eq=target, bounds=[(None, None)] * n + [(0, None)] * (2 * len(a)))
    assert abs(best.fun - q["quantized_objective"]) < 1e-6 * best.fun and proves(q, a, b, target, side, n), (best.fun, q["quantized_objective"])
    print(f"300 nodes, {len(a)} arcs: {q['quantized_objective']}, linear programming {best.fun:.0f}")

    q = solve_winding_min_cost_flow(5, [2, 0, 1], [0, 1, 2], [-5, 2, 3], [0.49, 0.5, 0.51], capacity_scale=1)
    assert q["quantization"]["dropped_arcs"] == 1 and q["winding"][4] == q["winding"][3] == 0 and q["winding"][2] - q["winding"][0] == 5
    heavy = solve_winding_min_cost_flow(3, [0, 0, 1], [1, 1, 2], [1, 2, 4], [1e6, 3e6, 5.0])  # weights that do not fit into one relation
    assert heavy["winding"][1] - heavy["winding"][0] == 2 and heavy["quantized_objective"] == 10**9 and proves(heavy, np.array([0, 0, 1]), np.array([1, 1, 2]), np.array([1, 2, 4]), np.zeros(3), 3)
    for wrong in (dict(b=[7]), dict(weight=[-1.0]), dict(side=[2]), dict(capacity_scale=0)):
        try:
            solve_winding_min_cost_flow(**{**dict(nodes=2, a=[0], b=[1], target=[0], weight=[1.0]), **wrong})
        except ValueError:
            continue
        raise AssertionError(f"{wrong} has been taken")

    side_ = 150  # a sheet of 150 x 150 places that a cut runs through, twice, in two parts that nothing joins
    grid = np.arange(side_ * side_).reshape(side_, side_)
    a, b = np.r_[grid[:-1].ravel(), grid[:, :-1].ravel()], np.r_[grid[1:].ravel(), grid[:, 1:].ravel()]
    target, weight = (rng.random(len(a)) < 0.1) * rng.choice([-1, 1], len(a)), rng.integers(1, 40, len(a)).astype(float)
    nodes, a, b, target, weight = 2 * grid.size, np.r_[a, a + grid.size], np.r_[b, b + grid.size], np.r_[target, target[::-1]], np.r_[weight, weight[::-1]]
    q = solve_winding_min_cost_flow(nodes, a, b, target, weight, capacity_scale=1)
    s = Solver(nodes, a, b, target, weight)
    assert s.solve() and s.cost() == q["quantized_objective"] and proves(q, a, b, target, np.zeros(len(a)), nodes)
    print(f"{nodes} nodes, {len(a)} arcs, in blocks: {q['quantized_objective']} in {q['timing']['solve']:.2f} s, in one piece the same")
    print("circulation: ok")


if __name__ == "__main__":
    main()
