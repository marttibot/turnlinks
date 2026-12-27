// tl_join: one set of turn numbers for a whole scroll, from parts that tl_label has solved one by one.
// Part of TurnLinks. MIT licence.
//
// usage : tl_join config.txt OUTDIR PART_DIR/CHUNK...
//         all chunks in z order; chunks from the same folder belong to one part
// input : config as for tl_label; per chunk the files that tl_label reads, and the .lab that it wrote
// output: OUTDIR/<chunk>.lab (as from tl_label) and OUTDIR/solve.json
//
// Only for a computer with too little memory: tl_label solves a whole scroll in one piece with 0.3 GB per million
// sheetlets, and that result is exact. tl_parts.py decides which way to take.
//
// Parts should overlap: solve one chunk more on either side than is handed over here. tl_join first brings all parts to
// a common level. From then on sheetlets move together that lie in one cube of CUBE x CUBE x CUBE windows, belong to
// one part and are tied by relations that their numbers satisfy. Within FREE window layers of a border between two
// parts, sheetlets at a conflict stay on their own. The cost between these groups is the exact sum of the costs of
// tl_label. So this is the same kind of convex problem with a proven minimum over the groups, only smaller. On the
// whole PHerc0332 the result cost 0.7 % more than the exact minimum with CUBE=2 FREE=99, and 1.6 % more with the
// presets here.
//
// With CUBE=1 nothing is grouped, and the result is the exact minimum for the whole scroll. Two things are taken from
// the parts or chunks, though: the outward side of every sheetlet, and, where there is no sheet count, the usual
// distance of neighbours. Without sheet counts the cost can therefore differ a little (0.3 % on a slab of PHerc1447).
//
// Run on its own output (one folder = one part, SHIFT=1 moves the cubes by one window) it goes on improving; the cost
// never rises.
//
// Settings are environment variables, see docs/SETTINGS.md; CHECKPOINT and stopping work as in tl_label.
#include <atomic>
#include <csignal>

#include "tl_cost.h"
#include "tl_tension.h"
using namespace tl;
typedef TensionT<uint32_t> Solver;

struct Chunk {
  vector<Sheetlet> s;
  vector<f32> along, across;  // position relative to the numbering cut
  bool join = false;          // is its bottom layer the top layer of the chunk before?
  int bottom = 1 << 30, top = -1;
};
struct Sum {  // summed cost between the groups p and q; r = by how much it is violated now
  int p, q;
  int16_t r;
  uint32_t lo, hi;
};
static std::atomic<bool>* stop_flag = nullptr;  // set by SIGTERM and Ctrl-C

