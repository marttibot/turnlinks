// tl_tension.h: exact integer labels for a sum of convex costs with two slopes.
// Part of TurnLinks. MIT licence.
//
//   minimise over whole numbers k:   sum over relations   hi * max(r, 0) + lo * max(-r, 0),    r = k[b] - k[a] - d
//
// Independent implementation from the published descriptions of the ideas it joins (references in CREDITS.md):
//  - Steepest descent for such (L-natural convex) functions moves a whole set of nodes by one, and the best set is a
//    minimum cut (Murota; Kolmogorov and Shioura).
//  - The cut is found with two search trees that are kept between augmentations (Boykov and Kolmogorov).
//  - Small blocks are solved side by side first and then joined two by two (Liu and Sun), here along a space-filling
//    curve. At a join one half is first shifted as a whole to where it fits the other half best.
//
// Every relation carries a force between the left and the right slope of its cost. It stays there when a set moves or
// when two blocks are joined, so no work is thrown away. When the forces balance at every node, the labels are a global
// minimum of the whole sum. That is the stopping test, and optimal() repeats it independently.
//
// Labels and forces are a complete state at any time: the solver can be stopped, saved to a file and continued.
//
// usage:  tl::Tension t(nodes);  t.label = first guess;  t.add(a, b, d, lo, hi) ...;  t.solve();  t.optimal();  t.label
#pragma once
#include <omp.h>

#include <algorithm>
#include <atomic>
#include <cstdint>
#include <cstdio>
#include <deque>
#include <limits>
#include <string>
#include <vector>

namespace tl {

// Weight: uint16_t for single relations, uint32_t for sums of many
template <class Weight>
class TensionT {
 public:
  // 18 bytes with uint16_t. r = label[b] - label[a] - d; a relation that waits for a join holds WAITING + d instead.
  struct __attribute__((packed, aligned(2))) Relation {
    int a, b, force;
    Weight lo, hi;
    int16_t r;
  };
  std::vector<Relation> relations;
  std::vector<int> label;
  int moves = 0;                  // set moves one after the other; blocks run side by side, the longest chain counts
  int64_t paths = 0;              // augmenting paths
  std::string checkpoint;         // file for labels and forces; an interrupted solve goes on from it
  std::string start;              // state of a solve before this one, to begin with: the same nodes and relations, but without
  std::vector<int64_t> added;     // the relations at these places (rising), or with them; their costs may differ, too
  double every = 300;             // seconds between two checkpoints
  std::atomic<bool> stop{false};  // set it (from a signal handler) to save the state and leave

  explicit TensionT(int nodes) : label(nodes, 0), n(nodes) {}

  static Weight clip(int64_t v) {
    return (Weight)std::min<int64_t>(v, std::min<int64_t>(std::numeric_limits<Weight>::max(), 1 << 28));
  }
  // Set the labels first: r is computed from them here.
  Relation relation(int a, int b, int d, int64_t lo, int64_t hi) const {
    return {a, b, 0, clip(lo), clip(hi), (int16_t)(label[b] - label[a] - d)};
  }
  void add(int a, int b, int d, int64_t lo, int64_t hi) { relations.push_back(relation(a, b, d, lo, hi)); }
  double energy() const {
    double s = 0;
#pragma omp parallel for reduction(+ : s)
    for (size_t i = 0; i < relations.size(); i++)
      s += relations[i].r > 0 ? (double)relations[i].hi * relations[i].r : (double)relations[i].lo * -relations[i].r;
    return s;
  }
  // code: place of every node on a space-filling curve (nodes sorted by it; empty = one block). Blocks of equal
  // code >> base are solved first, then joined bit by bit. Relations are sorted by their node a if they are not yet.
  // false = stopped from outside, the checkpoint holds the state.
  bool solve(const std::vector<uint32_t>& code = {}, int base = 0, bool talk = false);
  // Independent test: every force lies within the slopes, and the forces balance at every node.
  bool optimal() const;
  // Writes labels and forces of a finished solve, for `start` of a later one. The file gets its name when it is complete.
  bool keep(const std::string& file) { return save(file, 0, 32); }

  // ---- Changes after the solve. attach() adds a relation, detach() takes any away; settle() then finds the
  // minimum of the changed sum. It only visits the surroundings of the change, about twice as many nodes as have to
  // move, so it takes milliseconds to seconds, also with many millions of nodes. With `most` it stops as soon as it is
  // sure that the minimum rises by more than this: detach() the change then, and settle() again. With `pause` it returns
  // after it has looked at about so many relations, and the next settle() goes on, or drop() ends the search: so a
  // program with a window can stay alive.
  struct Settled {
    int moves = 0;         // set moves
    int64_t paths = 0;     // augmenting paths
    int64_t visited = 0;   // nodes that were looked at
    int64_t cost = 0;      // the relations of the first problem cost this much more than before
    bool stopped = false;  // the minimum rises by more than `most`
    bool paused = false;   // not ready yet: call settle() again
    std::vector<int> changed;  // nodes whose label is another one now
    int64_t torn = 0;  // of the relations of the first problem that want one difference and no other (lo == hi): the weight
                       // of those that are not kept now, less that of those that were not kept before
  };
  // back() takes the last change back without any search, also in the middle of one: labels and forces are as they were,
  // and the relations that came with it are gone. For this the solver writes down the forces that a change touches,
  // `remember` of them in all (8 bytes each); the oldest changes are forgotten first. last() names the last change that can
  // be taken back; 0 = none.
  size_t remember = 0;
  int64_t last() const { return steps.empty() ? 0 : steps.back().name; }
  Settled back();
  void forget();
  void open() { index(); }  // for a problem that comes solved, with its forces: before the first change
  int attach(int a, int b, int d, int64_t weight);  // its place in relations
  void detach(int place);
  Settled settle(int64_t most = 0, int64_t pause = 0);
  void drop();

