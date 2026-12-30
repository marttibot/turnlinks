// tl_solver.cpp: the solver of tl_tension.h as a library with plain C functions, for tl_solver.py and other programs.
// Part of TurnLinks. MIT licence.   Built by make: src/libsolver.so
#include "tl_circulation.h"

struct Problem {
  tl::Tension solver;
  std::vector<int> changed;
  explicit Problem(int nodes) : solver(nodes) { solver.remember = 1 << 24; }  // up to 128 MB for the way back
};

extern "C" {
Problem* tl_new(int nodes, const int* first) {
  auto* p = new Problem(nodes);
  p->solver.label.assign(first, first + nodes);
  return p;
}
void tl_free(Problem* p) { delete p; }
void tl_add(Problem* p, int64_t many, const int* a, const int* b, const int* d, const int* lo, const int* hi) {
  p->solver.relations.reserve(p->solver.relations.size() + many);
  for (int64_t i = 0; i < many; i++) p->solver.add(a[i], b[i], d[i], lo[i], hi[i]);
}
// code: place of every node on a space-filling curve, rising (null: one block); blocks of equal code >> base come first
int tl_solve(Problem* p, const uint32_t* code, int base, int talk) {
  std::vector<uint32_t> c;
  if (code) c.assign(code, code + p->solver.label.size());
  return p->solver.solve(c, base, talk);
}
int tl_attach(Problem* p, int a, int b, int d, int weight) { return p->solver.attach(a, b, d, weight); }
void tl_detach(Problem* p, int place) { p->solver.detach(place); }
// most > 0: gives up as soon as it is sure that the minimum rises by more than this; the change has to be taken away then
int64_t tl_settle(Problem* p, int64_t most, int64_t* visited, int* given_up) {
  auto s = p->solver.settle(most);
  p->changed.swap(s.changed);
  *visited = s.visited;
  *given_up = s.stopped;
  return p->changed.size();
}
int64_t tl_last(Problem* p) { return p->solver.last(); }
int64_t tl_back(Problem* p) {
  auto s = p->solver.back();
  p->changed.swap(s.changed);
  return p->changed.size();
}
const int* tl_changed(Problem* p) { return p->changed.data(); }
const int* tl_label(Problem* p) { return p->solver.label.data(); }
int tl_proven(Problem* p) { return p->solver.optimal(); }
double tl_cost(Problem* p) { return p->solver.energy(); }
// A problem from nothing but its arcs, solved once (tl_circulation.h). 0: done, 1: not proven, 2: the targets do not go together
int tl_circulation(int64_t nodes, int64_t arcs, const int64_t* a, const int64_t* b, const int64_t* target, const int64_t* down, const int64_t* up, int64_t* number, int64_t* flow) {
  try {
    tl::Circulation c(nodes, arcs, a, b, target, down, up);
    if (!c.solve()) return 1;
    for (int64_t i = 0; i < nodes; i++) number[i] = c.number(i);
    c.flows(flow);
    return 0;
  } catch (const std::invalid_argument&) {
    return 2;
  }
}
}
