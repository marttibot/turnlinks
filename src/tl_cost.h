// tl_cost.h: what tl_label and tl_join share: the sheetlets, the core line with the numbering cut, and the cost of
// every relation between two sheetlets.  Part of TurnLinks. MIT licence.
#pragma once
#include <omp.h>

#include <algorithm>
#include <array>
#include <cmath>
#include <cstdarg>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <sstream>
#include <string>
#include <tuple>
#include <unordered_map>
#include <vector>

#include "tl_common.h"

namespace tl {
using std::string;
using std::vector;

inline double start_time = 0;

// Prints a message with the seconds since the start of the program.
__attribute__((format(printf, 1, 2))) inline void say(const char* format, ...) {
  va_list values;
  va_start(values, format);
  fprintf(stderr, "[%.0fs] ", omp_get_wtime() - start_time);
  vfprintf(stderr, format, values);
  fputc('\n', stderr);
  va_end(values);
  fflush(stderr);
}

// All records of a binary file; empty when it does not exist.
template <class T>
vector<T> read_all(const string& name) {
  std::ifstream f(name, std::ios::binary);
  vector<T> v;
  if (!f) return v;
  f.seekg(0, std::ios::end);
  v.resize(f.tellg() / sizeof(T));
  f.seekg(0);
  f.read((char*)v.data(), v.size() * sizeof(T));
  return v;
}

inline f32 median(vector<f32>& v) {
  std::nth_element(v.begin(), v.begin() + v.size() / 2, v.end());
  return v[v.size() / 2];
}

// ==== Sheetlets
struct Sheetlet {
  int layer, window;  // window = WINDOW_ROW * row + column
  f32 z, y, x, nz, ny, nx;
  f32 height;  // place along the normal that all sheetlets of the window share
  f32 support, points;
  f32 outward;   // hint from tl_orient: +1 = the normal points outward
  f32 spacings;  // sheet spacings to the next sheetlet of the window (tl_evidence), -1 = not counted
};

// Reads <prefix>.sl and, if they exist, <prefix>.ori and <prefix>.den. false = there is no .sl file.
inline bool read_sheetlets(const string& prefix, vector<Sheetlet>& s) {
  auto records = read_all<f32>(prefix + ".sl"), hints = read_all<f32>(prefix + ".ori"),
       counts = setting("DEN", 1) ? read_all<f32>(prefix + ".den") : vector<f32>();
  const i64 n = records.size() / SHEETLET_FLOATS;
  s.resize(n);
  if (!n) return std::ifstream(prefix + ".sl").good();
  if ((hints.size() && (i64)hints.size() != n) || (counts.size() && (i64)counts.size() != n)) {
    fprintf(stderr, "%s: .ori or .den does not belong to .sl; delete it and run its stage again\n", prefix.c_str());
    return false;
  }
  for (i64 i = 0; i < n; i++) {
    const f32* p = &records[i * SHEETLET_FLOATS];
    s[i] = {(int)p[LAYER],
            (int)p[WINDOW],
            p[CZ],
            p[CY],
            p[CX],
            p[NZ],
            p[NY],
            p[NX],
            p[HEIGHT],
            p[SUPPORT],
            p[POINTS],
            (i64)hints.size() == n ? hints[i] : 0,
            (i64)counts.size() == n ? counts[i] : -1};
  }
  return true;
}

// Two chunks may share a window layer. Two sheetlets of one window that are closer than SAME are the same sheetlet.
inline f32 distance(const Sheetlet& a, const Sheetlet& b) {
  return std::fabs((a.z - b.z) * b.nz + (a.y - b.y) * b.ny + (a.x - b.x) * b.nx) +
         0.02f * std::hypot(a.y - b.y, a.x - b.x);
}
static const f32 SAME = 1.5f;  // voxels

// One record of <chunk>.lab: number, orientation (+1 = the normal points outward), confidence 0..1000, 0
typedef std::array<int, 4> Label;
inline bool write_labels(const string& file, const vector<Label>& v) {
  FILE* f = fopen(file.c_str(), "wb");
  if (!f) return false;
  const bool ok = fwrite(v.data(), 16, v.size(), f) == v.size();
  return !fclose(f) && ok;
}

// ==== Core line, chirality and numbering cut of a scroll
// The cut is a half plane along z that starts at the last point of the core line. Going around once along the sheet
// crosses it, and the number changes by the chirality there.
struct Core {
  vector<double> z;                              // heights of the rows
  vector<vector<std::array<double, 2>>> points;  // points (x, y) of each row
  double cos_cut = 1, sin_cut = 0;
  int chirality = 1;
  bool read(const char* file) {
    std::ifstream f(file);
    string line;
    while (getline(f, line)) {
      std::istringstream s(line);
      string key;
      if (!(s >> key)) continue;
      if (key == "chirality")
        s >> chirality;
      else if (key == "cut") {
        double angle;
        s >> angle;
        cos_cut = cos(angle * M_PI / 180);
        sin_cut = sin(angle * M_PI / 180);
      } else if (key == "core") {
        double height, x, y;
        s >> height;
        vector<std::array<double, 2>> row;
        while (s >> x >> y) row.push_back({x, y});
        z.push_back(height);
        points.push_back(row);
      }
    }
    if (z.empty()) fprintf(stderr, "no core line in %s\n", file);
    return !z.empty();
  }
  // Core line at one height: linear between two rows with the same number of points, else the nearer row.
  void at(double height, vector<std::array<double, 2>>& o) const {
    const size_t j = std::upper_bound(z.begin(), z.end(), height) - z.begin();
    if (j == 0) {
      o = points[0];
      return;
    }
    if (j == z.size()) {
      o = points.back();
      return;
    }
    const double t = (height - z[j - 1]) / (z[j] - z[j - 1]);
    const auto &a = points[j - 1], &b = points[j];
    if (a.size() != b.size()) {
      o = t < .5 ? a : b;
      return;
    }
    o.resize(a.size());
    for (size_t i = 0; i < a.size(); i++) o[i] = {a[i][0] + t * (b[i][0] - a[i][0]), a[i][1] + t * (b[i][1] - a[i][1])};
  }
  // Position of a sheetlet relative to the cut: along it and across it. o = core line at its height.
  void place(const Sheetlet& s, const vector<std::array<double, 2>>& o, f32& along, f32& across) const {
    const double X = s.x - o.back()[0], Y = s.y - o.back()[1];
    along = cos_cut * X + sin_cut * Y;
    across = -sin_cut * X + cos_cut * Y;
  }
  // Change of the number where the straight way from a to b crosses the cut, else 0.
  int crossing(f32 along_a, f32 across_a, f32 along_b, f32 across_b) const {
    const bool p = across_a >= 0, q = across_b >= 0;
    if (p == q) return 0;
    const f32 t = -across_a / (across_b - across_a);
    if (along_a + t * (along_b - along_a) < 0) return 0;
    return q ? chirality : -chirality;
  }
};

// ==== The cost
// Weights are counted in 1 / SC, so that the solver works with whole numbers. All capitals are settings, see
// docs/SETTINGS.md.
struct Costs {
  const f32 SHARE = setting("SHARE", 2), SKIP = setting("SKIP", 1), DOWN = setting("DOWN", 4),
            FOLD = setting("FOLD", 0.5), WCUT = setting("WCUT", 0.03), SC = setting("SC", 512);
  const int NEAR = (int)setting("NEAR", 2);  // largest squared window distance of the relations that are used
  const bool WREL = setting("WREL", 1);
  uint16_t unit(f32 v) const { return (uint16_t)std::min(65535L, std::max(0L, lround(v * SC))); }
  // Do the two normals point to the same side?
  static bool agree(const Sheetlet& a, const Sheetlet& b) { return a.nz * b.nz + a.ny * b.ny + a.nx * b.nx >= 0; }

