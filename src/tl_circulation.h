// tl_circulation.h: exact whole numbers for a list of arcs "b lies `target` further out than a", many of them wrong.
// Part of TurnLinks. MIT licence. No dependencies but tl_tension.h beside it.
//
//   minimise over whole numbers k:   sum over arcs   up * max(r, 0) + down * max(-r, 0),      r = k[b] - k[a] - target
//
// With up = down this is the L1 problem of a minimum-cost circulation (villa: solve_winding_min_cost_flow with LEMON), with one of
// them 0 a bound from one side. It needs nothing but the arcs: the first guess comes from a tree of the heaviest ones, and blocks of
// neighbours, which are solved first and then joined, from the number of steps to three nodes that lie far from each other. Both
// decide how long it takes, not what comes out: the minimum is proven, and the flows that prove it are given back.
#pragma once
#include <algorithm>
#include <cstdint>
#include <cstdlib>
#include <limits>
#include <numeric>
#include <stdexcept>
#include <vector>

#include "tl_tension.h"

namespace tl {

class Circulation {
 public:
  using Solver = TensionT<uint32_t>;
  static constexpr int64_t LARGEST = int64_t(1) << 27;  // weight of one relation; an arc of more weight becomes several
  static constexpr int64_t FARTHEST = 16000;            // the solver keeps r in 16 bits
  static constexpr int BLOCK = 2000;                    // nodes of the blocks that are solved first, about

  // Weights are whole numbers from 0 on. Throws std::invalid_argument if the targets around a cycle miss each other by FARTHEST.
  template <class Node, class Whole>
  Circulation(int64_t nodes, int64_t arcs, const Node* a, const Node* b, const Whole* target, const Whole* down, const Whole* up)
      : solver((int)nodes), order(nodes), place(nodes), arcs(arcs) {
    const int n = (int)nodes;
    const std::vector<int64_t> guess = heaviest_tree(n, a, b, target, down, up);
    std::iota(order.begin(), order.end(), 0);
    if (n > 2 * BLOCK) blocks(n, a, b);
    for (int k = 0; k < n; k++) place[order[k]] = k;
    int64_t middle = 0;
    if (n) {
      const auto ends = std::minmax_element(guess.begin(), guess.end());
      middle = (*ends.first + *ends.second) / 2;
    }
    for (int k = 0; k < n; k++) {
      const int64_t v = guess[order[k]] - middle;
      if (std::abs(v) > std::numeric_limits<int>::max() / 4) throw std::invalid_argument("the numbers become too large");
      solver.label[k] = (int)v;
    }
    std::vector<int64_t> begin(n + 1, 0);  // relations in the order of their first node, as the solver wants them
    for (int64_t e = 0; e < arcs; e++) begin[place[a[e]] + 1]++;
    std::partial_sum(begin.begin(), begin.end(), begin.begin());
    std::vector<int64_t> from(arcs);
    for (int64_t e = 0; e < arcs; e++) from[begin[place[a[e]]]++] = e;
    solver.relations.reserve(arcs);
    arc_of.reserve(arcs);
    for (int64_t e : from) {
      const int x = place[a[e]], y = place[b[e]];
      if (x == y) continue;  // costs the same whatever comes out
      const int64_t r = (int64_t)solver.label[y] - solver.label[x] - (int64_t)target[e];
      if (std::abs(r) >= FARTHEST) throw std::invalid_argument("the targets around a cycle miss each other by too much");
      for (int64_t lo = down[e], hi = up[e]; lo > 0 || hi > 0; lo -= LARGEST, hi -= LARGEST) {
        solver.add(x, y, (int)target[e], std::max<int64_t>(0, std::min(lo, LARGEST)), std::max<int64_t>(0, std::min(hi, LARGEST)));
        arc_of.push_back(e);
      }
    }
  }
  bool solve() { return solver.solve(code, base) && solver.optimal(); }
  int64_t number(int64_t node) const { return solver.label[place[node]]; }
  // Between -up and down for every arc; at every node they add up to nothing. An arc that is stretched (r > 0) has -up, one that is
  // pressed down.
  void flows(int64_t* flow) const {
    std::fill(flow, flow + arcs, 0);
    for (size_t k = 0; k < arc_of.size(); k++) flow[arc_of[k]] -= solver.relations[k].force;
  }
  // One more arc after the solve, and the new minimum from where it was: the nodes that have another number now.
  int attach(int64_t a, int64_t b, int target, int64_t weight) { return solver.attach(place[a], place[b], target, weight); }
  void detach(int name) { solver.detach(name); }
  size_t settle() { return solver.settle().changed.size(); }
  size_t blocks_first() const {
    size_t many = code.empty() ? 1 : 1;
    for (size_t k = 1; k < code.size(); k++) many += code[k] >> base != code[k - 1] >> base;
    return many;
  }

  Solver solver;

 private:
  std::vector<int> order, place;  // the node at every place along the curve, and the place of every node
  std::vector<uint32_t> code;
  int base = 0;
  int64_t arcs;
  std::vector<int64_t> arc_of;  // of every relation

