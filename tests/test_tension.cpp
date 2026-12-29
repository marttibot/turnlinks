// test_tension: compares the solver of src/tl_tension.h with exhaustive search on small random problems, and checks
// that it can be stopped and continued, and that a long search holds little memory.  Part of TurnLinks. MIT licence.
//
// usage: test_tension [problems 5000] [seed 1]        exit code 1 if a check fails
//
// Every small problem has 2 to 6 nodes, up to 12 relations with random slopes, a random first guess and random blocks.
// The search tries all labels up to reach = (nodes - 1) x (largest |d|) with node 0 fixed at 0. That is enough: the
// cost has a minimum at which relations with r = 0 connect all nodes that are connected at all, and separate groups can
// be shifted freely.
#include <unistd.h>

#include <array>
#include <chrono>
#include <cmath>
#include <cstdlib>
#include <random>
#include <thread>

#include "../src/tl_tension.h"

// How much memory the program holds, and the most that it held: for little_memory()
static std::atomic<size_t> held{0}, highest{0};
void* operator new(size_t bytes) {
  size_t* p = (size_t*)malloc(bytes + 16);
  if (!p) abort();
  *p = bytes;
  const size_t now = held += bytes;
  if (now > highest) highest = now;
  return p + 16 / sizeof(size_t);
}
void operator delete(void* p) noexcept {
  if (!p) return;
  size_t* q = (size_t*)p - 16 / sizeof(size_t);
  held -= *q;
  free(q);
}
void operator delete(void* p, size_t) noexcept { operator delete(p); }

typedef std::array<int, 5> Row;  // a, b, d, lo, hi

static long cost(const std::vector<Row>& rows, const std::vector<int>& label) {
  long sum = 0;
  for (auto& [a, b, d, lo, hi] : rows) {
    const int r = label[b] - label[a] - d;
    sum += r > 0 ? hi * r : -lo * r;
  }
  return sum;
}

static long exhaustive(const std::vector<Row>& rows, int nodes, int reach) {
  std::vector<int> label(nodes, -reach);
  label[0] = 0;
  long best = 1 << 30;
  while (true) {
    best = std::min(best, cost(rows, label));
    int i = 1;  // count up like the digits of a number
    while (i < nodes && label[i] == reach) label[i++] = -reach;
    if (i == nodes) return best;
    label[i]++;
  }
}

// One larger problem (nodes on a grid, blocks along a space-filling curve) is solved in one go, and again with stops:
// after some milliseconds the solver saves its state and leaves, and a new one goes on from the file.
static bool stop_and_continue(unsigned seed) {
  const int side = 32, layers = 16;
  std::mt19937 random(seed);
  std::vector<std::array<int, 4>> place;  // code, x, y, z
  for (int z = 0; z < layers; z++)
    for (int y = 0; y < side; y++)
      for (int x = 0; x < side; x++) {
        int c = 0;
        for (int b = 0; b < 6; b++)
          c |= (x >> b & 1) << 3 * b | (y >> b & 1) << (3 * b + 1) | (z >> b & 1) << (3 * b + 2);
        place.push_back({c, x, y, z});
      }
  std::sort(place.begin(), place.end());
  const int nodes = place.size();
  std::vector<int> node_at(nodes);
  std::vector<uint32_t> code(nodes);
  for (int i = 0; i < nodes; i++) {
    node_at[(place[i][3] * side + place[i][2]) * side + place[i][1]] = i;
    code[i] = place[i][0];
  }
  tl::Tension problem(nodes);
  for (int i = 0; i < nodes; i++)
    for (int axis = 1; axis <= 3; axis++) {
      auto q = place[i];
      if (++q[axis] >= (axis == 3 ? layers : side)) continue;
      problem.add(i, node_at[(q[3] * side + q[2]) * side + q[1]], (int)(random() % 5) - 2, random() % 900,
                  random() % 900);
    }
  tl::Tension whole(nodes);
  whole.relations = problem.relations;
  whole.solve(code, 3);

  const std::string file = "test_tension." + std::to_string(getpid()) + ".checkpoint";
  int stops = 0;
  for (double wait = 5e-3;; wait *= 1.5) {
    tl::Tension solver(nodes);
    solver.relations = problem.relations;
    solver.checkpoint = file;
    std::thread clock([&] {
      std::this_thread::sleep_for(std::chrono::duration<double>(wait));
      solver.stop = true;
    });
    const bool finished = solver.solve(code, 3);
    clock.join();
    if (!finished) {
      stops++;
      continue;
    }
    const bool ok = whole.optimal() && solver.optimal() && whole.energy() == solver.energy() && stops > 0;
    printf("%d nodes: cost %.0f in one go, %.0f with %d stops: %s\n", nodes, whole.energy(), solver.energy(), stops,
           ok ? "both proven" : "FAILED");
    return ok;
  }
}