  // Relations along the sheets of one chunk: <prefix>.wrel (a, b, weight; from tl_weights.py), or else <prefix>.rel
  // (a, b, shared points, points of the best rival). sheetlet(i) gives sheetlet i of the chunk. use(a, b, weight) is
  // called for every relation.
  template <class S, class F>
  void along(const string& prefix, S&& sheetlet, F&& use) const {
    auto put = [&](int a, int b, f32 w) {
      const Sheetlet &p = sheetlet(a), &q = sheetlet(b);
      const int l = p.layer - q.layer, y = p.window / WINDOW_ROW - q.window / WINDOW_ROW,
                x = p.window % WINDOW_ROW - q.window % WINDOW_ROW;
      if (w >= WCUT && l * l + y * y + x * x <= NEAR) use(a, b, (uint16_t)lround(std::min(127.f, w) * SC));
    };
    if (WREL) {
      auto weighted = read_all<std::array<int, 3>>(prefix + ".wrel");
      if (!weighted.empty()) {
        for (auto& e : weighted) {
          f32 w;
          memcpy(&w, &e[2], 4);
          put(e[0], e[1], w);
        }
        return;
      }
    }
    for (auto& e : read_all<std::array<int, 4>>(prefix + ".rel")) {  // same rule as in tl_weights.py, without fibres
      const f32 n = e[2], share = n / std::min(sheetlet(e[0]).points, sheetlet(e[1]).points);
      put(e[0], e[1],
          std::min(1.f, n / 20) * (0.3f + 0.7f * std::min(1.f, share / 0.4f)) * (1 - 0.9f * std::min(1.f, e[3] / n)));
    }
  }

