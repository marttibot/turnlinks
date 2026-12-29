// live_wasm.cpp: the solver of a live session (Tension::settle) for the browser.  Part of TurnLinks. MIT licence.
// The problem comes solved: labels, relations and forces. See export_live.py for the file.
#include "../src/tl_tension.h"

// Large arrays lie in whole pages of their own, and what one gives back is free for others, together with what is free beside it.
// A page in the browser never gets back what its solver has once taken, and the malloc that Zig brings along rounds a large array
// up to a power of two and never joins two free places: with it the solver of PHerc. 332 took 713 MB instead of 470.
#ifdef __wasm__
static constexpr size_t PAGE = 65536, LARGE = 1 << 20;
static struct Span {
  char* at;
  size_t size;  // in bytes, whole pages
  bool free;
} spans[256];  // in the order of their places
static int many = 0;

static void* take(size_t bytes) {
  const size_t size = (bytes + PAGE - 1) / PAGE * PAGE;
  int best = -1;  // the smallest free place that is large enough
  for (int i = 0; i < many; i++)
    if (spans[i].free && spans[i].size >= size && (best < 0 || spans[i].size < spans[best].size)) best = i;
  if (best < 0) {  // more memory, at its end. A free place there only needs the rest
    Span* last = many ? &spans[many - 1] : nullptr;
    if (last && !(last->free && last->at + last->size == (char*)(__builtin_wasm_memory_size(0) * PAGE))) last = nullptr;
    const size_t end = __builtin_wasm_memory_grow(0, (size - (last ? last->size : 0)) / PAGE);
    if (end == (size_t)-1 || (!last && many == 256)) return nullptr;
    if (last)
      last->size = size;
    else
      spans[many++] = {(char*)(end * PAGE), size, true};
    best = many - 1;
  }
  if (spans[best].size > size && many < 256) {  // what is left over stays free
    std::copy_backward(spans + best + 1, spans + many, spans + many + 1);
    many++;
    spans[best + 1] = {spans[best].at + size, spans[best].size - size, true};
    spans[best].size = size;
  }
  spans[best].free = false;
  return spans[best].at;
}

static bool give(void* p) {
  for (int i = 0; i < many; i++)
    if (spans[i].at == p) {
      spans[i].free = true;
      for (int k : {i, i - 1})  // joined with the free place after it, and with the one before
        if (k >= 0 && k + 1 < many && spans[k].free && spans[k + 1].free && spans[k].at + spans[k].size == spans[k + 1].at) {
          spans[k].size += spans[k + 1].size;
          std::copy(spans + k + 2, spans + many, spans + k + 1);
          many--;
        }
      return true;
    }
  return false;
}

void* operator new(size_t bytes) {
  void* p = bytes < LARGE ? malloc(bytes) : take(bytes);
  if (!p) abort();
  return p;
}
void operator delete(void* p) noexcept {
  if ((size_t)p % PAGE || !give(p)) free(p);
}
void operator delete(void* p, size_t) noexcept { operator delete(p); }
#endif

using tl::Tension;
static Tension* T = nullptr;
static std::vector<int> changed;
static int visited = 0, moves = 0, torn_ = 0;

#define EXPORT(name) extern "C" __attribute__((export_name(#name)))

EXPORT(room) void* room(int bytes) { return operator new(bytes); }
EXPORT(give_back) void give_back(void* p) { operator delete(p); }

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
