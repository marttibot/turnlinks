#!/usr/bin/env python3
"""The solver of TurnLinks for any problem of this kind, as a Python class.  Part of TurnLinks, MIT licence.

Every node gets a whole number. A relation says "the number of b is the number of a plus d", and what it costs per step if
it is less (low) or more (high). The numbers with the lowest sum of all costs are found exactly, and the minimum is proven.
After that the problem stays open: one more relation, or one less, and settle() has the exact minimum of the changed
problem, usually in milliseconds, because only the surroundings of the change are looked at.

    import numpy as np
    from tl_solver import Solver
    s = Solver(nodes, a, b, d, weight)             # arrays; weights are whole numbers from 0 to 65535
    s.solve()                                      # True: proven minimum
    print(s.number, s.cost())
    k = s.attach(17, 4711, 3, 10000)               # somebody has counted: 4711 lies three windings further out than 17
    print(s.settle(), s.visited)                   # the nodes that have another number now, and how many were looked at
    s.detach(k); s.settle()                        # as before; or, for the last change, at once: s.back()

For many nodes give their positions, too (place=, n x 2 or n x 3): then blocks of neighbours are solved side by side and
joined, which is much quicker. docs/SOLVER.md shows the same for C++ (one header) and for the browser.
"""

import ctypes
import os
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
I32, U32, I64 = (np.ctypeslib.ndpointer(t, flags="C") for t in (np.int32, np.uint32, np.int64))
MOST = 65535
lib = None


def library():
    global lib
    if lib is None:
        if not os.path.exists(HERE + "/libsolver.so"):
            raise SystemExit("the programs are not built yet: run make")
        lib = ctypes.CDLL(HERE + "/libsolver.so")
        p, i, q = ctypes.c_void_p, ctypes.c_int, ctypes.c_int64
        for name, back, takes in (
            ("new", p, (i, I32)),
            ("free", None, (p,)),
            ("add", None, (p, q, I32, I32, I32, I32, I32)),
            ("solve", i, (p, p, i, i)),
            ("attach", i, (p, i, i, i, i)),
            ("detach", None, (p, i)),
            ("settle", q, (p, q, ctypes.POINTER(q), ctypes.POINTER(i))),
            ("last", q, (p,)),
            ("back", q, (p,)),
            ("changed", ctypes.POINTER(i), (p,)),
            ("label", ctypes.POINTER(i), (p,)),
            ("proven", i, (p,)),
            ("cost", ctypes.c_double, (p,)),
            ("circulation", i, (q, q, I64, I64, I64, I64, I64, I64, I64)),
        ):
            f = getattr(lib, "tl_" + name)
            f.restype, f.argtypes = back, takes
    return lib


def curve(place):
    """The place of every node on a space-filling curve (the bits of its coordinates in turn)"""
    p = np.asarray(place, float)
    bits = 30 // p.shape[1]
    q = p - p.min(0)
    q = np.minimum(q / max(q.max(), 1e-9) * 2**bits, 2**bits - 1).astype(np.uint32)
    code = np.zeros(len(p), np.uint32)
    for b in range(bits):
        for axis in range(p.shape[1]):
            code |= ((q[:, axis] >> b) & 1) << np.uint32(b * p.shape[1] + axis)
    return code