  // Convex cost of the step from one sheetlet of a window to the next one outward. Step 1 is the rule: the next turn.
  // Step 0 = one sheet seen twice, step 2 = a hidden sheet between the two. How likely these are against step 1 was
  // measured on 20,000 steps of PHerc0139, whose turns are published. The tables hold log-odds, by
  //   c        sheets counted between the two (tl_evidence.py), -1 = no count
  //   r        their distance / the usual distance
  //   support  support of the weaker one
  // A wide gap turned out to be no sign of a hidden sheet. SHARE and SKIP weigh the log-odds against the links along a
  // sheet, where a full link counts 5.4. Step 0 costs twice the measured value (SHARE = 2). With the plain value whole
  // turns are lost where sheets are pressed together and the prediction hides some of them (PHerc0332); with four times
  // the value a sheet that has split into two layers gets two numbers too often (PHercParis4).
  struct Odds {
    f32 twice, hidden;  // log-odds against step 0 and against step 2
  };
  static Odds odds(f32 c, f32 r, f32 support) {
    static const f32 at_c[] = {.2, .35, .45, .55, .7, .9, 1.1, 1.3, 1.5, 1.8, 2.3},
                     at_r[] = {.35, .5, .65, .8, 1, 1.2, 1.5, 2, 3}, at_support[] = {.06, .15, .3, .6, 1};
    // against "one sheet seen twice": with a count (by c, and by support), without one (by r, and by support)
    static const f32 twice_c[] = {-4.55, -2.96, -1.45, -.2, 1.4, 1.93, 2.79, 2.79, 2.79, 2.79, 2.79},
                     twice_c_support[] = {.13, -.04, .14, 1.69, 3.11},
                     twice_r[] = {-3.03, -1.74, -.1, .4, 1.05, 1.84, 2.69, 3.06, 3.06},
                     twice_r_support[] = {.11, -.24, -.01, 2.12, 4.41};
    // against "a sheet is hidden between them": with a count (by c, and by r), without one (by r)
    static const f32 hidden_c[] = {2.5, 2.5, 2.5, 2.5, 3.6, 3.29, 2.62, 1.03, -.02, -1.2, -1.2},
                     hidden_c_r[] = {1, 1, .9, .9, .92, 1.1, 1.1, 2.31, 3.8},
                     hidden_r[] = {3.6, 3.6, 3.7, 3.7, 3.5, 3.3, 3, 3, 3.2};
    if (c >= 0)
      return {table(at_c, twice_c, c) + table(at_support, twice_c_support, support),
              table(at_c, hidden_c, c) + table(at_r, hidden_c_r, r)};
    return {table(at_r, twice_r, r) + table(at_support, twice_r_support, support), table(at_r, hidden_r, r)};
  }

