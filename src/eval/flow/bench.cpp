// bench WHICH PROBLEM NODES [CHANGES]: one problem, three exact solvers. WHICH: network_simplex or cost_scaling of LEMON (the two that villa's
// solve_winding_min_cost_flow calls, here called in the same way: a circulation with the weights as bounds and -target as cost), or turnlinks.
// PROBLEM: what "dump" of tl_label writes (nodes, relations, labels, relations of 18 bytes); of it the first NODES nodes and the arcs among them.
#include <sys/resource.h>
#include <algorithm>
#include <chrono>
#include <cstdio>
#include <random>
#include <string>
#include "tl_circulation.h"
#ifdef WITH_LEMON
#include <lemon/cost_scaling.h>
#include <lemon/network_simplex.h>
#include <lemon/static_graph.h>
#endif
#pragma pack(push, 1)
struct Written { int a, b, force; uint16_t lo, hi; int16_t r; };
#pragma pack(pop)
using std::vector;
static double now() { return std::chrono::duration<double>(std::chrono::steady_clock::now().time_since_epoch()).count(); }
struct Problem { int64_t nodes; vector<int> a, b; vector<int64_t> target, down, up; };
static double cost(const Problem& p, const vector<int64_t>& k) {
  double s = 0;
  for (size_t e = 0; e < p.a.size(); e++) { const int64_t r = k[p.b[e]] - k[p.a[e]] - p.target[e]; s += r > 0 ? (double)p.up[e] * r : (double)p.down[e] * -r; }
  return s;
}
#ifdef WITH_LEMON
using Graph = lemon::StaticDigraph;
struct Values { using Key = Graph::Arc; using Value = int64_t; const vector<int64_t>* v; int64_t sign; int64_t operator[](Key e) const { return sign * (*v)[Graph::index(e)]; } };
template <class Solver> static vector<int64_t> lemon_solve(const Problem& p, const Graph& g) {
  Solver s(g);
  if (s.lowerMap(Values{&p.up, -1}).upperMap(Values{&p.down, 1}).costMap(Values{&p.target, -1}).run() != Solver::OPTIMAL) { printf("not optimal\n"); exit(1); }
  vector<int64_t> k(p.nodes); for (int i = 0; i < p.nodes; i++) k[i] = -s.potential(Graph::node(i)); return k;
}
#endif
int main(int argc, char** argv) {
  const std::string which = argv[1]; FILE* f = fopen(argv[2], "rb"); int64_t head[2]; if (!f || fread(head, 8, 2, f) != 2) return 2;
  Problem p; p.nodes = std::min<int64_t>(atoll(argv[3]), head[0]);
  { vector<int> label(head[0]); if (fread(label.data(), 4, head[0], f) != (size_t)head[0]) return 2;
    for (Written q; fread(&q, sizeof q, 1, f) == 1;) if (q.a < p.nodes && q.b < p.nodes) { p.a.push_back(q.a); p.b.push_back(q.b); p.target.push_back(label[q.b] - label[q.a] - q.r); p.down.push_back(q.lo); p.up.push_back(q.hi); } }
  fclose(f); printf("%-16s %9lld nodes %10zu arcs", which.c_str(), (long long)p.nodes, p.a.size()); fflush(stdout);
  vector<int64_t> k; const double t0 = now(); double t1 = 0; std::string more;
  if (which == "turnlinks") {
    tl::Circulation c(p.nodes, p.a.size(), p.a.data(), p.b.data(), p.target.data(), p.down.data(), p.up.data());
    if (!c.solve()) { printf(" not optimal\n"); return 1; }
    k.resize(p.nodes); for (int64_t i = 0; i < p.nodes; i++) k[i] = c.number(i);
    t1 = now(); const int many = argc > 4 ? atoi(argv[4]) : 0; vector<double> took; std::mt19937_64 rng(7);
    for (int i = 0; i < many; i++) {  // somebody says that two neighbours lie one further apart, or one nearer, and is believed
      const size_t e = rng() % p.a.size(); const double s0 = now(); const int name = c.attach(p.a[e], p.b[e], (int)(c.number(p.b[e]) - c.number(p.a[e]) + (rng() & 1 ? 1 : -1)), 100000); c.settle(); took.push_back(now() - s0); c.detach(name); c.settle(); }
    if (many) { std::sort(took.begin(), took.end()); char q[160]; snprintf(q, sizeof q, " | one arc more: median %.2f ms, slowest of %d %.0f ms", 1e3 * took[many / 2], many, 1e3 * took.back()); more = q; }
  } else {
#ifdef WITH_LEMON
    vector<std::pair<int, int>> ends; for (size_t e = 0; e < p.a.size(); e++) ends.emplace_back(p.a[e], p.b[e]);  // sorted by the first node in the file
    if (!std::is_sorted(ends.begin(), ends.end(), [](auto& x, auto& y) { return x.first < y.first; })) { printf(" not sorted\n"); return 1; }
    Graph g; g.build((int)p.nodes, ends.begin(), ends.end());
    k = which == "network_simplex" ? lemon_solve<lemon::NetworkSimplex<Graph, int64_t, int64_t>>(p, g) : lemon_solve<lemon::CostScaling<Graph, int64_t, int64_t>>(p, g); t1 = now();
#endif
  }
  rusage u; getrusage(RUSAGE_SELF, &u);
  printf(" | cost %.0f | %.2f s | %.2f GB%s\n", cost(p, k), t1 - t0, u.ru_maxrss / 1048576.0, more.c_str());
}