// The same with relations that come later, as the marks of people do: the state of the first solve is kept, some relations are
// added, a few costs change, and a new solver goes on from that state. It must reach the minimum of the new problem.
static bool added_later(unsigned seed) {
  const int nodes = 4096;
  std::mt19937 random(seed);
  std::vector<uint32_t> code(nodes);
  for (int i = 0; i < nodes; i++) code[i] = i;
  tl::Tension first(nodes);
  for (int i = 0; i < nodes; i++)
    for (int step : {1, 16, 256})
      if (i + step < nodes) first.add(i, i + step, (int)(random() % 3) - 1, random() % 900, random() % 900);
  tl::Tension second(nodes);
  for (size_t i = 0, k = 0; i < (size_t)nodes; i++) {  // relations stay sorted by their first node
    for (; k < first.relations.size() && first.relations[k].a == (int)i; k++) {
      auto e = first.relations[k];
      if (random() % 50 == 0) e.lo = random() % 900, e.hi = random() % 900;
      second.relations.push_back(e);
    }
    if (random() % 20 == 0) {
      second.added.push_back(second.relations.size());
      second.add(i, (i + 1 + random() % (nodes - 1)) % nodes, (int)(random() % 9) - 4, 3000, 3000);
    }
  }
  tl::Tension fresh(nodes), third(nodes);
  fresh.relations = third.relations = second.relations;
  fresh.solve(code, 3);
  first.solve(code, 3);
  second.start = third.start = "test_tension." + std::to_string(getpid()) + ".state";
  bool ok = first.keep(second.start);
  second.solve(code, 3);
  ok = ok && fresh.optimal() && second.optimal() && fresh.energy() == second.energy() && second.paths < fresh.paths;
  third.added = second.added;  // now from a state that has these relations already: nothing is left to do
  ok = ok && second.keep(third.start);
  third.solve(code, 3);
  remove(third.start.c_str());
  ok = ok && third.optimal() && third.paths == 0 && third.label == second.label;
  printf("%zu relations added later: cost %.0f from the beginning (%ld paths), %.0f from the state before (%ld paths): %s\n",
         second.added.size(), fresh.energy(), (long)fresh.paths, second.energy(), (long)second.paths, ok ? "both proven" : "FAILED");
  return ok;
}

// Changes after the solve: relations are added and taken away in small groups. After every group the cost must be that of
// a solve from the beginning.
static bool settled(unsigned seed) {
  const int nodes = 3000;
  std::mt19937 random(seed);
  tl::Tension live(nodes);
  for (int i = 0; i < nodes; i++)
    for (int step : {1, 15, 225})
      if (i + step < nodes) {
        const int lo = 1 + random() % 900;
        live.add(i, i + step, (int)(random() % 3) - 1, lo, random() % 2 ? lo : 1 + random() % 900);
      }
  live.solve();
  const size_t first = live.relations.size();
  auto torn = [&]() {  // weight of the first relations with one slope that are not kept
    long sum = 0;
    for (size_t k = 0; k < first; k++) sum += live.relations[k].lo == live.relations[k].hi && live.relations[k].r ? live.relations[k].lo : 0;
    return sum;
  };
  auto price = [&]() {  // what all of the first relations cost
    long sum = 0;
    for (size_t k = 0; k < first; k++) sum += live.relations[k].r > 0 ? (long)live.relations[k].hi * live.relations[k].r : -(long)live.relations[k].lo * live.relations[k].r;
    return sum;
  };
  std::vector<int> places;
  long visited = 0, moved = 0;
  int wrong = 0, stopped = 0, pauses = 0, dropped = 0;
  const int groups = 60;
  for (int g = 0; g < groups; g++) {
    // a change that may cost only so much: if it is given up and taken away, the problem is as good as before
    const double good = live.energy();
    const int c = random() % nodes, d = (c + 1 + random() % 40) % nodes, apart = (int)(random() % 9) - 4, heavy = 1 + random() % 9000;
    const int most = 1 + random() % 4000;
    int trial = live.attach(c, d, apart, heavy);
    const auto part = live.settle(most);
    stopped += part.stopped;
    if (part.stopped) {
      live.detach(trial);
      live.settle();
      wrong += !live.optimal() || live.energy() != good;
      trial = live.attach(c, d, apart, heavy);  // and with all the time it needs, it does cost more than that
      live.settle();
      wrong += live.energy() - good <= most;
    }
    wrong += !live.optimal();
    live.detach(trial);
    live.settle();
    wrong += !live.optimal() || live.energy() != good;
    trial = live.attach(c, d, apart, heavy);  // and once more, but the search is broken off in the middle
    for (int k = random() % 6; k >= 0 && live.settle(0, 1 + random() % 300).paused; k--) dropped += !k;
    live.drop();
    live.detach(trial);
    live.settle();
    wrong += !live.optimal() || live.energy() != good;
    if (g % 3 == 2 && !places.empty()) {  // some of the older ones go again
      for (int k = 0; k < 2 && !places.empty(); k++) {
        live.detach(places.back());
        places.pop_back();
      }
    } else {
      const int a = random() % nodes;
      for (int k = 0; k < 3; k++) {
        const int b = (a + 1 + random() % 40) % nodes;
        if (b != a) places.push_back(live.attach(a, b, (int)(random() % 7) - 3, 1 + random() % 9000));
      }
    }
    const std::vector<int> old = live.label;
    const long before = torn(), cheap = price();
    auto s = live.settle(0, g % 2 ? 1 + random() % 300 : 0);  // every second time in small pieces
    while (s.paused) s = live.settle(0, 1 + random() % 300), pauses++;
    wrong += s.torn != torn() - before;
    wrong += s.cost != price() - cheap;
    visited += s.visited;
    moved += s.changed.size();
    std::vector<char> told(nodes, 0);  // says exactly which labels are new, and never more than half of them
    for (int i : s.changed) told[i] = 1;
    for (int i = 0; i < nodes; i++) wrong += told[i] != (live.label[i] != old[i]);
    wrong += (int)s.changed.size() > nodes / 2 + nodes / 4;
    tl::Tension fresh(nodes);
    for (auto e : live.relations) fresh.add(e.a, e.b, live.label[e.b] - live.label[e.a] - e.r, e.lo, e.hi);
    fresh.solve();
    wrong += !live.optimal() || !fresh.optimal() || live.energy() != fresh.energy();
  }
  printf("%d groups of changes after the solve: %d settled as from the beginning, %.0f nodes visited and %.0f moved on average, with %d pauses; "
         "%d of %d others given up, %d broken off\n",
         groups, groups - wrong, 1.0 * visited / groups, 1.0 * moved / groups, pauses, stopped, groups, dropped);
  return !wrong;
}