  // The arcs at every node: arc[from[i]] .. arc[from[i + 1] - 1]
  struct Incidence {
    std::vector<int64_t> from, arc;
    template <class Node, class Used>
    Incidence(int n, int64_t arcs, const Node* a, const Node* b, Used&& used) : from(n + 2, 0) {
      for (int64_t e = 0; e < arcs; e++)
        if (used(e)) from[a[e] + 2]++, from[b[e] + 2]++;
      std::partial_sum(from.begin(), from.end(), from.begin());
      arc.resize(from.back());
      for (int64_t e = 0; e < arcs; e++)
        if (used(e)) arc[from[a[e] + 1]++] = e, arc[from[b[e] + 1]++] = e;
    }
  };

  template <class Node, class Whole>
  static std::vector<int64_t> heaviest_tree(int n, const Node* a, const Node* b, const Whole* target, const Whole* down, const Whole* up, int64_t arcs) {
    std::vector<int64_t> by(arcs), weight(arcs);
    std::iota(by.begin(), by.end(), 0);
    // an equation tells the step; a bound only where there is nothing better
    for (int64_t e = 0; e < arcs; e++) weight[e] = std::min<int64_t>(down[e], up[e]) * 4 + std::max<int64_t>(down[e], up[e]);
    std::stable_sort(by.begin(), by.end(), [&](int64_t x, int64_t y) { return weight[x] > weight[y]; });
    std::vector<int> root(n);
    std::iota(root.begin(), root.end(), 0);
    auto find = [&](int i) {
      while (root[i] != i) i = root[i] = root[root[i]];
      return i;
    };
    std::vector<char> inside(arcs, 0);
    for (int64_t e : by) {
      const int x = find(a[e]), y = find(b[e]);
      if (x != y) root[x] = y, inside[e] = 1;
    }
    const Incidence tree(n, arcs, a, b, [&](int64_t e) { return inside[e]; });
    std::vector<int64_t> number(n, 0);
    std::vector<char> seen(n, 0);
    std::vector<int> queue;
    for (int start = 0; start < n; start++) {
      if (seen[start]) continue;
      seen[start] = 1;
      queue.assign(1, start);
      for (size_t head = 0; head < queue.size(); head++) {
        const int i = queue[head];
        for (int64_t k = tree.from[i]; k < tree.from[i + 1]; k++) {
          const int64_t e = tree.arc[k];
          const bool out = a[e] == i;
          const int j = out ? b[e] : a[e];
          if (seen[j]) continue;
          seen[j] = 1;
          number[j] = number[i] + (out ? (int64_t)target[e] : -(int64_t)target[e]);
          queue.push_back(j);
        }
      }
    }
    return number;
  }
  template <class Node, class Whole>
  std::vector<int64_t> heaviest_tree(int n, const Node* a, const Node* b, const Whole* target, const Whole* down, const Whole* up) {
    return heaviest_tree(n, a, b, target, down, up, arcs);
  }

  // A place on a space-filling curve for every node, from nothing but the arcs
  template <class Node>
  void blocks(int n, const Node* a, const Node* b) {
    const Incidence all(n, arcs, a, b, [](int64_t) { return true; });
    std::vector<int> nearest(n, std::numeric_limits<int>::max()), steps, queue;
    std::vector<uint32_t> at(n, 0);
    int far_node = 0;
    for (int axis = -1; axis < 3; axis++) {  // the first walk only finds a node at the rim
      steps.assign(n, -1);
      queue.clear();
      auto walk = [&](int start) {
        size_t head = queue.size();
        steps[start] = 0;
        queue.push_back(start);
        for (; head < queue.size(); head++) {
          const int i = queue[head];
          for (int64_t k = all.from[i]; k < all.from[i + 1]; k++) {
            const int64_t e = all.arc[k];
            const int j = a[e] == i ? b[e] : a[e];
            if (steps[j] < 0) steps[j] = steps[i] + 1, queue.push_back(j);
          }
        }
      };
      walk(far_node);
      const size_t reached = queue.size();
      const int last = queue.back();
      for (int i = 0; i < n; i++)
        if (steps[i] < 0) walk(i);  // the other components, each by itself
      if (axis < 0) {
        far_node = last;
        continue;
      }
      const int64_t most = std::max(1, *std::max_element(steps.begin(), steps.end()));
      int far = -1;
      for (int i = 0; i < n; i++) {
        const uint32_t v = (uint32_t)(steps[i] * (int64_t)1023 / most);
        for (int bit = 0; bit < 10; bit++) at[i] |= ((v >> bit) & 1u) << (3 * bit + axis);
      }
      for (size_t k = 0; k < reached; k++) {
        const int i = queue[k];
        nearest[i] = std::min(nearest[i], steps[i]);
        if (nearest[i] > far) far = nearest[i], far_node = i;
      }
    }
    std::stable_sort(order.begin(), order.end(), [&](int x, int y) { return at[x] < at[y]; });
    code.resize(n);
    for (int k = 0; k < n; k++) code[k] = at[order[k]];
    for (; base < 30 && blocks_first() * BLOCK > (size_t)n; base++) {
    }
  }
};

}  // namespace tl