def first_guess(nodes, a, b, d, weight):
    """Numbers along a tree of the strongest relations"""
    from scipy.sparse import csr_matrix
    from scipy.sparse.csgraph import breadth_first_order, connected_components, minimum_spanning_tree

    o = np.argsort(-weight, kind="stable")
    low, high = np.minimum(a, b)[o].astype(np.int64), np.maximum(a, b)[o].astype(np.int64)
    _, k = np.unique(low * nodes + high, return_index=True)  # the strongest one of every pair
    k = o[np.sort(k)]
    k = k[a[k] != b[k]]
    tree = minimum_spanning_tree(csr_matrix((MOST + 1.0 - weight[k], (a[k], b[k])), (nodes, nodes))).tocoo()
    part, number = connected_components(tree, False)[1], np.zeros(nodes, np.int64)
    root = np.unique(part, return_index=True)[1]  # one more node holds the parts together
    links = csr_matrix((np.ones(len(tree.row) + len(root)), (np.r_[tree.row, np.full(len(root), nodes)], np.r_[tree.col, root])), (nodes + 1,) * 2)
    order, parent = breadth_first_order(links, nodes, False)
    key = np.r_[a[k].astype(np.int64) * nodes + b[k], b[k].astype(np.int64) * nodes + a[k]]
    step, s = np.r_[d[k], -d[k]], np.argsort(key)
    child = order[1:]
    up = parent[child]
    rise, inner = np.zeros(nodes + 1, np.int64), up < nodes
    rise[child[inner]] = step[s][np.searchsorted(key[s], up[inner].astype(np.int64) * nodes + child[inner])]
    parent[nodes] = nodes
    total = np.append(number, 0) + rise
    while (parent != parent[parent]).any():  # every node adds up the steps to its root, twice as far each time
        total += total[parent]
        parent = parent[parent]
    return total[:nodes].astype(np.int32)


class Solver:
    def __init__(self, nodes, a, b, d, low, high=None, place=None, first=None):
        self.lib, self.nodes, self.visited, self.open = library(), int(nodes), 0, False
        a, b, d, low = (np.asarray(v).astype(np.int32) for v in (a, b, d, low))
        high = low if high is None else np.asarray(high).astype(np.int32)
        if not len(a) == len(b) == len(d) == len(low) == len(high):
            raise ValueError("a, b, d and the weights must have the same length")
        if len(a) and (min(a.min(), b.min()) < 0 or max(a.max(), b.max()) >= nodes):
            raise ValueError("a relation leads to a node that is not there")
        if len(a) and (min(low.min(), high.min()) < 0 or max(low.max(), high.max()) > MOST):
            raise ValueError(f"weights must lie between 0 and {MOST}")
        number = first_guess(nodes, a, b, d, np.maximum(low, high)) if first is None else np.asarray(first, np.int32)
        code = None if place is None else curve(place)
        self.order = np.arange(nodes) if code is None else np.argsort(code, kind="stable")  # inside, the nodes follow the curve
        self.inside = np.empty(nodes, np.int32)
        self.inside[self.order] = np.arange(nodes, dtype=np.int32)
        self.code = None if code is None else np.ascontiguousarray(code[self.order])
        self.problem = self.lib.tl_new(nodes, np.ascontiguousarray(number[self.order]))
        a, b = self.inside[a], self.inside[b]
        o = np.argsort(a, kind="stable")
        self.lib.tl_add(self.problem, len(a), *(np.ascontiguousarray(v[o]) for v in (a, b, d, low, high)))

    def __del__(self):
        if getattr(self, "problem", None):
            self.lib.tl_free(self.problem)
            self.problem = None

    def solve(self, blocks=9, talk=False):
        """Finds the minimum. blocks: the first blocks have about so many bits of the curve in common"""
        if self.open:
            raise RuntimeError("the problem is solved: from here on attach(), detach() and settle()")
        code = None if self.code is None else self.code.ctypes.data
        base = 0 if code is None else max(0, 30 - int(np.ceil(np.log2(max(self.nodes, 2)))) + blocks)
        self.open = bool(self.lib.tl_solve(self.problem, code, base, talk))
        return self.open and self.proven()

    @property
    def number(self):
        inside = np.ctypeslib.as_array(self.lib.tl_label(self.problem), (self.nodes,))
        return inside[self.inside]

    def attach(self, a, b, d, weight):
        """One more relation; answers its name for detach()"""
        if not self.open:
            raise RuntimeError("solve() comes first")
        return self.lib.tl_attach(self.problem, int(self.inside[a]), int(self.inside[b]), int(d), min(int(weight), MOST))

    def detach(self, name):
        self.lib.tl_detach(self.problem, int(name))

    def settle(self, most=0):
        """The minimum of the changed problem. Answers the nodes whose number is another one now. most: give up as soon as
        it is sure that the minimum rises by more than this. Then given_up is True, and the change has to be taken away
        with back(), or with detach() and settle()"""
        seen, stop = ctypes.c_int64(), ctypes.c_int()
        many = self.lib.tl_settle(self.problem, int(most), ctypes.byref(seen), ctypes.byref(stop))
        self.visited, self.given_up = seen.value, bool(stop.value)
        return self.moved(many)

    def back(self):
        """Takes back what has been attached and detached since the last settle(), or, if nothing has, the last change that
        was settled, without any search. The changes before it can go in the same way, one after the other. Answers the nodes
        whose number is another one now, None if there is no way back"""
        return self.moved(self.lib.tl_back(self.problem)) if self.lib.tl_last(self.problem) else None

    def moved(self, many):
        return self.order[np.ctypeslib.as_array(self.lib.tl_changed(self.problem), (many,))] if many else np.zeros(0, np.int64)

    def cost(self):
        return self.lib.tl_cost(self.problem)

    def proven(self):
        """Independent of the search: do the forces balance at every node?"""
        return bool(self.lib.tl_proven(self.problem))