// The way back without a search: a pile of changes, some of them with older relations taken away, some broken off or given up in
// the middle. Then one after the other is taken back, and every state must be the same as before, to the last force.
static bool taken_back(unsigned seed, size_t remember) {
  const int nodes = 3000;
  std::mt19937 random(seed);
  tl::Tension live(nodes);
  for (int i = 0; i < nodes; i++)
    for (int step : {1, 15, 225})
      if (i + step < nodes) {
        const int lo = 1 + random() % 900;
        live.add(i, i + step, (int)(random() % 3) - 1, lo, random() % 2 ? lo : 1 + random() % 900);
      }
  live.solve();
  live.remember = remember;
  const size_t first = live.relations.size();
  struct State {
    std::vector<int> label;
    std::vector<tl::Tension::Relation> relations;
    int64_t name;
  };
  auto now = [&]() { return State{live.label, live.relations, live.last()}; };
  auto same = [&](const State& s) {
    bool ok = s.label == live.label && s.relations.size() == live.relations.size() && live.optimal();
    for (size_t k = 0; ok && k < s.relations.size(); k++) {
      const auto &p = s.relations[k], &q = live.relations[k];
      ok = p.a == q.a && p.b == q.b && p.force == q.force && p.lo == q.lo && p.hi == q.hi && p.r == q.r;
    }
    return ok;
  };
  auto cost = [&]() {
    long sum = 0;
    for (size_t k = 0; k < first; k++) {
      const auto& t = live.relations[k];
      sum += t.r > 0 ? (long)t.hi * t.r : -(long)t.lo * t.r;
    }
    return sum;
  };
  std::vector<State> pile{now()};
  int wrong = 0, back = 0, middle = 0, forgotten = 0;
  for (int g = 0; g < 200; g++) {
    if (random() % 3 == 0 && live.last()) {  // the last change is taken back
      const std::vector<int> old = live.label;
      const long dear = cost();
      const auto s = live.back();
      pile.pop_back();
      wrong += pile.empty() || !same(pile.back()) || s.cost != cost() - dear;
      std::vector<char> told(nodes, 0);
      for (int i : s.changed) told[i] = 1;
      for (int i = 0; i < nodes; i++) wrong += told[i] != (old[i] != live.label[i]);
      back++;
      continue;
    }
    const int a = random() % nodes;
    if (random() % 4 == 0 && live.relations.size() > first) live.detach(first + random() % (live.relations.size() - first));
    for (int k = 0; k < 4; k++) live.attach(a, (a + 1 + random() % 40) % nodes, (int)(random() % 9) - 4, 1 + random() % 9000);
    const int how = random() % 4;
    auto s = live.settle(how == 1 ? 1 + random() % 3000 : 0, how == 2 ? 1 + random() % 300 : 0);
    if (how == 2)
      for (int k = random() % 6; k > 0 && s.paused; k--) s = live.settle(0, 1 + random() % 300);
    if (s.paused || s.stopped) {  // in the middle of a search, or it has become too expensive
      if (live.last()) {
        live.back();
        wrong += !same(pile.back());
        middle++;
        continue;
      }
      if (s.paused) live.drop();
      while (live.settle(0, 1000).paused);
    }
    wrong += !live.optimal();
    pile.push_back(now());
    forgotten += !live.last();
    wrong += live.last() && pile.size() > 1 && live.last() == pile[pile.size() - 2].name;
  }
  while (live.last()) {
    live.back();
    pile.pop_back();
    wrong += pile.empty() || !same(pile.back());
    back++;
  }
  printf("%d changes taken back without a search, %d of them in the middle, %d too large to remember: %s\n", back + middle, middle, forgotten,
         wrong ? "FAILED" : "every state as before");
  return !wrong && back + middle > (remember > 1000000 ? 100 : 5) && (remember > 1000000 ? pile.size() == 1 && !forgotten : forgotten > 0);
}

