// live_wasm.cpp: the solver of a live session (Tension::settle) for the browser.  Part of TurnLinks. MIT licence.
// The problem comes solved: labels, relations and forces. See export_live.py for the file.
#include "../src/tl_tension.h"

using tl::Tension;
static Tension* T = nullptr;
static std::vector<int> changed;
static int visited = 0, moves = 0, torn_ = 0;

#define EXPORT(name) extern "C" __attribute__((export_name(#name)))

EXPORT(room) void* room(int bytes) { return malloc(bytes); }
EXPORT(give_back) void give_back(void* p) { free(p); }

// labels: int32 x nodes; a, b, force: int32, lo, hi: uint16, r: int16, each x relations, sorted by a
EXPORT(begin) int begin(int nodes, int relations, const int* label, const int* a, const int* b, const int* force, const uint16_t* lo,
                        const uint16_t* hi, const int16_t* r) {
  delete T;
  T = new Tension(nodes);
  T->label.assign(label, label + nodes);
  T->relations.reserve(relations + 1000000);
  T->relations.resize(relations);
  for (int i = 0; i < relations; i++) T->relations[i] = {a[i], b[i], force[i], lo[i], hi[i], r[i]};
  T->remember = std::max(relations / 2, 4000000);
  T->open();
  return T->optimal();
}
EXPORT(attach) int attach(int a, int b, int d, int weight) { return T->attach(a, b, d, weight); }
EXPORT(detach) void detach(int place) { T->detach(place); }
// Answers how many numbers have changed, or -1: it has looked at so many relations and is not ready yet, call it again
EXPORT(settle) int settle(int pause) {
  auto s = T->settle(0, pause);
  if (s.paused) return -1;
  changed.swap(s.changed);
  visited = (int)s.visited;
  moves = s.moves;
  torn_ = (int)s.torn;
  return (int)changed.size();
}
EXPORT(drop) void drop() { T->drop(); }  // breaks the search off
EXPORT(last) int last() { return (int)T->last(); }  // the last change that back() can take back; 0 = none
EXPORT(back) int back() {  // takes it back without a search, also in the middle of one, and answers how many numbers have changed
  auto s = T->back();
  changed.swap(s.changed);
  visited = moves = 0;
  torn_ = (int)s.torn;
  return (int)changed.size();
}
EXPORT(forget) void forget() { T->forget(); }
EXPORT(which) const int* which() { return changed.data(); }
EXPORT(labels) const int* labels() { return T->label.data(); }
EXPORT(seen) int seen() { return visited; }
EXPORT(torn) int torn() { return torn_; }
EXPORT(kept) int kept(int place) { return T->relations[place].r == 0; }
EXPORT(optimal) int optimal() { return T->optimal(); }
