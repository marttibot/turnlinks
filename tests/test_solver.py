"""Test of src/tl_solver.py: random problems against linear programming (scipy), and changes after the solve against solves
from the beginning.  Part of TurnLinks, MIT licence."""

import os
import sys
import time

import numpy as np
from scipy.optimize import linprog
from scipy.sparse import coo_matrix

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from tl_solver import Solver


def programme(n, a, b, d, low, high):
    """The lowest cost by linear programming: k[b] - k[a] - d = up - down, up and down at least 0"""
    m, i = len(a), np.arange(len(a))
    rows = coo_matrix((np.r_[np.ones(m), -np.ones(m), -np.ones(m), np.ones(m)], (np.r_[i, i, i, i], np.r_[b, a, n + i, n + m + i])), (m, n + 2 * m))
    r = linprog(np.r_[np.zeros(n), high, low], A_eq=rows.tocsr(), b_eq=d, bounds=[(None, None)] * n + [(0, None)] * (2 * m), method="highs")
    assert r.status == 0, r.message
    return r.fun


def main():
    random = np.random.default_rng(3)
    for k in range(30):
        n, m = int(random.integers(2, 60)), int(random.integers(1, 200))
        a, b = random.integers(0, n, m), random.integers(0, n, m)
        keep = a != b
        a, b, d = a[keep], b[keep], random.integers(-4, 5, m)[keep]
        low, high = random.integers(0, 900, (2, len(a)))
        s = Solver(n, a, b, d, low, high, place=random.random((n, 3)) if k % 2 else None)
        assert s.solve()
        r = s.number[b] - s.number[a] - d
        assert s.cost() == np.where(r > 0, high * r, -low * r).sum() and abs(s.cost() - programme(n, a, b, d, low, high)) < 1e-3
    # a sheet of 90,000 nodes with wrong relations; then marks one after the other, and some of them taken away
    side = 300
    y, x = np.mgrid[:side, :side]
    node, true = np.arange(side * side).reshape(side, side), (x // 40 + (y > 150) * (x > 100)).ravel()
    a, b = np.r_[node[:, :-1].ravel(), node[:-1].ravel()], np.r_[node[:, 1:].ravel(), node[1:].ravel()]
    d = true[b] - true[a] + (random.random(len(a)) < 0.12) * random.integers(-1, 2, len(a))
    weight, place = random.integers(100, 1000, len(a)), np.c_[y.ravel(), x.ravel()]
    s, t = Solver(side * side, a, b, d, weight, place=place), time.time()
    assert s.solve()
    took, wrong = time.time() - t, (s.number - s.number[0] != true - true[0]).mean()
    marks, slowest, seen = {}, 0, 0
    for k in range(60):
        if marks and random.random() < 0.3:
            s.detach(marks_gone := random.choice(list(marks)))
            del marks[marks_gone]
        else:
            i, j = random.integers(0, side * side, 2)
            step = int(s.number[j] - s.number[i] + random.integers(-1, 2))
            marks[s.attach(i, j, step, 5000)] = (i, j, step)
        before, t = s.number.copy(), time.time()
        changed = s.settle()
        slowest, seen = max(slowest, time.time() - t), max(seen, s.visited)
        assert s.proven() and set(changed) == set(np.flatnonzero(before != s.number))
    was, given_up = s.cost(), 0
    for _ in range(40):  # changes that may only cost so much: given up and taken away, or not
        i, j = random.integers(0, side * side, 2)
        mark = s.attach(i, j, int(s.number[j] - s.number[i] + random.integers(-2, 3)), 5000)
        s.settle(most=600)
        given_up += s.given_up
        assert s.given_up or s.proven()
        if random.random() < 0.5:
            s.detach(mark)
            s.settle()
        else:
            assert s.back() is not None
        assert s.proven() and s.cost() == was
    numbers = [s.number.copy()]
    for _ in range(5):
        i, j = random.integers(0, side * side, 2)
        s.attach(i, j, int(s.number[j] - s.number[i]) + 1, 5000)
        s.settle()
        numbers.append(s.number.copy())
    while len(numbers) > 1:  # and the way back without a search, one change after the other
        before, gone = numbers.pop(), s.back()
        assert (s.number == numbers[-1]).all() and set(gone) == set(np.flatnonzero(before != s.number)) and s.proven()
    assert s.cost() == was
    assert 0 < given_up < 40
    e = np.array(list(marks.values()))
    fresh = Solver(side * side, np.r_[a, e[:, 0]], np.r_[b, e[:, 1]], np.r_[d, e[:, 2]], np.r_[weight, np.full(len(e), 5000)], place=place)
    assert fresh.solve() and fresh.cost() == s.cost(), (fresh.cost(), s.cost())
    print(f"test_solver: ok, 30 problems as cheap as by linear programming; 90,000 nodes in {took:.1f} s with {100 * wrong:.1f} % wrong, 60 changes in at most {1000 * slowest:.0f} ms each, the same cost as a new solve")


if __name__ == "__main__":
    main()