 private:
  enum : int8_t { FREE = 0, SOURCE = 1, SINK = 2 };                         // which search tree a node belongs to
  static constexpr int NONE = -1, ROOT = -2, ORPHAN = -3, WAITING = 20000;  // special values of parent and of r
  struct Node {
    int64_t excess;           // net force that arrives; > 0: source side, wants a smaller label
    int parent, stamp, dist;  // parent = arc to the parent in the search tree; dist = steps to the root, found at stamp
    int8_t tree;
    bool queued, found;  // it waits in a queue; settle() has it in its list of what was seen
  };
  struct Block {
    int lo, hi, now = 0, moves = 0;  // nodes lo..hi-1; now = time stamp of the search
    int turn = 0, idle = 0;          // whose turn it is to move, and how many turns in a row moved nothing
    bool busy = false;               // begun, but not finished
    unsigned tick = 0;
    size_t head = 0;  // first open place of the queue
    int64_t paths = 0;
    std::vector<int> queue, orphans;
  };
  int n;
  std::vector<int> out, in, arriving;  // relations that leave node i: out[i] .. out[i + 1] - 1; relations that arrive:
                                       // arriving[in[i]] .. arriving[in[i + 1] - 1]
  std::vector<Node> node;
  std::vector<int> attached, following;  // relations added after the solve, as lists: attached[i] = the first arc of node
                                         // i, following[c - 2 * first_attached] = the arc after arc c of the same node
  int first_attached = 0;
  std::vector<int> uneasy;               // nodes at which the forces may not balance
  std::vector<int8_t> shift;             // how far settle() has moved every node; 0 between two calls
  struct Search {                        // what settle() keeps when it pauses
    bool on = false, round = false;      // it has begun; its two trees stand
    std::vector<int> moved, seen, queue[2], orphans;
    size_t head[2] = {0, 0}, work[2] = {0, 0};
    int now = 0;
    int64_t left = 0, sent = 0;
    Settled out;
  } search;
  struct Step {  // what back() needs to know about one change, from the first attach() or detach() until settle() is ready
    int64_t name = 0;
    size_t first = 0;                            // the relations from here on came with it
    std::deque<std::pair<int, int>> force;       // a relation, and its force before
    std::vector<std::pair<int, int>> moved;      // a node, and how far it has moved
    std::vector<std::pair<int, Relation>> gone;  // relations that were taken away
    size_t size() const { return force.size() + moved.size(); }
  };
  std::deque<Step> steps;
  enum { CALM, WRITING, LOST } change = CALM;  // no change is being made; the last step is one; it is too large to remember
  std::vector<uint64_t> noted;                 // one bit per relation: its force is in the last step
  size_t notes = 0, before = 0;                // size of all steps; the relations up to here are older than the last step
  int64_t names = 0;
  std::atomic<bool> pause{false};  // everybody stops at the next safe place, so that the state can be saved
  double saved = 0;                // time of the last checkpoint