int main(int argc, char** argv) {
  start_time = omp_get_wtime();
  if (argc < 4) {
    fprintf(stderr, "usage: tl_join config.txt outdir part_dir/chunk...\n");
    return 1;
  }
  const Costs cost;
  Core core;
  if (!core.read(argv[1])) return 1;
  const string out = argv[2];
  const int chunks = argc - 3, CUBE = (int)setting("CUBE", 4), SHIFT = (int)setting("SHIFT", 0),
            FREE = (int)setting("FREE", 8);
  vector<string> prefix(argv + 3, argv + argc), name(chunks);
  vector<int> part(chunks, 0);  // a new folder begins a new part
  for (int c = 0; c < chunks; c++) {
    const size_t i = prefix[c].rfind('/');
    name[c] = i == string::npos ? prefix[c] : prefix[c].substr(i + 1);
    part[c] = c && prefix[c].substr(0, prefix[c].size() - name[c].size()) !=
                          prefix[c - 1].substr(0, prefix[c - 1].size() - name[c - 1].size())
                  ? part[c - 1] + 1
              : c ? part[c - 1]
                  : 0;
  }

  // ==== 1. First pass over the chunks: every sheetlet gets one id (a window layer that two chunks share is merged),
  // the parts are brought to a common level, and the groups are made.
  vector<int> number, up;             // per id: turn number; next id on the way to the first one of its group
  vector<int8_t> orientation;         // +1 = its normal points outward
  vector<char> conflict;              // is a relation at it violated?
  vector<uint16_t> part_of;           // part that it comes from
  vector<uint32_t> cube;              // cube of windows: layer << 22 | y << 11 | x
  Curve curve;                        // order of the cubes for the solver
  vector<vector<int>> id_of(chunks);  // chunk, place in the chunk -> id
  vector<vector<std::array<f32, 2>>> seam(chunks);  // position relative to the cut for a merged layer, as the lower
                                                    // chunk has it
  vector<std::array<int, 3>> range(chunks);         // bottom layer, top layer, number of sheetlets
  auto load = [&](int c, Chunk& q) {
    if (!read_sheetlets(prefix[c], q.s)) {
      fprintf(stderr, "missing %s.sl\n", prefix[c].c_str());
      exit(1);
    }
    const int n = q.s.size();
    q.along.resize(n);
    q.across.resize(n);
    vector<std::array<double, 2>> p;
    double z = -1e30;
    for (int i = 0; i < n; i++) {
      const Sheetlet& t = q.s[i];
      q.top = std::max(q.top, t.layer);
      q.bottom = std::min(q.bottom, t.layer);
      if (t.z != z) core.at(z = t.z, p);
      core.place(t, p, q.along[i], q.across[i]);
    }
    q.join = c && !id_of[c - 1].empty() && range[c - 1][1] == q.bottom;
    if (q.join)
      for (int i = 0, j = 0; i < n; i++)
        if (q.s[i].layer == q.bottom && j < (int)seam[c].size()) {
          q.along[i] = seam[c][j][0];
          q.across[i] = seam[c][j++][1];
        }
  };
  // use(a, b, d, w) for every relation along a sheet that counts: places in the chunk, change of number at the cut,
  // weight. Relations inside a merged layer belong to the lower chunk.
  auto along = [&](int c, const Chunk& q, auto&& use) {
    const auto& id = id_of[c];
    cost.along(
        prefix[c], [&](int i) -> const Sheetlet& { return q.s[i]; },
        [&](int a, int b, uint16_t w) {
          if (id[a] == id[b] || (q.join && q.s[a].layer == q.bottom && q.s[b].layer == q.bottom) ||
              (Costs::agree(q.s[a], q.s[b]) ? 1 : -1) * orientation[id[a]] * orientation[id[b]] < 0)
            return;
          use(a, b, core.crossing(q.along[a], q.across[a], q.along[b], q.across[b]), w);
        });
  };
  auto root = [&](int i) {
    while (up[i] != i) i = up[i] = up[up[i]];
    return i;
  };
  {
    struct Top {
      Sheetlet s;
      int id;
      f32 along, across;
    };
    std::unordered_map<int, vector<Top>> last;  // sheetlets of the top layer of the chunk before, by window
    int shift = 0, last_top = -1;               // shift = what is added to the numbers of this part
    for (int c = 0; c < chunks; c++) {
      Chunk q;
      load(c, q);
      const int n = q.s.size();
      range[c] = {q.bottom, q.top, n};
      auto label = read_all<Label>(prefix[c] + ".lab");
      if ((int)label.size() != n) {
        fprintf(stderr, "no labels for %s\n", prefix[c].c_str());
        return 1;
      }
      auto& id = id_of[c];
      id.assign(n, -1);
      if (n && q.bottom != last_top) last.clear();
      q.join = n && !last.empty();

      // the merged layer: find every sheetlet again in the chunk before, and count the differences of the numbers
      std::unordered_map<int, int> votes;
      if (q.join)
        for (int i = 0; i < n; i++) {
          const Sheetlet& t = q.s[i];
          if (t.layer != q.bottom) continue;
          auto it = last.find(t.window);
          f32 best = SAME;
          const Top* o = nullptr;
          if (it != last.end())
            for (auto& j : it->second) {
              const f32 d = distance(j.s, t);
              if (d < best) {
                best = d;
                o = &j;
              }
            }
          if (o) {
            id[i] = o->id;
            q.along[i] = o->along;
            q.across[i] = o->across;
            if ((Costs::agree(o->s, t) ? 1 : -1) * orientation[o->id] == label[i][1])
              votes[number[o->id] - label[i][0]]++;
          }
          seam[c].push_back({q.along[i], q.across[i]});
        }
      if (c && part[c] != part[c - 1]) {  // a new part: the most frequent difference brings it to the common level
        int most = 0;
        i64 all = 0;
        shift = 0;
        for (auto& x : votes) {
          all += x.second;
          if (x.second > most) {
            most = x.second;
            shift = x.first;
          }
        }
        say("part %d: number shift %d, %.1f%% of %lld shared sheetlets agree", part[c], shift,
            all ? 100.0 * most / all : 0, (long long)all);
      }
      for (int i = 0; i < n; i++)
        if (id[i] < 0) {
          const Sheetlet& t = q.s[i];
          id[i] = number.size();
          number.push_back(label[i][0] + shift);
          orientation.push_back(label[i][1]);
          part_of.push_back(part[c]);
          up.push_back(up.size());
          conflict.push_back(0);
          const int l = (t.layer + SHIFT) / CUBE, y = (t.window / WINDOW_ROW + SHIFT) / CUBE,
                    x = (t.window % WINDOW_ROW + SHIFT) / CUBE;
          curve.see(l, y, x);
          cube.push_back((uint32_t)l << 22 | y << 11 | x);
        }
      along(c, q, [&](int a, int b, int d, uint16_t) {
        if (number[id[b]] - number[id[a]] != d)
          for (int i : {a, b}) conflict[id[i]] = 1;
      });
      if (n) {
        last.clear();
        last_top = q.top;
        for (int i = 0; i < n; i++)
          if (q.s[i].layer == q.top) last[q.s[i].window].push_back({q.s[i], id[i], q.along[i], q.across[i]});
      }
    }
  }
  vector<int> border;  // layers where a new part begins
  for (int c = 1; c < chunks; c++)
    if (part[c] != part[c - 1]) border.push_back(range[c][0]);
  auto alone = [&](const Sheetlet& t, int i) {  // stays on its own: at a conflict near the border of a part
    if (conflict[i])
      for (int l : border)
        if (std::abs(t.layer - l) <= FREE) return true;
    return false;
  };
  for (int c = 0; c < chunks; c++) {
    Chunk q;
    load(c, q);
    const auto& id = id_of[c];
    along(c, q, [&](int i, int j, int d, uint16_t) {
      int a = id[i], b = id[j];
      if (cube[a] == cube[b] && part_of[a] == part_of[b] && number[b] - number[a] == d && !alone(q.s[i], a) &&
          !alone(q.s[j], b)) {
        a = root(a);
        b = root(b);
        if (a != b) up[std::max(a, b)] = std::min(a, b);
      }
    });
  }
  const int count = number.size();
  vector<uint32_t> place;  // of every group on the space-filling curve; the groups are numbered along it
  int groups = 0;
  {
    vector<std::pair<uint32_t, int>> r;
    for (int i = 0; i < count; i++)
      if (root(i) == i) r.push_back({curve(cube[i] >> 22, cube[i] >> 11 & 2047, cube[i] & 2047), i});
    std::sort(r.begin(), r.end());
    groups = r.size();
    vector<int> group(count);
    for (int g = 0; g < groups; g++) {
      group[r[g].second] = g;
      place.push_back(r[g].first);
    }
    for (int i = 0; i < count; i++) up[i] = root(i);
    for (int i = 0; i < count; i++) up[i] = group[up[i]];  // from here on up = group of the sheetlet
  }
  vector<uint32_t>().swap(cube);
  vector<uint16_t>().swap(part_of);
  say("%d sheetlets in %d groups, %d parts; %.1f%% at a conflict", count, groups, part[chunks - 1] + 1,
      100.0 * std::count(conflict.begin(), conflict.end(), 1) / count);

  // ==== 2. Second pass: the cost between the groups. Equal terms are added up.
  vector<vector<Sum>> sums(chunks);
  double inside = 0;  // cost inside the groups: it cannot change any more
  i64 used = 0;
#pragma omp parallel for schedule(dynamic, 1) reduction(+ : inside, used)
  for (int c = 0; c < chunks; c++) {
    Chunk q;
    load(c, q);
    const auto& id = id_of[c];
    const int n = q.s.size();
    vector<Sum> t, m;
    auto& o = sums[c];
    auto pack = [&] {
      std::sort(t.begin(), t.end(),
                [](const Sum& a, const Sum& b) { return std::tie(a.p, a.q, a.r) < std::tie(b.p, b.q, b.r); });
      for (auto& e : t) {
        if (!o.empty() && o.back().p == e.p && o.back().q == e.q && o.back().r == e.r) {
          o.back().lo += e.lo;
          o.back().hi += e.hi;
        } else
          o.push_back(e);
      }
      t.clear();
    };
    auto add = [&](int a, int b, int d, uint32_t lo, uint32_t hi) {
      a = id[a];
      b = id[b];
      const int r = number[b] - number[a] - d;
      int g = up[a], h = up[b];
      if (g == h) {
        inside += r > 0 ? (double)hi * r : (double)lo * -r;
        return;
      }
      used++;
      if (g < h)
        t.push_back({g, h, (int16_t)r, lo, hi});
      else
        t.push_back({h, g, (int16_t)-r, hi, lo});
    };
    along(c, q, [&](int a, int b, int d, uint16_t w) { add(a, b, d, w, w); });

    // steps from one sheetlet of a window to the next, as in tl_label
    vector<int> w;
    for (int i = 0; i < n; i++)
      if (!(q.join && q.s[i].layer == q.bottom)) w.push_back(i);
    std::sort(w.begin(), w.end(), [&](int a, int b) {
      return std::tie(q.s[a].layer, q.s[a].window, q.s[a].height) <
             std::tie(q.s[b].layer, q.s[b].window, q.s[b].height);
    });
    auto has_next = [&](size_t j) {
      return j + 1 < w.size() && q.s[w[j]].layer == q.s[w[j + 1]].layer && q.s[w[j]].window == q.s[w[j + 1]].window;
    };
    Spacing usual;
    for (size_t j = 0; j < w.size(); j++)
      if (has_next(j)) usual.add(q.s[w[j]], q.s[w[j + 1]].height - q.s[w[j]].height);
    usual.finish();
    Crowding crowding;
    if (const f32 weight = setting("TILT", 5); weight > 0) {
      for (size_t j = 0; j < w.size(); j++)
        if (has_next(j) && q.s[w[j]].spacings >= 0 && orientation[id[w[j]]] == orientation[id[w[j + 1]]]) {
          const Sheetlet &p = q.s[w[j]], &next = q.s[w[j + 1]];
          crowding.add(
              p, p.spacings,
              Costs::odds(p.spacings, (next.height - p.height) / usual.at(p), std::min(p.support, next.support)));
        }
      crowding.finish(weight, setting("RHO_LOW", 0.97), setting("RHO", 1.05));
    }
    for (size_t j = 0; j < w.size(); j++)
      if (has_next(j)) {
        const int a = w[j], b = w[j + 1], s = orientation[id[a]],
                  cut = core.crossing(q.along[a], q.across[a], q.along[b], q.across[b]);
        const f32 support = std::min(q.s[a].support, q.s[b].support);
        if (orientation[id[b]] != s) {
          if (s < 0) {
            const uint16_t v = cost.unit(cost.fold(support));
            add(a, b, cut, v, v);
          }
          continue;
        }
        cost.step(q.s[a].spacings, (q.s[b].height - q.s[a].height) / usual.at(q.s[a]), support, q.s[a].spacings >= 0 ? crowding.at(q.s[a]) : 0,
                  [&](int k, f32 lo, f32 hi) {
                    if (s < 0) std::swap(lo, hi);
                    add(a, b, k * s + cut, cost.unit(lo), cost.unit(hi));
                  });
      }
    pack();
    o.shrink_to_fit();
  }

  // ==== 3. Exact minimum over the groups (tl_tension.h). The label of a group = by how much its numbers move.
  Solver solver(groups);
  {
    vector<int> at(groups + 1, 0);
    for (auto& v : sums)
      for (auto& e : v) at[e.p + 1]++;
    for (int i = 0; i < groups; i++) at[i + 1] += at[i];
    solver.relations.resize(at[groups]);
    for (auto& v : sums) {
      for (auto& e : v) solver.relations[at[e.p]++] = {e.p, e.q, 0, Solver::clip(e.lo), Solver::clip(e.hi), e.r};
      vector<Sum>().swap(v);
    }
  }
  say("%lld costs between groups summed to %zu", (long long)used, solver.relations.size());
  const double cost_before = (inside + solver.energy()) / cost.SC, t1 = omp_get_wtime();
  if (const char* file = getenv("CHECKPOINT")) {
    solver.checkpoint = file;
    stop_flag = &solver.stop;
    signal(SIGTERM, [](int) { *stop_flag = true; });
    signal(SIGINT, [](int) { *stop_flag = true; });
  }
  solver.every = setting("EVERY", 300);
  if (!solver.solve(place, (int)setting("BASE", 9), setting("TALK", 0) != 0)) {
    say("stopped from outside; start again with the same settings to go on from %s", solver.checkpoint.c_str());
    return 3;
  }
  const double t2 = omp_get_wtime();
  const bool proven = solver.optimal();
  const double cost_after = (inside + solver.energy()) / cost.SC;
  i64 moved = 0;
  {
    std::unordered_map<int, i64> by_move;
    for (int i = 0; i < count; i++) by_move[solver.label[up[i]]]++;
    for (auto& x : by_move) moved = std::max(moved, x.second);
    moved = count - moved;
  }
  say("%s: cost %.0f -> %.0f, %d set moves, %lld paths, %.0f s; %.2f%% of the sheetlets changed against the rest",
      proven ? "proven minimum over the groups" : "NOT OPTIMAL", cost_before, cost_after, solver.moves,
      (long long)solver.paths, t2 - t1, 100.0 * moved / count);
  vector<Solver::Relation>().swap(solver.relations);
  int lowest = 1 << 30, highest = -lowest;
  for (int i = 0; i < count; i++) {
    number[i] += solver.label[up[i]];
    lowest = std::min(lowest, number[i]);
    highest = std::max(highest, number[i]);
  }

  // ==== 4. Third pass: output. Confidence = share of the same-sheet weight at a sheetlet that agrees with its number.
  vector<f32> weight(count, 0), agreeing(count, 0);
  double same_weight = 0, broken_weight = 0;
  for (int c = 0; c < chunks; c++) {
    Chunk q;
    load(c, q);
    const auto& id = id_of[c];
    along(c, q, [&](int a, int b, int d, uint16_t w) {
      a = id[a];
      b = id[b];
      weight[a] += w;
      weight[b] += w;
      same_weight += w;
      if (number[b] - number[a] == d) {
        agreeing[a] += w;
        agreeing[b] += w;
      } else
        broken_weight += w;
    });
  }
  for (int c = 0; c < chunks; c++) {
    const auto& id = id_of[c];
    auto label = read_all<Label>(prefix[c] + ".lab");  // the orientation stays
    for (size_t i = 0; i < id.size(); i++) {
      const int j = id[i];
      label[i][0] = number[j];
      label[i][2] = weight[j] > 0 ? (int)lround(1000 * agreeing[j] / weight[j]) : 0;
    }
    if (!write_labels(out + "/" + name[c] + ".lab", label)) {
      fprintf(stderr, "cannot write %s/%s.lab\n", out.c_str(), name[c].c_str());
      return 1;
    }
  }
  FILE* f = fopen((out + "/solve.json").c_str(), "w");
  if (!f) {
    fprintf(stderr, "cannot write to %s\n", out.c_str());
    return 1;
  }
  fprintf(f,
          "{\"sheetlets\": %d, \"groups\": %d, \"parts\": %d, \"cost\": %.1f, \"proven_minimum\": %s, "
          "\"proven_minimum_over\": \"groups\", \"same_violated_pct\": %.3f, \"label_min\": %d, \"label_max\": %d, "
          "\"chirality\": %d, \"seconds\": %.0f}\n",
          count, groups, part[chunks - 1] + 1, cost_after, proven ? "true" : "false", 100 * broken_weight / std::max(same_weight, 1e-30),
          lowest, highest, core.chirality, omp_get_wtime() - start_time);
  fclose(f);
  say("numbers %d..%d written, broken weight along the sheets %.2f%%", lowest, highest,
      100 * broken_weight / std::max(same_weight, 1e-30));
  return 0;
}