// A long search, as after a mark that wants one sheet against the next one far away: nodes are cut off and found again many times.
// It must not hold more and more memory for that, because a page in a browser never gives back what its solver has once taken. With
// queues that only grew it was 387 bytes for every node.
static bool little_memory(unsigned seed) {
  const int side = 80, layers = 12, nodes = side * side * layers;
  std::mt19937 random(seed);
  tl::Tension live(nodes);
  for (int i = 0; i < nodes; i++)
    for (int step : {1, side, side * side})
      if (i + step < nodes) {
        const int d = (int)(random() % 3) - 1, lo = 1 + random() % 900, hi = random() % 2 ? lo : 1 + random() % 900;
        live.add(i, i + step, d, lo, hi);
      }
  live.solve();
  live.remember = 4000000;
  live.attach(0, 1, live.label[1] - live.label[0], 1);  // the first change makes the lists that every change needs
  live.settle();
  const size_t before = held;
  highest = before;
  for (int k = 0; k < 49; k++) {
    const int a = (layers / 2 * side + side / 4 + k / 7) * side + side / 4 + k % 7, b = a + 30 * side + 30;
    live.attach(a, b, live.label[b] - live.label[a] + 1, 20000);
  }
  const auto s = live.settle();
  const double each = 1.0 * (highest - before) / nodes, found = 1.0 * s.visited / nodes;
  const bool ok = live.optimal() && found > 10 && each < 60;
  printf("a long search: every node found %.0f times on average, %.0f bytes held for each: %s\n", found, each, ok ? "ok" : "FAILED");
  return ok;
}

int main(int argc, char** argv) {
  const int problems = argc > 1 ? atoi(argv[1]) : 5000;
  std::mt19937 random(argc > 2 ? atoi(argv[2]) : 1);
  int bad = 0;
  for (int t = 0; t < problems; t++) {
    const int nodes = 2 + random() % 5, count = 1 + random() % 12, largest = nodes <= 4 ? 2 : 1;
    tl::TensionT<uint32_t> solver(nodes);
    for (int i = 0; i < nodes; i++) solver.label[i] = (int)(random() % 7) - 3;
    std::vector<Row> rows;
    for (int j = 0; j < count; j++) {
      const int a = random() % nodes, b = random() % nodes;
      if (a == b) continue;
      const int d = (int)(random() % (2 * largest + 1)) - largest, lo = random() % 9, hi = random() % 9;
      rows.push_back({a, b, d, lo, hi});
      solver.add(a, b, d, lo, hi);
    }
    // places on the curve: blocks of random size; sometimes the last node lies in the far half of the 32-bit code
    std::vector<uint32_t> code(nodes);
    for (auto& c : code) c = random() % 64;
    std::sort(code.begin(), code.end());
    if (random() % 2) code.back() |= 1u << 31;
    solver.solve(code, random() % 4);

    const bool proven = solver.optimal();
    const long mine = cost(rows, solver.label), best = exhaustive(rows, nodes, largest * (nodes - 1));
    if (!proven || mine != best || std::lround(solver.energy()) != mine) {
      bad++;
      if (bad < 5)
        printf("problem %d: %d nodes, %zu relations: solver %ld, exhaustive search %ld, proven %d\n", t, nodes,
               rows.size(), mine, best, proven);
    }
  }
  printf("%d of %d random problems solved exactly\n", problems - bad, problems);
  return bad != 0 || !stop_and_continue(1) || !added_later(1) || !settled(1) || !settled(2) || !taken_back(1, 1 << 24) || !taken_back(2, 1 << 24) || !taken_back(3, 600) || !little_memory(2);
}