  // Arc c = 2 * relation + side; side 0 leaves a, side 1 leaves b. c ^ 1 is the same relation the other way.
  int to(int c) const { return c & 1 ? relations[c >> 1].a : relations[c >> 1].b; }
  // How much force the arc can still take before its cost gets another slope.
  int room(int c) const {
    const Relation& t = relations[c >> 1];
    if (t.r > WAITING / 2) return 0;
    return c & 1 ? t.force - (t.r > 0 ? t.hi : -(int)t.lo) : (t.r < 0 ? -(int)t.lo : (int)t.hi) - t.force;
  }
  static int64_t price(const Relation& t) { return t.r > 0 ? (int64_t)t.hi * t.r : -(int64_t)t.lo * t.r; }
  void push(int c, int f) { relations[c >> 1].force += c & 1 ? -f : f; }
  void send(int c, int f) {  // push() while a change is being made
    const size_t q = c >> 1;
    if (change == WRITING && q < before && !(noted[q >> 6] >> (q & 63) & 1)) {
      noted[q >> 6] |= 1ull << (q & 63);
      steps.back().force.push_back({(int)q, (int)relations[q].force});
      if (++notes > remember) make_room();
    }
    push(c, f);
  }
  void begin_change();
  void first_change();
  void make_room();
  void end_change();
  // f(arc) for all arcs that leave node i; f returns true to end the loop.
  template <class F>
  void arcs(int i, F&& f) const {
    for (int q = out[i]; q < out[i + 1]; q++)
      if (f(2 * q)) return;
    for (int p = in[i]; p < in[i + 1]; p++)
      if (f(2 * arriving[p] + 1)) return;
    if (!attached.empty())
      for (int c = attached[i]; c >= 0; c = following[c - 2 * first_attached])
        if (f(c)) return;
  }
  void activate(Block& w, int i) {
    if (!node[i].queued) {
      node[i].queued = true;
      w.queue.push_back(i);
    }
  }
  bool paused() {
    if (pause) return true;
    if (checkpoint.empty() || !(stop || omp_get_wtime() - saved > every)) return false;
    pause = true;
    return true;
  }
  void index();  // which relations leave and reach every node
  bool minimise(Block& w);
  bool grow(Block& w);
  void augment(Block& w, int bridge);
  void adopt(Block& w);
  bool rooted(Block& w, int j, int& d);
  bool move_side(Block& w, int8_t side);
  bool save(const std::string& file, int base, int level);
};

template <class Weight>
bool TensionT<Weight>::optimal() const {
  std::vector<int64_t> net(n, 0);
  for (auto& t : relations) {
    if (t.force > (t.r < 0 ? -(int)t.lo : (int)t.hi) || t.force < (t.r > 0 ? (int)t.hi : -(int)t.lo)) return false;
    net[t.b] += t.force;
    net[t.a] -= t.force;
  }
  for (int64_t v : net)
    if (v) return false;
  return true;
}

// Writes labels and forces. The file gets its name only when it is complete.
template <class Weight>
bool TensionT<Weight>::save(const std::string& file, int base, int level) {
  const std::string part = file + ".part";
  bool ok = false;
  if (FILE* f = fopen(part.c_str(), "wb")) {
    const int64_t m = relations.size(), head[5] = {0x544c434c, n, m, base, level}, STEP = 1 << 20;
    ok = fwrite(head, 8, 5, f) == 5 && fwrite(label.data(), 4, n, f) == (size_t)n;
    std::vector<int> forces;
    for (int64_t i = 0; ok && i < m; i += STEP) {
      forces.clear();
      for (int64_t j = i; j < std::min(m, i + STEP); j++) forces.push_back(relations[j].force);
      ok = fwrite(forces.data(), 4, forces.size(), f) == forces.size();
    }
    ok = !fclose(f) && ok;
    if (ok)
      ok = !rename(part.c_str(), file.c_str());
    else
      remove(part.c_str());
  }
  saved = omp_get_wtime();
  return ok;
}

template <class Weight>
void TensionT<Weight>::index() {
  auto by_a = [](const Relation& p, const Relation& q) { return p.a < q.a; };
  if (!std::is_sorted(relations.begin(), relations.end(), by_a))
    std::stable_sort(relations.begin(), relations.end(), by_a);
  const int64_t m = relations.size();
  out.assign(n + 1, 0);
  in.assign(n + 1, 0);
  arriving.resize(m);
  for (auto& t : relations) {
    out[t.a + 1]++;
    in[t.b + 1]++;
  }
  for (int i = 0; i < n; i++) {
    out[i + 1] += out[i];
    in[i + 1] += in[i];
  }
  {
    std::vector<int> next(in.begin(), in.end() - 1);
    for (int64_t i = 0; i < m; i++) arriving[next[relations[i].b]++] = i;
  }
}

template <class Weight>
bool TensionT<Weight>::solve(const std::vector<uint32_t>& code, int base, bool talk) {
  const double t0 = omp_get_wtime();
  index();
  const int64_t m = relations.size();
  node.assign(n, Node{0, NONE, 0, 0, FREE, false, false});
  moves = 0;
  paths = 0;
  pause = false;
  saved = t0;
  // block of node i at a level of the joins; level at which two nodes come into one block
  auto block_of = [&](int i, int level) { return code.empty() || level > 31 ? 0u : code[i] >> level; };
  auto meet = [&](int a, int b) {
    const uint32_t x = code.empty() ? 0 : code[a] ^ code[b];
    return x ? 32 - __builtin_clz(x) : 0;
  };
  std::vector<std::vector<int>> waiting(33);  // relations by the level at which both ends come into one block

  // ---- go on from a checkpoint if there is one of a problem of this size, or from the state of an earlier solve
  int done = base;
  bool resumed = false;
  auto go_on = [&](const std::string& file, const std::vector<int64_t>& unknown, bool any_base) {
    FILE* f = file.empty() ? nullptr : fopen(file.c_str(), "rb");
    if (!f) return;
    const int64_t known = m - (int64_t)unknown.size(), want[4] = {0x544c434c, n, known, base};
    int64_t head[5];
    std::vector<int> saved_label, saved_force;
    if (fread(head, 8, 5, f) == 5 && std::equal(want, want + (any_base ? 3 : 4), head)) {
      saved_label.resize(n);
      saved_force.resize(known);
      if (fread(saved_label.data(), 4, n, f) == (size_t)n && fread(saved_force.data(), 4, known, f) == (size_t)known) {
        resumed = true;
        done = head[4];
        size_t next = 0;
        for (int64_t i = 0, j = 0; i < m; i++) {
          Relation& t = relations[i];
          t.r += (saved_label[t.b] - saved_label[t.a]) - (label[t.b] - label[t.a]);
          const bool is_new = next < unknown.size() && unknown[next] == i;
          const int force = is_new ? 0 : saved_force[j++];
          next += is_new;
          t.force = t.r > 0 ? (int)t.hi : t.r < 0 ? -(int)t.lo : std::min((int)t.hi, std::max(-(int)t.lo, force));
        }
        label.swap(saved_label);
        if (talk) fprintf(stderr, "    going on from %s at level %d\n", file.c_str(), done);
      }
    }
    fclose(f);
  };
  go_on(checkpoint, {}, false);
  if (!resumed) go_on(start, added, true);
  if (!resumed && !added.empty()) go_on(start, {}, true);  // a state that knows them already
  if (!resumed && !start.empty()) fprintf(stderr, "%s does not fit these relations: solving from the beginning\n", start.c_str());

  // ---- first forces: a stretched relation pulls with its full slope; relations between two blocks are switched off
  for (int64_t i = 0; i < m; i++) {
    Relation& t = relations[i];
    const int l = meet(t.a, t.b);
    if (l <= done) {
      if (!resumed) t.force = t.r > 0 ? (int)t.hi : t.r < 0 ? -(int)t.lo : 0;
      node[t.b].excess += t.force;
      node[t.a].excess -= t.force;
    } else {
      waiting[l].push_back(i);
      t.force = 0;
      t.r = WAITING + (label[t.b] - label[t.a] - t.r);
    }
  }

  // All blocks of one level, side by side. Now and then everybody pauses and the state is saved. begin(b) prepares a
  // block. false = stopped from outside.
  auto run = [&](std::vector<Block>& blocks, int level, auto&& begin) {
    std::vector<char> state(blocks.size(), 0);  // 0 = not begun, 1 = begun, 2 = finished
    while (true) {
      int left = 0;
#pragma omp parallel for schedule(dynamic, 1) reduction(+ : left)
      for (size_t b = 0; b < blocks.size(); b++) {
        if (state[b] == 2) continue;
        if (!state[b]) {
          begin(b);
          state[b] = 1;
        }
        if (minimise(blocks[b]))
          state[b] = 2;
        else
          left++;
      }
      if (pause || (!checkpoint.empty() && (stop || (blocks.size() > 1 && omp_get_wtime() - saved > every)))) {
        save(checkpoint, base, level);
        pause = false;
        if (talk && left)
          fprintf(stderr, "    saved at level %d, %d of %zu blocks open: %.1fs\n", level, left, blocks.size(),
                  saved - t0);
      }
      if (stop && (left || blocks.size() > 1)) return false;
      if (!left) return true;
    }
  };

  // ---- small blocks first
  std::vector<Block> blocks;
  for (int i = 0; i < n; i++)
    if (!i || block_of(i, done) != block_of(i - 1, done)) {
      if (i) blocks.back().hi = i;
      blocks.emplace_back();
      blocks.back().lo = i;
    }
  if (n) blocks.back().hi = n;
  if (!run(blocks, done, [](size_t) {})) return false;
  if (talk) fprintf(stderr, "    %zu blocks: %.1fs\n", blocks.size(), omp_get_wtime() - t0);

  // ---- then join them two by two
  for (int level = done + 1; blocks.size() > 1; level++) {
    std::vector<Block> joined;
    std::vector<int> seam;  // first node of the second half, -1 = nothing to join
    for (auto& r : blocks) {
      if (!joined.empty() && block_of(joined.back().lo, level) == block_of(r.lo, level)) {
        seam.back() = r.lo;
        joined.back().hi = r.hi;
        joined.back().paths += r.paths;
        joined.back().moves = std::max(joined.back().moves, r.moves);
      } else {
        joined.emplace_back();
        joined.back().lo = r.lo;
        joined.back().hi = r.hi;
        joined.back().paths = r.paths;
        joined.back().moves = r.moves;
        seam.push_back(-1);
      }
    }
    auto& now_on = waiting[std::min(level, 32)];  // relations that this level switches on
    std::sort(now_on.begin(), now_on.end(),
              [&](int a, int b) { return block_of(relations[a].a, level) < block_of(relations[b].a, level); });
    const bool ok = run(joined, level, [&](size_t b) {
      if (seam[b] < 0) return;
      Block& w = joined[b];
      const int middle = seam[b];
      const uint32_t key = block_of(w.lo, level);
      const auto from = std::lower_bound(now_on.begin(), now_on.end(), key,
                                         [&](int i, uint32_t v) { return block_of(relations[i].a, level) < v; }),
                 end = std::upper_bound(from, now_on.end(), key,
                                        [&](uint32_t v, int i) { return v < block_of(relations[i].a, level); });
      // best shift of the second half as a whole: the cost is convex in it
      auto cost = [&](int o) {
        double c = 0;
        for (auto i = from; i != end; ++i) {
          const Relation& t = relations[*i];
          const int r = label[t.b] - label[t.a] - (t.r - WAITING) + (t.b >= middle ? o : -o);
          c += r > 0 ? (double)t.hi * r : (double)t.lo * -r;
        }
        return c;
      };
      int offset = 0;
      double best = cost(0);
      for (int dir : {1, -1})
        while (true) {
          const double c = cost(offset + dir);
          if (c >= best) break;
          best = c;
          offset += dir;
        }
      if (offset)
        for (int i = middle; i < w.hi; i++) label[i] += offset;
      for (auto i = from; i != end; ++i) {
        Relation& t = relations[*i];
        t.r = label[t.b] - label[t.a] - (t.r - WAITING);
        t.force = t.r > 0 ? (int)t.hi : t.r < 0 ? -(int)t.lo : 0;
        node[t.b].excess += t.force;
        node[t.a].excess -= t.force;
      }
    });
    if (!ok) return false;
    std::vector<int>().swap(now_on);
    blocks.swap(joined);
    if (talk) fprintf(stderr, "    joined to %zu: %.1fs\n", blocks.size(), omp_get_wtime() - t0);
  }
  if (!checkpoint.empty()) remove(checkpoint.c_str());
  moves = n ? blocks[0].moves : 0;
  paths = n ? blocks[0].paths : 0;
  std::vector<Node>().swap(node);
  return true;
}

// Minimum over the nodes of one block and the relations between them that are switched on.
// false = paused; call it again to go on.
template <class Weight>
bool TensionT<Weight>::minimise(Block& w) {
  if (!w.busy) {
    if (pause) return false;
    w.now = 0;
    w.queue.clear();
    w.head = 0;
    w.turn = w.idle = 0;
    w.busy = true;
    for (int i = w.lo; i < w.hi; i++) node[i] = Node{node[i].excess, NONE, 0, 0, FREE, false, false};
    for (int i = w.lo; i < w.hi; i++)
      if (node[i].excess) {
        node[i].tree = node[i].excess > 0 ? SOURCE : SINK;
        node[i].parent = ROOT;
        node[i].dist = 1;
        activate(w, i);
      }
  }
  // balance the forces, then move the source side down or the sink side up, in turns, until neither side has a node
  while (w.idle < 2) {
    if (!grow(w)) return false;
    if (move_side(w, w.turn & 1 ? SINK : SOURCE)) {
      w.idle = 0;
      w.moves++;
    } else
      w.idle++;
    w.turn++;
  }
  w.busy = false;
  std::vector<int>().swap(w.queue);
  std::vector<int>().swap(w.orphans);
  return true;
}

// All nodes that open force can still reach move by one: the source side down, the sink side up.
template <class Weight>
bool TensionT<Weight>::move_side(Block& w, int8_t side) {
  const int s = side == SOURCE ? -1 : 1;
  bool any = false;
  for (int i = w.lo; i < w.hi; i++)
    if (node[i].tree == side) {
      label[i] += s;
      any = true;
      bool open = false;
      arcs(i, [&](int c) {
        Relation& t = relations[c >> 1];
        if (t.r > WAITING / 2 || node[to(c)].tree == side) return false;
        t.r += c & 1 ? s : -s;
        if (room(side == SOURCE ? c : c ^ 1) > 0) open = true;
        return false;
      });
      if (open) activate(w, i);
    }
  return any;
}

// Grows both search trees from the queue; wherever they meet, a path of open force is found and used up.
// false = paused.
template <class Weight>
bool TensionT<Weight>::grow(Block& w) {
  while (w.head < w.queue.size()) {
    if ((++w.tick & 1023) == 0 && paused()) return false;
    if (w.head > 1u << 20 && w.head * 2 > w.queue.size()) {  // give back the used part of a long queue
      w.queue.erase(w.queue.begin(), w.queue.begin() + w.head);
      w.head = 0;
    }
    const int i = w.queue[w.head];
    Node& p = node[i];
    if (p.tree == FREE) {
      p.queued = false;
      w.head++;
      continue;
    }
    int bridge = NONE;  // arc from the source tree to the sink tree
    const bool source = p.tree == SOURCE;
    arcs(i, [&](int a) {
      if (room(source ? a : a ^ 1) <= 0) return false;
      const int j = to(a);
      Node& o = node[j];
      if (o.tree == FREE) {
        o.tree = p.tree;
        o.parent = a ^ 1;
        o.stamp = p.stamp;
        o.dist = p.dist + 1;
        activate(w, j);
      } else if (o.tree != p.tree) {
        bridge = source ? a : a ^ 1;
        return true;
      } else if (o.parent >= 0 && o.stamp <= p.stamp && o.dist > p.dist + 1) {  // a shorter way to the root
        o.parent = a ^ 1;
        o.stamp = p.stamp;
        o.dist = p.dist + 1;
      }
      return false;
    });
    w.now++;
    if (bridge == NONE) {
      p.queued = false;
      w.head++;
    } else {
      augment(w, bridge);
      adopt(w);
      w.paths++;
    }
  }
  w.queue.clear();
  w.head = 0;
  return true;
}

// Sends as much force as fits along root of the source tree -> bridge -> root of the sink tree.
template <class Weight>
void TensionT<Weight>::augment(Block& w, int bridge) {
  const int u = to(bridge ^ 1), v = to(bridge);
  int64_t f = room(bridge);
  int i;
  for (i = u; node[i].parent != ROOT; i = to(node[i].parent)) f = std::min<int64_t>(f, room(node[i].parent ^ 1));
  f = std::min(f, node[i].excess);
  for (i = v; node[i].parent != ROOT; i = to(node[i].parent)) f = std::min<int64_t>(f, room(node[i].parent));
  f = std::min(f, -node[i].excess);
  push(bridge, f);
  auto orphan = [&](int j) {
    node[j].parent = ORPHAN;
    w.orphans.push_back(j);
  };
  for (i = u; node[i].parent != ROOT;) {
    const int a = node[i].parent;
    push(a ^ 1, f);
    const int next = to(a);
    if (!room(a ^ 1)) orphan(i);
    i = next;
  }
  node[i].excess -= f;
  if (!node[i].excess) orphan(i);
  for (i = v; node[i].parent != ROOT;) {
    const int a = node[i].parent;
    push(a, f);
    const int next = to(a);
    if (!room(a)) orphan(i);
    i = next;
  }
  node[i].excess += f;
  if (!node[i].excess) orphan(i);
}

// Does node j still hang from a root? d = its distance; the answer is kept under the current time stamp.
template <class Weight>
bool TensionT<Weight>::rooted(Block& w, int j, int& d) {
  int i = j, c = 0;
  while (true) {
    Node& p = node[i];
    if (p.stamp == w.now) {
      c += p.dist;
      break;
    }
    c++;
    if (p.parent == ROOT) {
      p.stamp = w.now;
      p.dist = 1;
      break;
    }
    if (p.parent < 0) return false;
    i = to(p.parent);
  }
  d = c;
  for (i = j; node[i].stamp != w.now; i = to(node[i].parent)) {
    node[i].stamp = w.now;
    node[i].dist = c--;
  }
  return true;
}

// Nodes that lost their parent get the best new one in their own tree, or become free.
template <class Weight>
void TensionT<Weight>::adopt(Block& w) {
  for (size_t h = 0; h < w.orphans.size(); h++) {
    const int i = w.orphans[h];
    const int8_t mine = node[i].tree;
    int best = NONE, best_dist = 1 << 30;
    arcs(i, [&](int a) {
      if (room(mine == SOURCE ? a ^ 1 : a) <= 0) return false;
      const int j = to(a);
      if (node[j].tree != mine || node[j].parent == NONE || node[j].parent == ORPHAN) return false;
      int d;
      if (rooted(w, j, d) && d < best_dist) {
        best_dist = d;
        best = a;
      }
      return false;
    });
    if (best != NONE) {
      node[i].parent = best;
      node[i].stamp = w.now;
      node[i].dist = best_dist + 1;
      continue;
    }
    // Look at the neighbours of both trees: a move may have opened an arc that the other tree has not seen.
    arcs(i, [&](int a) {
      const int j = to(a);
      if (j < w.lo || j >= w.hi) return false;
      Node& o = node[j];
      if (o.tree == FREE) return false;
      if (room(o.tree == SOURCE ? a ^ 1 : a) > 0) activate(w, j);
      if (o.tree == mine && o.parent >= 0 && to(o.parent) == i) {
        o.parent = ORPHAN;
        w.orphans.push_back(j);
      }
      return false;
    });
    Node& p = node[i];
    p.tree = FREE;
    p.parent = NONE;
    p.stamp = p.dist = 0;
  }
  w.orphans.clear();
}

// ==== Changes after the solve
template <class Weight>
void TensionT<Weight>::begin_change() {
  if (change != CALM || !remember) return;
  steps.emplace_back();
  steps.back().name = ++names;
  steps.back().first = before = relations.size();
  noted.resize(relations.size() / 64 + 1, 0);
  change = WRITING;
}

// Forgets the oldest changes. One that is too large by itself cannot be taken back in this way, and neither can those before.
template <class Weight>
void TensionT<Weight>::make_room() {
  while (steps.size() > 1 && notes > remember) {
    notes -= steps.front().size();
    steps.pop_front();
  }
  if (notes > remember) {
    forget();
    change = LOST;
  }
}

template <class Weight>
void TensionT<Weight>::forget() {
  if (change == WRITING) {
    for (auto& [q, force] : steps.back().force) noted[q >> 6] &= ~(1ull << (q & 63));
    change = LOST;
  }
  steps.clear();
  notes = 0;
}

template <class Weight>
void TensionT<Weight>::end_change() {
  if (change == WRITING)
    for (auto& [q, force] : steps.back().force) noted[q >> 6] &= ~(1ull << (q & 63));
  change = CALM;
}

template <class Weight>
typename TensionT<Weight>::Settled TensionT<Weight>::back() {
  Settled out;
  if (steps.empty()) return out;
  if (search.on) drop();
  end_change();
  Step& s = steps.back();
  for (auto& [i, by] : s.moved) {
    label[i] -= by;
    if (!shift[i]) out.changed.push_back(i);
    shift[i] -= by;
    arcs(i, [&, by = by](int c) {
      Relation& t = relations[c >> 1];
      const int64_t cost = price(t);
      const bool torn = t.r;
      t.r += c & 1 ? -by : by;
      if (c >> 1 < first_attached) {
        out.cost += price(t) - cost;
        if (t.lo == t.hi) out.torn += (int64_t)t.lo * ((t.r != 0) - torn);
      }
      return false;
    });
  }
  size_t many = 0;  // a node can be there twice, and be where it was
  for (int i : out.changed)
    if (shift[i]) {
      shift[i] = 0;
      out.changed[many++] = i;
    }
  out.changed.resize(many);
  for (size_t k = s.gone.size(); k-- > 0;) {
    const Relation& old = s.gone[k].second;
    Relation& t = relations[s.gone[k].first];
    t.force = old.force;
    t.lo = old.lo;
    t.hi = old.hi;
  }
  for (auto& [q, force] : s.force) relations[q].force = force;
  for (int i : uneasy) node[i].excess = 0;
  uneasy.clear();
  while (relations.size() > s.first) {
    const int q = relations.size() - 1;
    attached[relations[q].b] = following[2 * (q - first_attached) + 1];
    attached[relations[q].a] = following[2 * (q - first_attached)];
    following.resize(following.size() - 2);
    relations.pop_back();
  }
  notes -= s.size();
  steps.pop_back();
  return out;
}

template <class Weight>
void TensionT<Weight>::first_change() {
  if (!attached.empty()) return;
  attached.assign(n, NONE);
  first_attached = relations.size();
  node.assign(n, Node{0, NONE, 0, 0, FREE, false, false});
  shift.assign(n, 0);
}

template <class Weight>
int TensionT<Weight>::attach(int a, int b, int d, int64_t weight) {
  begin_change();
  first_change();
  const int q = relations.size();
  if (relations.size() == relations.capacity())  // not twice the memory, as push_back() would have it
    relations.reserve(relations.size() + std::max<size_t>(1 << 16, relations.size() / 16));
  relations.push_back(relation(a, b, d, weight, weight));
  following.push_back(attached[a]);
  attached[a] = 2 * q;
  following.push_back(attached[b]);
  attached[b] = 2 * q + 1;
  Relation& t = relations[q];
  t.force = t.r > 0 ? (int)t.hi : t.r < 0 ? -(int)t.lo : 0;
  node[b].excess += t.force;
  node[a].excess -= t.force;
  uneasy.push_back(a);
  uneasy.push_back(b);
  return q;
}

template <class Weight>
void TensionT<Weight>::detach(int q) {
  begin_change();
  first_change();
  Relation& t = relations[q];
  if (change == WRITING) steps.back().gone.push_back({q, t});
  node[t.b].excess -= t.force;
  node[t.a].excess += t.force;
  t.force = t.lo = t.hi = 0;
  uneasy.push_back(t.a);
  uneasy.push_back(t.b);
}

// Both search trees grow side by side, always the one that has looked at fewer nodes. When one of them cannot grow any
// more and still has force to spend, its nodes move by one: that lowers the cost, whatever the other tree would still
// find. So only the smaller side of a cut is ever visited in full.
template <class Weight>
typename TensionT<Weight>::Settled TensionT<Weight>::settle(int64_t most, int64_t pause) {
  if (!search.on) {
    search = Search();
    search.on = true;
    std::sort(uneasy.begin(), uneasy.end());
    uneasy.erase(std::unique(uneasy.begin(), uneasy.end()), uneasy.end());
  }
  Settled& out_ = search.out;
  std::vector<int>&moved = search.moved, &seen = search.seen, &orphans = search.orphans;
  std::vector<int>(&queue)[2] = search.queue;
  size_t(&head)[2] = search.head, (&work)[2] = search.work;
  int& now = search.now;
  int64_t &left = search.left, &sent = search.sent, looked = 0;
  auto side_of = [](int8_t tree) { return tree == SOURCE ? 0 : 1; };
  auto open = [&](int i) {
    if (!node[i].queued) {
      node[i].queued = true;
      queue[side_of(node[i].tree)].push_back(i);
    }
  };
  auto next = [&](int s) {  // gives back the used part of a long queue, so that a long search does not need more and more memory
    if (++head[s] > 1u << 16 && head[s] * 2 > queue[s].size()) {
      queue[s].erase(queue[s].begin(), queue[s].begin() + head[s]);
      head[s] = 0;
    }
  };
  auto note = [&](int i) {  // a node that is cut off is often found again
    out_.visited++;
    if (!node[i].found) {
      node[i].found = true;
      seen.push_back(i);
    }
  };
  auto rooted_ = [&](int j, int& d) {
    int i = j, c = 0;
    while (true) {
      Node& p = node[i];
      if (p.stamp == now) {
        c += p.dist;
        break;
      }
      c++;
      if (p.parent == ROOT) {
        p.stamp = now;
        p.dist = 1;
        break;
      }
      if (p.parent < 0) return false;
      i = to(p.parent);
    }
    d = c;
    for (i = j; node[i].stamp != now; i = to(node[i].parent)) {
      node[i].stamp = now;
      node[i].dist = c--;
    }
    return true;
  };
  auto adopt_ = [&]() {
    for (size_t h = 0; h < orphans.size(); h++) {
      const int i = orphans[h];
      const int8_t mine = node[i].tree;
      int best = NONE, best_dist = 1 << 30;
      arcs(i, [&](int a) {
        if (room(mine == SOURCE ? a ^ 1 : a) <= 0) return false;
        const int j = to(a);
        if (node[j].tree != mine || node[j].parent == NONE || node[j].parent == ORPHAN) return false;
        int d;
        if (rooted_(j, d) && d < best_dist) {
          best_dist = d;
          best = a;
        }
        return false;
      });
      if (best != NONE) {
        node[i].parent = best;
        node[i].stamp = now;
        node[i].dist = best_dist + 1;
        continue;
      }
      arcs(i, [&](int a) {
        const int j = to(a);
        Node& o = node[j];
        if (o.tree == FREE) return false;
        if (room(o.tree == SOURCE ? a ^ 1 : a) > 0) open(j);
        if (o.tree == mine && o.parent >= 0 && to(o.parent) == i) {
          o.parent = ORPHAN;
          orphans.push_back(j);
        }
        return false;
      });
      node[i].tree = FREE;
      node[i].parent = NONE;
      node[i].stamp = node[i].dist = 0;
    }
    orphans.clear();
  };
  while (true) {
    if (!search.round) {  // both trees begin at the nodes that are out of balance
      seen.clear();
      now = 0;
      for (int s : {0, 1}) {
        queue[s].clear();
        head[s] = work[s] = 0;
      }
      left = 0;
      for (int i : uneasy)
        if (node[i].excess) {
          node[i].tree = node[i].excess > 0 ? SOURCE : SINK;
          node[i].parent = ROOT;
          node[i].dist = 1;
          note(i);
          open(i);
          left += std::max<int64_t>(0, node[i].excess);
        }
      if (!left) break;
      search.round = true;
    }
    int closed = -1;
    while (left > 0) {
      if (pause && looked > pause) {
        Settled part;
        part.paused = true;
        return part;
      }
      const int s = work[0] <= work[1] ? 0 : 1;
      if (head[s] == queue[s].size()) {  // nothing more to find on this side
        closed = s;
        break;
      }
      const int i = queue[s][head[s]];
      Node& p = node[i];
      if (p.tree == FREE || side_of(p.tree) != s) {  // it was cut off, and perhaps found by the other side
        if (p.tree == FREE) p.queued = false;
        next(s);
        continue;
      }
      int bridge = NONE;
      const bool source = p.tree == SOURCE;
      arcs(i, [&](int a) {
        work[s]++, looked++;
        if (room(source ? a : a ^ 1) <= 0) return false;
        const int j = to(a);
        Node& o = node[j];
        if (o.tree == FREE) {
          o.tree = p.tree;
          o.parent = a ^ 1;
          o.stamp = p.stamp;
          o.dist = p.dist + 1;
          o.queued = false;
          note(j);
          open(j);
        } else if (o.tree != p.tree) {
          bridge = source ? a : a ^ 1;
          return true;
        } else if (o.parent >= 0 && o.stamp <= p.stamp && o.dist > p.dist + 1) {
          o.parent = a ^ 1;
          o.stamp = p.stamp;
          o.dist = p.dist + 1;
        }
        return false;
      });
      now++;
      if (bridge == NONE) {
        p.queued = false;
        next(s);
        continue;
      }
      // send as much force as fits from the root of the source tree over the bridge to the root of the sink tree
      const int u = to(bridge ^ 1), v = to(bridge);
      int64_t f = room(bridge);
      int k;
      for (k = u; node[k].parent != ROOT; k = to(node[k].parent)) f = std::min<int64_t>(f, room(node[k].parent ^ 1));
      f = std::min(f, node[k].excess);
      for (k = v; node[k].parent != ROOT; k = to(node[k].parent)) f = std::min<int64_t>(f, room(node[k].parent));
      f = std::min(f, -node[k].excess);
      send(bridge, f);
      auto orphan = [&](int j) {
        node[j].parent = ORPHAN;
        orphans.push_back(j);
      };
      for (k = u; node[k].parent != ROOT;) {
        const int a = node[k].parent;
        send(a ^ 1, f);
        const int next = to(a);
        if (!room(a ^ 1)) orphan(k);
        k = next;
      }
      node[k].excess -= f;
      if (!node[k].excess) orphan(k);
      for (k = v; node[k].parent != ROOT;) {
        const int a = node[k].parent;
        send(a, f);
        const int next = to(a);
        if (!room(a)) orphan(k);
        k = next;
      }
      node[k].excess += f;
      if (!node[k].excess) orphan(k);
      left -= f;
      out_.paths++;
      if (!out_.moves) sent += f;  // before the first move all of it is sent against the change
      adopt_();
      if (most && sent > most) {
        out_.stopped = true;
        break;
      }
    }
    search.round = false;
    if (closed >= 0) {
      const int8_t side = closed == 0 ? SOURCE : SINK;
      const int s = side == SOURCE ? -1 : 1;
      std::sort(seen.begin(), seen.end());
      for (int i : seen)
        if (node[i].tree == side) {
          if (!shift[i]) moved.push_back(i);
          shift[i] += s;
          label[i] += s;
          arcs(i, [&](int c) {
            if (node[to(c)].tree != side) {
              Relation& t = relations[c >> 1];
              const int64_t before = price(t);
              t.r += c & 1 ? s : -s;
              if (c >> 1 < first_attached) out_.cost += price(t) - before;
            }
            return false;
          });
        }
      out_.moves++;
    }
    for (int i : seen) node[i] = Node{node[i].excess, NONE, 0, 0, FREE, false, false};
    if (closed < 0 || out_.stopped) break;
  }
  if (!out_.stopped) uneasy.clear();
  // Only differences of labels count. If more than half of all nodes have moved together, they are put back and the
  // others move the other way.
  std::vector<int> how(256, 0);
  size_t many = 0;
  for (int i : moved)
    if (shift[i] && !node[i].queued) {
      node[i].queued = true;  // counted
      moved[many++] = i;
      how[128 + shift[i]]++;
    }
  moved.resize(many);
  for (int i : moved) node[i].queued = false;
  for (int i : moved)
    arcs(i, [&](int c) {
      const Relation& t = relations[c >> 1];
      const int j = to(c), more = c & 1 ? shift[i] - shift[j] : shift[j] - shift[i];  // how the difference has grown
      if (c >> 1 < first_attached && t.lo == t.hi && !((c & 1) && shift[j]))  // once, if both ends have moved
        out_.torn += (int64_t)t.lo * ((t.r != 0) - (t.r != more));
      return false;
    });
  const int usual = std::max_element(how.begin(), how.end()) - how.begin();
  if (how[usual] > n / 2) {
    for (int i = 0; i < n; i++) {
      label[i] -= usual - 128;
      if (shift[i] != usual - 128) out_.changed.push_back(i);
    }
  } else {
    out_.changed = moved;
  }
  if (change == WRITING) {
    Step& s = steps.back();
    const int all = how[usual] > n / 2 ? usual - 128 : 0;
    for (int i : out_.changed) s.moved.push_back({i, shift[i] - all});
    notes += out_.changed.size();
    make_room();
  }
  if (!out_.stopped) end_change();
  for (int i : moved) shift[i] = 0;
  const Settled done = std::move(out_);
  search = Search();
  return done;
}

template <class Weight>
void TensionT<Weight>::drop() {
  if (search.round)
    for (int i : search.seen) node[i] = Node{node[i].excess, NONE, 0, 0, FREE, false, false};
  for (int i : search.moved)
    if (shift[i]) {
      if (change == WRITING) {
        steps.back().moved.push_back({i, shift[i]});
        notes++;
      }
      shift[i] = 0;
    }
  if (change == WRITING) make_room();
  search = Search();
}

typedef TensionT<uint16_t> Tension;

}  // namespace tl