  // Calls add(t, lo, hi): lo for every number below a step of t, hi for every number above it. tilt: how much more
  // likely than usual (in log-odds) a higher number is at this place, see Crowding.
  template <class F>
  void step(f32 c, f32 r, f32 support, f32 tilt, F&& add) const {
    const Odds o = odds(c, r, support);
    const f32 unit = 1 / 5.4f, far = unit * SKIP * 4;  // far = cost of every further skipped number
    // cost of step 0 above step 1; below 0: one number for both is the better guess
    const f32 share = std::min(DOWN, unit * (SHARE * o.twice + tilt));
    // cost of step 2 above step 1
    const f32 skip = std::max(-share, unit * std::max(SKIP * .5f, SKIP * o.hidden - tilt));
    if (share >= 0) {
      add(1, share, skip);
      if (DOWN > share) add(0, DOWN - share, 0);
    } else {
      add(0, DOWN, -share);
      if (skip > -share) add(1, 0, skip + share);
    }
    if (far > skip) add(2, 0, far - skip);
  }
  // Value of a table at v: straight lines between the places x, constant outside.
  template <size_t N>
  static f32 table(const f32 (&x)[N], const f32 (&y)[N], f32 v) {
    if (v <= x[0]) return y[0];
    for (size_t i = 1; i < N; i++)
      if (v <= x[i]) return y[i - 1] + (y[i] - y[i - 1]) * (v - x[i - 1]) / (x[i] - x[i - 1]);
    return y[N - 1];
  }
  // Weight between two neighbours whose inner sides face each other: the two flanks of one sheet at a crease.
  f32 fold(f32 support) const { return FOLD * std::min(1.f, support / 0.6f); }
};

// How many sheets are hidden depends on the place. Where the surface prediction is poor or sheets are pressed together,
// it misses many, and a piece that stands for two sheets ties both of them to one number: whole turns are lost there
// (12 of 100 at the lower end of PHercParis4). Elsewhere sheets are split and counted twice. One step does not show
// this, but the mean over many steps does: the sheet count of the density field against the number of pieces. So in
// every cell of 3 layers x 4 x 4 windows, together with its neighbours, the log-odds of all steps are tilted until the
// steps, each taken by itself, are expected to rise by as much as the field counts there. In good places it counts between
// RHO_LOW and RHO per sheet, depending on the scan; inside this range nothing is changed. The steps are few against the
// links along the sheets, so the tilt enters with a weight of its own (TILT).
class Crowding {
  std::unordered_map<i64, vector<std::array<f32, 3>>> steps;  // count, log-odds against step 0 and step 2
  std::unordered_map<i64, f32> tilt;
  static i64 key(i64 l, i64 y, i64 x) { return l * ((i64)1 << 40) + y * (1 << 20) + x; }
  static i64 cell(const Sheetlet& t) {
    return key(t.layer / 3 + 1, t.window / WINDOW_ROW / 4 + 1, t.window % WINDOW_ROW / 4 + 1);
  }

