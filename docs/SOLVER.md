# The solver in your own program

Several programs give every piece of a scroll a whole number, and all of them end up with the same problem: millions of relations "b lies d windings further out than a", many of them wrong. The solver of TurnLinks finds the numbers that violate them least, exactly, and keeps the problem open afterwards: add one more relation, for example a mark that somebody sets, and it has the exact minimum of the changed problem in milliseconds. It does not know what a scroll is, so it fits into any of these programs, and into VC3D: the nodes can be pieces of sheet, traced patches, or fibres as in the team's [winding graph](https://github.com/ScrollPrize/villa/blob/main/vesuvius/docs/wgraph-quickstart.md). MIT licence, no dependencies.

**What it minimises.** Every relation has a wanted difference `d` and two weights: `low` for every step by which the difference is smaller, `high` for every step by which it is larger. The sum over all relations becomes as small as it can be with whole numbers. That covers "these two pieces lie on one sheet" (`d` = 0, both weights equal), "the next sheet lies one further out, or two if one is hidden" (`d` = 1, a large `low`, a small `high`), and, with several relations between the same two pieces, any convex cost.

**Behind the team's winding graph, for example.** Its [winding stage](https://github.com/ScrollPrize/villa/blob/main/vesuvius/docs/wgraph.md) solves a graph of this kind, whose nodes are fibres and whose relations are their crossings, and its page says that the links that annotators make between fibres do not enter it yet. With this solver such a link is one `attach()` and one `settle()`: the exact answer for the whole graph, without another solve, and `back()` if it was wrong. The size would fit: their example has 3.5 million fibres and 135 million relations, the whole of Scroll 1 has 13.3 million pieces of sheet and 112 million relations here, and takes 4.5 GB of memory on one CPU core. (We have not tried it with their files.)

## Python

```python
import sys; sys.path.append("src")      # after `make`
from tl_solver import Solver

s = Solver(nodes, a, b, d, weight, place=xyz)     # numpy arrays; weights are whole numbers from 0 to 65,535
s.solve()                                         # True: the minimum is proven
s.number                                          # one whole number per node
mark = s.attach(17, 4711, 3, 10000)               # 4711 lies three windings further out than 17
changed = s.settle()                              # the nodes that have another number now
s.detach(mark); s.settle()                        # as before; or, for the last change, at once: s.back()
```

`place` (the positions of the nodes) is optional, but it makes the first solve much quicker. [`tests/test_solver.py`](../tests/test_solver.py) compares the solver with linear programming on small problems, and on a larger one it compares changes, one after the other, with a new solve. A million nodes with two million relations, one in eight of them wrong: 8 s for the solve on one core, then a median of 39 ms for a random mark and 0.4 s at most.

## C++

One header, [`src/tl_tension.h`](../src/tl_tension.h), 1,100 lines, C++17 and OpenMP:

```cpp
#include "tl_tension.h"

tl::Tension t(nodes);
t.label = first_guess;                    // any numbers; the better, the quicker
for (...) t.add(a, b, d, low, high);
t.solve();                                // t.label has the numbers, t.optimal() tests them once more
int mark = t.attach(a, b, d, weight);
auto s = t.settle();                      // s.changed: the nodes that moved, s.visited: how many were looked at
t.detach(mark); t.settle();
```

**Undoing needs no search.** With `t.remember = 10'000'000` the solver writes down up to that many forces that changes have touched (8 bytes each), and `t.back()` undoes the last change at once: labels and forces are what they were, so nothing has to be proven again. That works for one change after the other, and also in the middle of a search. In PHerc0332 a mark that moves 350,000 of 1.4 million pieces takes 3 s, and undoing it 0.05 s; detaching it and settling again takes 20 to 40 s.

To try many changes, give each of them a limit: `t.settle(most)` stops as soon as it is certain that the minimum rises by more than `most`, and `s.stopped` says so. Then undo the change with `back()`. This saves you the changes that would have moved half of the problem (`turnlinks.py live --suggest` tries hundreds of corrections in this way).

[`examples/solver.cpp`](../examples/solver.cpp) is a complete program: two sheets whose links cross over at one place, and two marks that correct this. The solver takes about 40 bytes per node and 22 per relation. `t.solve(code)` solves blocks of neighbours in parallel and joins them (`code`: the place of every node on a space-filling curve; the nodes must be in this order). `t.checkpoint` names a file for long solves that may be interrupted, and `t.keep(file)` and `t.start` let a later program continue from a finished solve.

## In the browser

[`web/live_wasm.cpp`](../web/live_wasm.cpp) turns the same header into a WebAssembly module of 60 KB with a dozen functions ([how to build it](../web/README.md)). The pages in the browser run on it, for example [PHerc. 332](https://marttibot.github.io/turnlinks-data/pherc0332/).

## How a change stays small

After the solve every relation carries a force between its two weights, and the forces balance at every node: this is the proof of the minimum. A new relation upsets the balance at its two ends. From there two search trees grow, one from each end, at each step the one that has looked at fewer nodes. If they meet, some force flows along the path, and they carry on. If one of them can grow no further, its nodes move by one winding, which lowers the cost. So only the smaller side of a change is ever looked at in full, and when all forces balance again, the minimum is proven again. The search is that of Boykov and Kolmogorov (2004); the descent by moving sets of nodes goes back to Murota and to Kolmogorov and Shioura ([CREDITS.md](../CREDITS.md)).