def solve_winding_min_cost_flow(nodes, a, b, target, weight, backend="tension", capacity_scale=1000, side=None):
    """Takes what the function of this name in villa takes (vc_object_store, since 29 December 2026: "small graphs", with LEMON), and gives back
    what that one gives back: the numbers with the smallest sum of weight * |number[b] - number[a] - target|, exactly. Weights become whole
    numbers, round(weight * capacity_scale); arcs that round to 0 are dropped. side, per arc: 0 as above, 1 the step is at least the target,
    -1 at most. Every connected part has one constant free; nodes without an arc get 0. Here no other library is needed, and a graph may have
    millions of nodes. To add arcs to a solved problem use Solver"""
    begin = time.perf_counter()
    a, b, target = (np.ascontiguousarray(np.asarray(v), np.int64) for v in (a, b, target))
    weight, side = np.asarray(weight, float), np.zeros(len(a), np.int64) if side is None else np.asarray(side, np.int64)
    if nodes < 1 or capacity_scale < 1 or not len(a) == len(b) == len(target) == len(weight) == len(side):
        raise ValueError("at least one node, a scale from 1 on, and as many targets, weights and sides as arcs")
    if len(a) and (min(a.min(), b.min()) < 0 or max(a.max(), b.max()) >= nodes):
        raise ValueError("an arc leads to a node that is not there")
    if not (np.isfinite(weight) & (weight >= 0)).all() or not np.isin(side, (-1, 0, 1)).all():
        raise ValueError("weights have to be finite and not negative, sides -1, 0 or 1")
    capacity = np.floor(weight * capacity_scale + 0.5).astype(np.int64)
    number, flow = np.zeros(nodes, np.int64), np.zeros(len(a), np.int64)
    ready = time.perf_counter()
    bad = library().tl_circulation(nodes, len(a), a, b, target, np.where(side < 0, 0, capacity), np.where(side > 0, 0, capacity), number, flow)
    if bad:
        raise ValueError("the targets around a cycle miss each other by thousands") if bad == 2 else RuntimeError("the minimum could not be proven")
    done = time.perf_counter()
    touched = np.zeros(nodes, bool)
    touched[a[capacity > 0]] = touched[b[capacity > 0]] = True
    number[~touched] = 0
    miss = number[b] - number[a] - target
    miss = np.where(side > 0, np.maximum(-miss, 0), np.where(side < 0, np.maximum(miss, 0), np.abs(miss)))
    kept = capacity > 0
    return dict(
        winding=number,
        flow=flow,
        capacity=capacity,
        quantization=dict(
            scale=capacity_scale, original_arcs=len(a), retained_arcs=int(kept.sum()), dropped_arcs=int((~kept).sum()), original_weight=float(weight.sum()),
            dropped_original_weight=float(weight[~kept].sum()), capacity_absolute_error=float(np.abs(capacity / capacity_scale - weight).sum()),
        ),
        backend="tension",
        quantized_objective=int((capacity * miss).sum()),
        objective=float((weight * miss).sum()),
        timing=dict(graph=ready - begin, solve=done - ready, total=time.perf_counter() - begin),
    )