 public:
  double mean = 0;  // over all steps
  void add(const Sheetlet& a, f32 c, const Costs::Odds& o) { steps[cell(a)].push_back({c, o.twice, o.hidden}); }
  void finish(f32 weight, f32 rho_low, f32 rho) {
    double sum = 0;
    size_t n = 0;
    vector<i64> cells;
    for (auto& c : steps) cells.push_back(c.first);
    vector<f32> found(cells.size(), 0);
#pragma omp parallel for schedule(dynamic, 16)
    for (size_t i = 0; i < cells.size(); i++) {
      const i64 k = cells[i];
      vector<const vector<std::array<f32, 3>>*> near;
      double count = 0, all = 0;
      for (int l = -1; l <= 1; l++)
        for (int y = -1; y <= 1; y++)
          for (int x = -1; x <= 1; x++) {
            auto it = steps.find(k + key(l, y, x));
            if (it == steps.end()) continue;
            near.push_back(&it->second);
            for (auto& s : it->second) count += s[0];
            all += it->second.size();
          }
      if (all < 100) continue;
      auto rise = [&](double t) {  // expected rise per step under a tilt of t
        double e = 0;
        for (auto* v : near)
          for (auto& s : *v) {
            const double p0 = std::exp(-(s[1] + t)), p2 = std::exp(-(s[2] - t));
            e += (1 + 2 * p2) / (1 + p0 + p2);
          }
        return e / all;
      };
      const double now = rise(0), least = std::min(1.6, count / all / rho), most = std::min(1.6, count / all / rho_low);
      if (least <= now && now <= most) continue;
      const bool up = now < least;
      const double want = up ? least : most;
      double lo = up ? 0 : -4, hi = up ? 6 : 0;
      for (int it = 0; it < 20; it++) (rise((lo + hi) / 2) < want ? lo : hi) = (lo + hi) / 2;
      found[i] = weight * (lo + hi) / 2;
    }
    for (size_t i = 0; i < cells.size(); i++) {
      tilt[cells[i]] = found[i];
      sum += found[i] * steps[cells[i]].size();
      n += steps[cells[i]].size();
    }
    mean = n ? sum / n : 0;
    steps.clear();
  }
  f32 at(const Sheetlet& a) const {
    auto i = tilt.find(cell(a));
    return i == tilt.end() ? 0 : i->second;
  }
};

// Usual distance from one sheetlet of a window to the next: median over cells of 3 layers x 4 x 4 windows.
class Spacing {
  std::unordered_map<i64, vector<f32>> gaps;
  std::unordered_map<i64, f32> usual;
  static i64 cell(const Sheetlet& t) {
    return ((i64)(t.layer / 3) << 40) | ((i64)(t.window / WINDOW_ROW / 4) << 20) | (t.window % WINDOW_ROW / 4);
  }

 public:
  f32 all = 8;  // median over all cells
  void add(const Sheetlet& a, f32 gap) { gaps[cell(a)].push_back(gap); }
  void finish() {
    vector<f32> v;
    for (auto& c : gaps)
      if (c.second.size() >= 8) v.push_back(usual[c.first] = std::max(2.f, median(c.second)));
    if (!v.empty()) all = median(v);
    gaps.clear();
  }
  f32 at(const Sheetlet& a) const {
    auto i = usual.find(cell(a));
    return i == usual.end() ? all : i->second;
  }
};

// Place of a window on a space-filling curve (interleaved bits): cubes of 2^LOW windows first, then whole slices of the
// scroll, then its height.
struct Curve {
  int layer0 = 1 << 30, y0 = layer0, x0 = layer0, LOW = (int)setting("LOW", 9);
  void see(int layer, int y, int x) {
    layer0 = std::min(layer0, layer);
    y0 = std::min(y0, y);
    x0 = std::min(x0, x);
  }
  uint32_t operator()(int layer, int row, int column) const {
    const uint32_t l = layer - layer0, y = row - y0, x = column - x0;
    uint32_t c = 0;
    int n = 0;
    auto bit = [&](uint32_t v, int b) { c |= (v >> b & 1) << n++; };
    for (int b = 0; b < LOW; b++) {
      bit(x, b);
      bit(y, b);
      bit(l, b);
    }
    for (int b = LOW; b < 9; b++) {
      bit(x, b);
      bit(y, b);
    }
    for (int b = LOW; n < 32; b++) bit(l, b);
    return c;
  }
};
}  // namespace tl
