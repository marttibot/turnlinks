// tl_label: one whole turn number for every sheetlet, as the proven minimum of one convex cost.
// Part of TurnLinks. MIT licence.
//
// usage : tl_label config.txt out.json CHUNK_PREFIX...     (chunks in z order; neighbours may share one window layer)
// config: lines "chirality c", "cut angle_degrees" and "core z x1 y1 [x2 y2 ...]" in voxels of the surface level; the
//         numbering cut starts at the last point of the core line. tl_run.py writes this file (solve.cfg).
// input : per chunk .sl, .ori, .wrel (or .rel), and if they exist .den and .pri; records in tl_common.h
//         MARKS=file: relations from the marks of people (tl_marks.py), struct Mark below
// output: <chunk>.lab, int32 x 4 per sheetlet: number, orientation (+1 = its normal points outward), confidence
//         0..1000, 0; and out.json with the cost and whether it is proven to be the minimum
//
// Cost = sum over same-sheet relations of  w |k_b - k_a - cut crossing|
//      + sum over neighbouring sheetlets of one window of a convex cost of the step k_b - k_a (seen outward, without
//        the cut crossing). It is lowest for the next turn, or for the same turn where one sheet was probably seen
//        twice.
//          below 1: two surfaces with one number, a double detection or a split sheet
//          above 1: skipped numbers, sheets that the surface prediction does not show
//        How much these cost depends on the sheet count (<chunk>.den), else on the distance, and on the support of the
//        two, see Costs::step in tl_cost.h.
//      + FOLD |k_b - k_a|  for two neighbours whose inner sides face each other: the two flanks of one sheet at a
//      crease
//
// With CHECKPOINT=file the state is saved there now and then. SIGTERM or Ctrl-C saves it too and ends with exit code 3;
// the same command goes on from there. KEEP=file saves the state of the finished solve; with START=that file the same run
// is solved again in much less time after marks have been added or costs have changed a little. KNOWN=N: that state has been
// solved with the first N relations of MARKS.
// All settings are environment variables, see docs/SETTINGS.md.
//
// A whole scroll is solved in one piece, with about 0.3 GB per million sheetlets. For less memory see tl_join.cpp.
#include <poll.h>
#include <sys/mman.h>

#include <atomic>
#include <csignal>

#include "tl_cost.h"
#include "tl_tension.h"
using namespace tl;

struct SameSheet {
  int a, b;
  uint16_t weight;  // in units of 1 / SC
  int8_t d;         // first: do the two normals agree (+1 / -1); later: change of number where a -> b crosses the cut
};
// A relation from the marks of people: the number of sheetlet b of chunk <chunk_b> minus that of a should be d (with the
// steps at the cut). A chunk is named by the number in its file name.
struct Mark {
  int chunk_a, a, chunk_b, b, d;
  f32 weight;
};
static const int64_t PAUSE = 5000000;  // relations that a search looks at before it listens again
static std::atomic<bool>* stop_flag = nullptr;  // set by SIGTERM and Ctrl-C

// With LIVE=folder the solved problem stays in memory and takes marks one after the other (tl_live.py). Commands come on
// standard input, one a line, answers go to standard output:
//   + CHUNK_A A CHUNK_B B D WEIGHT   one more relation of the mark that is being made (struct Mark)
//   go [MOST [SECONDS]]              the mark is complete: the minimum of the changed cost, by Tension::settle. A mark that
//                                    raises the cost by more than MOST (0 = any), or whose search takes longer than SECONDS,
//                                    is taken away again: "stopped": true
//   stop                             while it searches: gives the mark up
//   - K                              takes mark K away again (go counts them from 0). The latest marks go without a search,
//                                    one after the other (Tension::back)
//   write | quit                     writes the .lab files and ends | ends without writing
// folder/numbers holds the numbers of all sheetlets, int32, always up to date, and folder/<chunk>.id says which of them
// belongs to which sheetlet of a chunk. folder/changed: two int32 for every number that the last answer has changed, its place
// in `numbers`, and what it was before.
static bool live(Tension& solver, const vector<vector<int>>& id_of, char** chunks, const Costs& cost, const string& folder) {
  std::unordered_map<int, int> chunk_of;
  for (size_t c = 0; c < id_of.size(); c++) {
    const string name = chunks[c], last = name.substr(name.rfind('/') + 1);
    chunk_of[atoi(last.c_str() + 1)] = c;
    FILE* f = fopen((folder + "/" + last + ".id").c_str(), "wb");
    if (!f) return false;
    fwrite(id_of[c].data(), 4, id_of[c].size(), f);
    fclose(f);
  }
  const string file = folder + "/numbers";
  const size_t bytes = 4 * solver.label.size();
  FILE* f = fopen(file.c_str(), "w+b");
  if (!f || fwrite(solver.label.data(), 1, bytes, f) != bytes) return false;
  fflush(f);
  int* shown = (int*)mmap(nullptr, bytes, PROT_READ | PROT_WRITE, MAP_SHARED, fileno(f), 0);  // other programs map it, too
  if (shown == MAP_FAILED) return false;
  vector<vector<int>> marks;  // places of their relations; empty = taken away
  vector<int64_t> change;     // what the solver calls them
  vector<int> mark, line_of;  // the relations of the mark that is being made, and which "+" of it each was
  int said = 0;
  solver.remember = std::max<size_t>(solver.relations.size() / 2, 4000000);  // 8 bytes each
  if (const char* few = getenv("REMEMBER")) solver.remember = atoll(few);     // 0: no quick way back, half a gigabyte less for Scroll 1
  char line[256];
  auto asked_to_stop = [&]() {  // a line that came while the solver was at work
    pollfd p{fileno(stdin), POLLIN, 0};
    return poll(&p, 1, 0) > 0 && (p.revents & POLLIN) && fgets(line, sizeof line, stdin) && !strncmp(line, "stop", 4);
  };
  auto answer = [&](double t0, int64_t most = 0, double seconds = 0, bool back = false) {
    auto s = back ? solver.back() : solver.settle(most, PAUSE);
    bool stopped = false;
    while (s.paused && !stopped) {
      stopped = (seconds > 0 && omp_get_wtime() - t0 > seconds) || (!mark.empty() && asked_to_stop());
      if (!stopped) s = solver.settle(most, PAUSE);
    }
    stopped = stopped || s.stopped || (most > 0 && s.cost > most);
    size_t changed = s.changed.size();
    if (stopped) {
      if (solver.last()) {
        solver.back();
      } else {
        solver.drop();
        for (int q : mark) solver.detach(q);
        solver.settle();
      }
      mark.clear();
      changed = 0;
      for (size_t i = 0; i < solver.label.size(); i++)
        if (solver.label[i] != shown[i]) changed++, shown[i] = solver.label[i];
    }
    vector<int> before;
    if (!stopped)
      for (int i : s.changed) before.insert(before.end(), {i, shown[i]});
    for (int i : s.changed) shown[i] = solver.label[i];
    if (FILE* g = fopen((folder + "/changed").c_str(), "wb")) {
      fwrite(before.data(), 4, before.size(), g);
      fclose(g);
    }
    printf("{\"seconds\": %.4f, \"changed\": %zu, \"moves\": %d, \"visited\": %lld, \"paths\": %lld, \"torn\": %.1f, \"cost\": %.1f, ",
           omp_get_wtime() - t0, changed, s.moves, (long long)s.visited, (long long)s.paths, stopped ? 0 : s.torn / (double)cost.SC,
           s.cost / (double)cost.SC);
    printf("\"stopped\": %s, \"broken\": [", stopped ? "true" : "false");
    bool any = false;
    for (size_t k = 0; k < mark.size(); k++)
      if (solver.relations[mark[k]].r) {
        printf("%s%d", any ? ", " : "", line_of[k]);
        any = true;
      }
    printf("]}\n");
    fflush(stdout);
    return !stopped;
  };
  printf("{\"ready\": %zu, \"seconds\": %.1f}\n", solver.label.size(), omp_get_wtime() - start_time);
  fflush(stdout);
  while (fgets(line, sizeof line, stdin)) {
    Mark m;
    int k;
    if (sscanf(line, "+ %d %d %d %d %d %f", &m.chunk_a, &m.a, &m.chunk_b, &m.b, &m.d, &m.weight) == 6) {
      said++;
      auto p = chunk_of.find(m.chunk_a), q = chunk_of.find(m.chunk_b);
      if (p == chunk_of.end() || q == chunk_of.end()) continue;
      const auto &A = id_of[p->second], &B = id_of[q->second];
      if (m.a < 0 || m.b < 0 || m.a >= (int)A.size() || m.b >= (int)B.size() || A[m.a] == B[m.b]) continue;
      mark.push_back(solver.attach(A[m.a], B[m.b], m.d, cost.unit(m.weight)));
      line_of.push_back(said - 1);
    } else if (!strncmp(line, "go", 2)) {
      double most = 0, seconds = 0;
      sscanf(line + 2, "%lf %lf", &most, &seconds);
      if (answer(omp_get_wtime(), (int64_t)(most * cost.SC), seconds)) {
        change.push_back(mark.empty() ? 0 : solver.last());
        marks.push_back(mark);
      }
      mark.clear();
      line_of.clear();
      said = 0;
    } else if (sscanf(line, "- %d", &k) == 1 && k >= 0 && k < (int)marks.size()) {
      const double t0 = omp_get_wtime();
      const bool back = change[k] && change[k] == solver.last();
      if (!back)
        for (int q : marks[k]) solver.detach(q);
      marks[k].clear();
      answer(t0, 0, 0, back);
      if (!back) solver.forget();  // what came before can only be searched for from now on
    } else if (long long from, many; sscanf(line, "x %lld %lld", &from, &many) == 2) {
      // These records of the file MARKS do not count any more: they come from a mark that has been changed or taken away.
      const double t0 = omp_get_wtime();
      const char* file = getenv("MARKS");
      const vector<Mark> all = file ? read_all<Mark>(file) : vector<Mark>();
      std::unordered_multimap<int64_t, Tension::Relation> away;
      vector<bool> mine(solver.label.size());  // is there one that begins here? So most relations need no search
      auto key = [](int a, int b) { return (int64_t)a << 32 | (uint32_t)b; };
      for (long long i = std::max(0LL, from); i < std::min((long long)all.size(), from + many); i++) {
        auto p = chunk_of.find(all[i].chunk_a), q = chunk_of.find(all[i].chunk_b);
        const uint16_t w = cost.unit(all[i].weight);
        if (p == chunk_of.end() || q == chunk_of.end() || !w) continue;
        const int a = id_of[p->second][all[i].a], b = id_of[q->second][all[i].b];
        if (a == b) continue;
        mine[a] = true;
        away.insert({key(a, b), solver.relation(a, b, all[i].d, w, w)});
      }
      for (size_t i = 0; i < solver.relations.size() && !away.empty(); i++) {
        const auto& t = solver.relations[i];
        if (!mine[t.a] || !t.lo) continue;
        for (auto [p, q] = away.equal_range(key(t.a, t.b)); p != q; ++p)
          if (t.lo == p->second.lo && t.hi == p->second.hi && t.r == p->second.r) {
            solver.detach(i);
            away.erase(p);
            break;
          }
      }
      answer(t0);
      solver.forget();
    } else if (!strncmp(line, "dump ", 5)) {  // the solved problem for the page that runs without a server
      string to = line + 5;
      while (!to.empty() && to.back() <= ' ') to.pop_back();
      if (FILE* g = fopen(to.c_str(), "wb")) {
        const int64_t head[2] = {(int64_t)solver.label.size(), (int64_t)solver.relations.size()};
        fwrite(head, 8, 2, g);
        fwrite(solver.label.data(), 4, solver.label.size(), g);
        fwrite(solver.relations.data(), sizeof(Tension::Relation), solver.relations.size(), g);
        fclose(g);
      }
      printf("{\"written\": true, \"broken\": []}\n");
      fflush(stdout);
    } else if (!strncmp(line, "write", 5) || !strncmp(line, "quit", 4)) {
      fclose(f);
      return line[0] == 'w';
    }
  }
  fclose(f);
  return false;
}

int main(int argc, char** argv) {
  start_time = omp_get_wtime();
  if (argc < 4) {
    fprintf(stderr, "usage: tl_label config.txt out.json chunk...\n");
    return 1;
  }
  const Costs cost;
  const f32 SC = cost.SC;
  const int chunks = argc - 3;
  Core core;
  if (!core.read(argv[1])) return 1;

  // ==== 1. Sheetlets of all chunks. A window layer that two chunks share is merged: the same sheetlet gets one id.
  vector<Sheetlet> S;
  vector<vector<int>> id_of(chunks);  // chunk, place in the chunk -> place in S
  int last_top = -1;
  std::unordered_map<int, vector<int>> last;  // sheetlets of the top layer of the chunk before, by window
  for (int c = 0; c < chunks; c++) {
    vector<Sheetlet> mine;
    if (!read_sheetlets(argv[3 + c], mine)) {
      fprintf(stderr, "missing %s.sl\n", argv[3 + c]);
      return 1;
    }
    const int n = mine.size();
    int top = -1, bottom = 1 << 30;
    for (auto& t : mine) {
      top = std::max(top, t.layer);
      bottom = std::min(bottom, t.layer);
    }
    const bool join = bottom == last_top;
    std::unordered_map<int, vector<int>> current;
    id_of[c].resize(n);
    for (int i = 0; i < n; i++) {
      const Sheetlet& t = mine[i];
      int id = -1;
      if (join && t.layer == bottom) {  // the nearest sheetlet of the same window
        auto it = last.find(t.window);
        f32 best = SAME;
        if (it != last.end())
          for (int j : it->second) {
            const f32 d = distance(S[j], t);
            if (d < best) {
              best = d;
              id = j;
            }
          }
      }
      if (id < 0) {
        id = S.size();
        S.push_back(t);
      } else {
        if (std::fabs(t.outward) > std::fabs(S[id].outward)) S[id].outward = t.outward;
        if (S[id].spacings < 0) S[id].spacings = t.spacings;
      }
      id_of[c][i] = id;
      if (t.layer == top) current[t.window].push_back(id);
    }
    if (n) {
      last.swap(current);
      last_top = top;
    }
  }

  // Windows are put in the order of a space-filling curve, so that the solver finds compact blocks as runs of ids. The
  // sheetlets of a window follow each other in the direction of the window normal.
  const int count = S.size();
  vector<int> order(count), window_of(count), first;  // window k holds order[first[k]] .. order[first[k + 1] - 1]
  vector<uint32_t> code(count);                       // place on the curve
  {
    Curve curve;
    for (auto& t : S) curve.see(t.layer, t.window / WINDOW_ROW, t.window % WINDOW_ROW);
    auto place = [&](const Sheetlet& t) { return curve(t.layer, t.window / WINDOW_ROW, t.window % WINDOW_ROW); };
    vector<uint32_t> c(count);
    for (int i = 0; i < count; i++) {
      c[i] = place(S[i]);
      order[i] = i;
    }
    std::sort(order.begin(), order.end(), [&](int a, int b) {
      return std::tie(c[a], S[a].layer, S[a].window, S[a].height) <
             std::tie(c[b], S[b].layer, S[b].window, S[b].height);
    });
    vector<Sheetlet> sorted(count);
    vector<int> now_at(count);
    for (int i = 0; i < count; i++) {
      sorted[i] = S[order[i]];
      code[i] = c[order[i]];
      now_at[order[i]] = i;
    }
    S.swap(sorted);
    for (auto& ids : id_of)
      for (int& i : ids) i = now_at[i];
    for (int i = 0; i < count; i++) order[i] = i;
  }
  for (int i = 0; i < count; i++) {
    if (!i || S[order[i]].layer != S[order[i - 1]].layer || S[order[i]].window != S[order[i - 1]].window)
      first.push_back(i);
    window_of[order[i]] = first.size() - 1;
  }
  first.push_back(count);
  const int windows = first.size() - 1;
  say("%d sheetlets in %d windows", count, windows);
  // What other unrollings of the scroll say (tl_witness.py): <chunk>.wit, per sheetlet and unrolling two int16: the number
  // there in our way of counting (with the steps at our cut), and how near its surface lies, 0 (none) to 1000.
  const f32 SAY = setting("SAY", 0.5), ACROSS = setting("ACROSS", SAY);  // along a sheet, and from one sheet to the next
  const int voices = SAY > 0 || ACROSS > 0 ? (int)setting("VOICES", 0) : 0;
  vector<int16_t> heard((size_t)count * voices * 2, 0);
  if (voices)
    for (int c = 0; c < chunks; c++) {
      auto w = read_all<int16_t>(string(argv[3 + c]) + ".wit");
      if (w.size() != id_of[c].size() * voices * 2) {
        fprintf(stderr, "%s.wit does not belong to this run\n", argv[3 + c]);
        return 1;
      }
      for (size_t i = 0; i < id_of[c].size(); i++)
        for (int v = 0; v < voices; v++) {
          int16_t* h = &heard[((size_t)id_of[c][i] * voices + v) * 2];
          if (w[(i * voices + v) * 2 + 1] > h[1]) memcpy(h, &w[(i * voices + v) * 2], 4);
        }
    }
  // calls use(d, weight) for every unrolling that has a number at both: it says that number(b) - number(a) = d
  auto witnesses = [&](int a, int b, f32 most, auto&& use) {
    for (int v = 0; v < voices; v++) {
      const int16_t *p = &heard[((size_t)a * voices + v) * 2], *q = &heard[((size_t)b * voices + v) * 2];
      if (p[1] > 0 && q[1] > 0) use(q[0] - p[0], most * std::min(p[1], q[1]) / 1000);
    }
  };

  // ==== 2. Relations along the sheets. Those inside a shared layer came with the chunk before.
  vector<vector<SameSheet>> same(chunks);
  i64 same_count = 0;
  for (int c = 0, seen = -1; c < chunks; c++) {
    const auto& id = id_of[c];
    auto& out = same[c];
    int top = -1, bottom = 1 << 30;
    for (int i : id) {
      top = std::max(top, S[i].layer);
      bottom = std::min(bottom, S[i].layer);
    }
    const bool join = bottom == seen;
    seen = top;
    cost.along(
        argv[3 + c], [&](int i) -> const Sheetlet& { return S[id[i]]; },
        [&](int a, int b, uint16_t w) {
          a = id[a];
          b = id[b];
          if (a != b && !(join && S[a].layer == bottom && S[b].layer == bottom))
            out.push_back({a, b, w, (int8_t)(Costs::agree(S[a], S[b]) ? 1 : -1)});
        });
    out.shrink_to_fit();
  }

  // ==== 3. Which side of every sheetlet is outward? Hints come from the angle field (tl_orient.py) where the direction
  // away from the core agrees. The relations carry them along the sheets: conjugate gradients on
  //    minimum of  sum w (o_a - s o_b)^2 + UH sum (o - hint)^2,     s = do the two normals agree (+1 / -1)
  // A fold line that the angle field puts a little off is corrected this way.
  // A solve that goes on from START has the answer in the labels of the run, and it must be this one: the sums below depend a
  // little on the number of threads and on the processor, and one sheetlet that is turned the other way changes the relations,
  // so that the state does not fit any more.
  vector<int8_t> orientation(count);
  vector<int> guess(count);  // the numbers, for the first guess
  bool known = getenv("START") != nullptr;
  for (int c = 0; c < chunks && known; c++) {
    auto l = read_all<Label>(string(argv[3 + c]) + ".lab");
    known = l.size() == id_of[c].size();
    for (size_t i = 0; i < l.size() && known; i++) {
      guess[id_of[c][i]] = l[i][0];
      orientation[id_of[c][i]] = l[i][1];
    }
  }
  known = known && std::count(orientation.begin(), orientation.end(), 0) == 0;
  vector<f32> along(count), across(count);  // position relative to the numbering cut
  const int threads = omp_get_max_threads();
  {
    const f32 UH = setting("UH", 0.03), STACK = 0.2f;  // STACK = weight between neighbours in one window
    vector<f32> hint(count);
    i64 disagree = 0;
#pragma omp parallel reduction(+ : disagree)
    {
      vector<std::array<double, 2>> p;
#pragma omp for schedule(static)
      for (int i = 0; i < count; i++) {
        const Sheetlet& s = S[i];
        core.at(s.z, p);
        double best = 1e30, qx = p[0][0], qy = p[0][1];  // nearest point of the core line
        for (size_t k = 0; k + 1 < p.size(); k++) {
          const double dx = p[k + 1][0] - p[k][0], dy = p[k + 1][1] - p[k][1],
                       u = std::min(1.0, std::max(0.0, ((s.x - p[k][0]) * dx + (s.y - p[k][1]) * dy) /
                                                           (dx * dx + dy * dy + 1e-9))),
                       x = p[k][0] + u * dx, y = p[k][1] + u * dy, d = std::hypot(s.x - x, s.y - y);
          if (d < best) {
            best = d;
            qx = x;
            qy = y;
          }
        }
        core.place(s, p, along[i], across[i]);
        const f32 away = ((s.x - qx) * s.nx + (s.y - qy) * s.ny) / (std::hypot(s.x - qx, s.y - qy) + 1e-3);
        hint[i] = std::fabs(s.outward) > 0.2f ? (s.outward * away > 0 ? s.outward : 0) : 0.5f * away;
        disagree += std::fabs(s.outward) > 0.2f && s.outward * away <= 0;
      }
    }
    if (known) {
      say("outward side: as in the labels of this run");
    } else {
      vector<f32> o(hint), r(count), z(count), p(count), q(count), diagonal(count);
      vector<vector<f32>> parts(threads, vector<f32>(count));
      // out = matrix x v, or the diagonal of the matrix
      auto multiply = [&](const vector<f32>& v, vector<f32>& out, bool only_diagonal) {
#pragma omp parallel num_threads(threads)
        {
          auto& mine = parts[omp_get_thread_num()];
          std::fill(mine.begin(), mine.end(), 0.f);
          for (auto& relations : same) {
#pragma omp for schedule(static) nowait
            for (size_t i = 0; i < relations.size(); i++) {
              const SameSheet& e = relations[i];
              const f32 w = std::min(1.f, e.weight / SC);
              if (only_diagonal) {
                mine[e.a] += w;
                mine[e.b] += w;
              } else {
                const f32 t = w * (v[e.a] - e.d * v[e.b]);
                mine[e.a] += t;
                mine[e.b] -= e.d * t;
              }
            }
          }
#pragma omp for schedule(static)
          for (int k = 0; k < windows; k++)
            for (int j = first[k]; j + 1 < first[k + 1]; j++) {
              const int a = order[j], b = order[j + 1];
              const f32 s = S[a].nz * S[b].nz + S[a].ny * S[b].ny + S[a].nx * S[b].nx < 0 ? -1 : 1;
              if (only_diagonal) {
                mine[a] += STACK;
                mine[b] += STACK;
              } else {
                const f32 t = STACK * (v[a] - s * v[b]);
                mine[a] += t;
                mine[b] -= s * t;
              }
            }
#pragma omp for schedule(static)
          for (int i = 0; i < count; i++) {
            f32 t = only_diagonal ? UH : UH * v[i];
            for (int c = 0; c < threads; c++) t += parts[c][i];
            out[i] = t;
          }
        }
      };
      multiply(o, diagonal, true);
      multiply(o, q, false);
      double rz = 0, rz_start;
      for (int i = 0; i < count; i++) {
        r[i] = UH * hint[i] - q[i];
        p[i] = z[i] = r[i] / diagonal[i];
        rz += (double)r[i] * z[i];
      }
      rz_start = rz;
      int iterations = 0;
      for (; iterations < 600 && rz > 1e-7 * rz_start; iterations++) {
        multiply(p, q, false);
        double pq = 0, rz_new = 0;
#pragma omp parallel for reduction(+ : pq) schedule(static)
        for (int i = 0; i < count; i++) pq += (double)p[i] * q[i];
        const f32 alpha = rz / pq;
#pragma omp parallel for reduction(+ : rz_new) schedule(static)
        for (int i = 0; i < count; i++) {
          o[i] += alpha * p[i];
          r[i] -= alpha * q[i];
          z[i] = r[i] / diagonal[i];
          rz_new += (double)r[i] * z[i];
        }
        const f32 beta = rz_new / rz;
        rz = rz_new;
#pragma omp parallel for schedule(static)
        for (int i = 0; i < count; i++) p[i] = z[i] + beta * p[i];
      }
      i64 turned = 0;
      for (int i = 0; i < count; i++) {
        orientation[i] = o[i] >= 0 ? 1 : -1;
        turned += std::fabs(S[i].outward) > 0.2f && S[i].outward * orientation[i] < 0;
      }
      say("outward side: %d steps; angle field and direction from the core disagree on %.2f%%, %.2f%% turned against the "
          "angle field",
          iterations, 100.0 * disagree / count, 100.0 * turned / count);
    }
  }

  auto crossing = [&](int a, int b) { return core.crossing(along[a], across[a], along[b], across[b]); };
  vector<Tension::Relation> against;  // where an unrolling says something else than the rule; r holds d for now
  i64 agreed = 0;
  {
    i64 conflicts = 0;
    for (auto& relations : same) {
      size_t m = 0;
      for (auto& e : relations) {
        if (e.d * orientation[e.a] * orientation[e.b] < 0) {
          conflicts++;
          continue;
        }
        e.d = crossing(e.a, e.b);
        if (voices) {
          f32 more = 0;
          std::array<f32, 9> other{};
          witnesses(e.a, e.b, SAY, [&](int d, f32 w) {
            if (d == e.d) more += w;
            else if (std::abs(d - e.d) <= 4) other[d - e.d + 4] += w;
          });
          agreed += more > 0;
          e.weight = cost.unit(e.weight / SC + more);
          for (int i = 0; i < 9; i++)
            if (other[i] > 0) against.push_back({e.a, e.b, 0, cost.unit(other[i]), cost.unit(other[i]), (int16_t)(e.d + i - 4)});
        }
        relations[m++] = e;
      }
      relations.resize(m);
      same_count += m;
    }
    say("%lld same-sheet relations, %lld with conflicting orientation left out", (long long)same_count,
        (long long)conflicts);
    if (voices) say("%d other unrollings: confirm %lld of these, %zu objections", voices, (long long)agreed, against.size());
  }

  // ==== 4. Steps from one sheetlet of a window to the next. The cost of a step is a sum of relations with two slopes.
  vector<Tension::Relation> steps;  // r holds d for now
  {
    steps.reserve(count + count / 8);
    Spacing usual;
    i64 counted = 0, folds = 0;
    for (int k = 0; k < windows; k++)
      for (int j = first[k]; j + 1 < first[k + 1]; j++)
        usual.add(S[order[j]], S[order[j + 1]].height - S[order[j]].height);
    usual.finish();
    Crowding crowding;
    if (const f32 weight = setting("TILT", 5); weight > 0) {
      for (int k = 0; k < windows; k++)
        for (int j = first[k]; j + 1 < first[k + 1]; j++) {
          const Sheetlet &p = S[order[j]], &q = S[order[j + 1]];
          if (p.spacings >= 0 && orientation[order[j]] == orientation[order[j + 1]])
            crowding.add(p, p.spacings,
                         Costs::odds(p.spacings, (q.height - p.height) / usual.at(p), std::min(p.support, q.support)));
        }
      crowding.finish(weight, setting("RHO_LOW", 0.97), setting("RHO", 1.05));
      say("tilt of the step odds by the local sheet count: %+.2f on average", crowding.mean);
    }
    for (int k = 0; k < windows; k++)
      for (int j = first[k]; j + 1 < first[k + 1]; j++) {
        const int a = order[j], b = order[j + 1], s = orientation[a], cut = crossing(a, b);
        const f32 support = std::min(S[a].support, S[b].support);
        if (orientation[b] != s) {
          if (s < 0) {  // the inner sides face each other: two flanks of one sheet at a crease
            const uint16_t v = cost.unit(cost.fold(support));
            steps.push_back({a, b, 0, v, v, (int16_t)cut});
            folds++;
          }
          continue;
        }
        const bool has_count = S[a].spacings >= 0;
        counted += has_count;
        std::array<f32, 5> below{}, above{};
        cost.step(S[a].spacings, (S[b].height - S[a].height) / usual.at(S[a]), support, has_count ? crowding.at(S[a]) : 0,
                  [&](int t, f32 lo, f32 hi) {
                    below[t] += lo;
                    above[t] += hi;
                  });
        if (voices)
          witnesses(a, b, ACROSS, [&](int d, f32 w) {
            const int t = (d - cut) * s;
            if (t < 0 || t > 4) return;  // it runs across the sheets here
            below[t] += w;
            above[t] += w;
          });
        for (int t = 0; t < 5; t++)
          if (below[t] > 0 || above[t] > 0) {
            f32 lo = below[t], hi = above[t];
            if (s < 0) std::swap(lo, hi);  // a -> b points inward
            steps.push_back({a, b, 0, cost.unit(lo), cost.unit(hi), (int16_t)(t * s + cut)});
          }
      }
    steps.insert(steps.end(), against.begin(), against.end());
    vector<Tension::Relation>().swap(against);
    say("%zu window steps, typical sheet distance %.1f voxels, %.1f%% with a sheet count, %lld across a fold",
        steps.size(), usual.all, 100.0 * counted / std::max(1, count - windows), (long long)folds);
  }

  // ==== 5. First guess. It only saves time: the solver reaches a global minimum from any start. The sheetlets of a
  // window are numbered one by one, and one offset per window is fitted to all same-sheet relations: least squares with
  // weights that are set anew from the residuals, sharper from round to round.
  bool have_guess = known;
  if (known) {
    say("first guess: the numbers of this run");
  } else if (const char* file = getenv("CHECKPOINT"); file && std::ifstream(file).good()) {
    have_guess = true;
    say("first guess left out, the checkpoint has labels");
  } else if (const char* folder = getenv("INIT")) {
    have_guess = true;
    for (int c = 0; c < chunks; c++) {
      const string prefix = argv[3 + c];
      auto l = read_all<Label>(string(folder) + "/" + prefix.substr(prefix.rfind('/') + 1) + ".lab");
      if (l.size() != id_of[c].size()) {
        have_guess = false;
        break;
      }
      for (size_t i = 0; i < l.size(); i++) guess[id_of[c][i]] = l[i][0];
    }
    say("first guess: %s %s", have_guess ? "labels of" : "no usable labels in", folder);
  }
  if (!have_guess) {
    vector<int> inside(count);  // number within the window
    for (int w = 0; w < windows; w++) {
      const int f = order[first[w]];
      for (int j = first[w]; j < first[w + 1]; j++) {
        const int i = order[j];
        inside[i] = j > first[w] ? inside[order[j - 1]] + orientation[i] : 0;
      }
      for (int j = first[w] + 1; j < first[w + 1]; j++) inside[order[j]] += crossing(f, order[j]);
    }
    struct Link {  // windows p and q want  offset[q] - offset[p] = d
      int p, q;
      f32 w;
      int d;
    };
    vector<Link> links;
    {
      vector<Link> t;
      for (auto& relations : same) {
        t.clear();
        for (auto& e : relations) {
          int p = window_of[e.a], q = window_of[e.b], d = e.d + inside[e.a] - inside[e.b];
          if (p == q) continue;
          if (p > q) {
            std::swap(p, q);
            d = -d;
          }
          t.push_back({p, q, e.weight / SC, d});
        }
        std::sort(t.begin(), t.end(),
                  [](const Link& a, const Link& b) { return std::tie(a.p, a.q, a.d) < std::tie(b.p, b.q, b.d); });
        const size_t z = links.size();
        for (auto& e : t) {  // equal links become one
          if (links.size() > z && links.back().p == e.p && links.back().q == e.q && links.back().d == e.d)
            links.back().w += e.w;
          else
            links.push_back(e);
        }
      }
    }
    const i64 m = links.size();
    vector<double> offset(windows, 0), r(windows), z(windows), p(windows), Ap(windows), diagonal(windows);
    vector<vector<double>> parts(threads, vector<double>(windows)), parts_diagonal(threads, vector<double>(windows));
    vector<f32> weight(m);
    int iterations = 0;
    double rz_start = 0;
    for (double sigma : {1e9, 4., 1., .5, .4}) {  // residuals above sigma lose their weight
      double rz = 0;
#pragma omp parallel num_threads(threads)
      {
        auto &mine = parts[omp_get_thread_num()], &mine_diagonal = parts_diagonal[omp_get_thread_num()];
        std::fill(mine.begin(), mine.end(), 0);
        std::fill(mine_diagonal.begin(), mine_diagonal.end(), 0);
#pragma omp for schedule(static)
        for (i64 i = 0; i < m; i++) {
          const Link& e = links[i];
          const double u = (offset[e.q] - offset[e.p] - e.d) / sigma, w = e.w / ((1 + u * u) * (1 + u * u)),
                       t = w * (e.d - offset[e.q] + offset[e.p]);
          weight[i] = w;
          mine[e.q] += t;
          mine[e.p] -= t;
          mine_diagonal[e.q] += w;
          mine_diagonal[e.p] += w;
        }
#pragma omp for schedule(static) reduction(+ : rz)
        for (int i = 0; i < windows; i++) {
          double b = -1e-6 * offset[i], a = 1e-6;
          for (int t = 0; t < threads; t++) {
            b += parts[t][i];
            a += parts_diagonal[t][i];
          }
          diagonal[i] = a;
          r[i] = b;
          z[i] = p[i] = b / a;
          rz += b * z[i];
        }
      }
      if (rz_start == 0) rz_start = rz;
      int it = 0;
      for (; it < 4000 && rz > 1e-4 * rz_start; it++) {  // conjugate gradients
        double pq = 0, rz_new = 0;
#pragma omp parallel num_threads(threads)
        {
          auto& mine = parts[omp_get_thread_num()];
          std::fill(mine.begin(), mine.end(), 0);
#pragma omp for schedule(static)
          for (i64 i = 0; i < m; i++) {
            const Link& e = links[i];
            const double t = weight[i] * (p[e.q] - p[e.p]);
            mine[e.q] += t;
            mine[e.p] -= t;
          }
#pragma omp for schedule(static) reduction(+ : pq)
          for (int i = 0; i < windows; i++) {
            double t = 1e-6 * p[i];
            for (int c = 0; c < threads; c++) t += parts[c][i];
            Ap[i] = t;
            pq += t * p[i];
          }
        }
        const double alpha = rz / pq;
#pragma omp parallel for reduction(+ : rz_new) schedule(static)
        for (int i = 0; i < windows; i++) {
          offset[i] += alpha * p[i];
          r[i] -= alpha * Ap[i];
          z[i] = r[i] / diagonal[i];
          rz_new += r[i] * z[i];
        }
        const double beta = rz_new / rz;
        rz = rz_new;
#pragma omp parallel for schedule(static)
        for (int i = 0; i < windows; i++) p[i] = z[i] + beta * p[i];
      }
      iterations += it;
    }
    // whole numbers: take off the common fraction first
    double sine = 0, cosine = 0;
    for (int i = 0; i < windows; i++) {
      sine += std::sin(2 * M_PI * offset[i]);
      cosine += std::cos(2 * M_PI * offset[i]);
    }
    const double fraction = std::atan2(sine, cosine) / (2 * M_PI);
    for (int i = 0; i < count; i++) guess[i] = inside[i] + (int)std::lrint(offset[window_of[i]] - fraction);
    say("first guess: %lld links between windows, %d solver steps", (long long)m, iterations);
  }

  // ==== 6. Optional prior: <chunk>.pri, two float32 per sheetlet = wanted number (any fraction) and weight, for
  // example from another method or from annotations. Cost: weight x |k - wanted|. A wanted number is a relation to a
  // "ground" node of number 0. There is one ground node per cell of 2 x 2 x 2 windows, and strong relations between
  // neighbouring ground nodes hold them all at one level.
  vector<std::array<f32, 2>> prior;
  for (int c = 0; c < chunks; c++) {
    auto p = read_all<std::array<f32, 2>>(string(argv[3 + c]) + ".pri");
    if (p.empty()) continue;
    if (prior.empty()) prior.assign(count, {0, 0});
    for (size_t i = 0; i < std::min(p.size(), id_of[c].size()); i++)
      if (p[i][1] > prior[id_of[c][i]][1]) prior[id_of[c][i]] = p[i];
  }
  vector<int> node_of, ground;  // with a prior: sheetlet -> node of the solver, and the ground nodes
  int nodes = count;
  auto node = [&](int i) { return node_of.empty() ? i : node_of[i]; };
  if (!prior.empty()) {
    double sum = 0, weights = 0;
    for (int i = 0; i < count; i++) {
      sum += prior[i][1] * (prior[i][0] - guess[i]);
      weights += prior[i][1];
    }
    const int shift = weights > 0 ? (int)lround(sum / weights) : 0;  // moves the first guess to the level of the prior
    node_of.resize(count);
    vector<uint32_t> node_code;
    vector<int> node_guess;
    for (int i = 0; i < count; i++) {
      node_of[i] = node_guess.size();
      node_guess.push_back(guess[i] + shift);
      node_code.push_back(code[i]);
      if (i + 1 == count || code[i + 1] >> 3 != code[i] >> 3) {
        ground.push_back(node_guess.size());
        node_guess.push_back(0);
        node_code.push_back(code[i]);
      }
    }
    guess.swap(node_guess);
    code.swap(node_code);
    nodes = guess.size();
    say("prior for %.1f%% of the sheetlets, %zu ground nodes",
        100.0 * std::count_if(prior.begin(), prior.end(), [](const std::array<f32, 2>& p) { return p[1] > 0; }) / count,
        ground.size());
  }

  // ==== 7. Exact minimum: blocks of 2^BASE windows first, then joined two by two (tl_tension.h).
  vector<Sheetlet>().swap(S);  // give the memory back first
  vector<int16_t>().swap(heard);
  vector<f32>().swap(along);
  vector<f32>().swap(across);
  vector<int>().swap(window_of);
  vector<int>().swap(order);
  vector<int>().swap(first);
  Tension solver(nodes);
  solver.label.swap(guess);
  vector<int>().swap(guess);
  vector<Tension::Relation> extra;  // relations of the prior and of the marks
  if (!prior.empty()) {
    // the cost against a wanted value between two whole numbers is the sum of two relations
    size_t g = 0;
    for (int i = 0; i < count; i++) {
      while (ground[g] < node_of[i]) g++;
      const f32 u = prior[i][1] * SC, whole = std::floor(prior[i][0]), f = prior[i][0] - whole;
      const int a = lround(u * (1 - f)), b = lround(u * f);
      if (a > 0) extra.push_back(solver.relation(ground[g], node_of[i], (int)whole, a, a));
      if (b > 0) extra.push_back(solver.relation(ground[g], node_of[i], (int)whole + 1, b, b));
    }
    // neighbouring ground nodes, also the next one along the curve, stay level
    std::unordered_map<uint32_t, int> cell;
    for (int v : ground) cell[code[v] >> 3] = v;
    auto neighbour = [](uint32_t c, int axis) {  // adds 1 to one coordinate of an interleaved code
      const uint32_t m = 0x09249249u << axis;
      return (((c | ~m) + (1u << axis)) & m) | (c & ~m);
    };
    for (size_t i = 0; i < ground.size(); i++) {
      if (i) extra.push_back(solver.relation(ground[i - 1], ground[i], 0, 65535, 65535));
      for (int axis = 0; axis < 3; axis++) {
        auto it = cell.find(neighbour(code[ground[i]] >> 3, axis));
        if (it != cell.end()) extra.push_back(solver.relation(ground[i], it->second, 0, 65535, 65535));
      }
    }
  }
  size_t fresh = 0;  // the state of START does not know the relations in `extra` from here on
  if (const char* file = getenv("MARKS")) {
    const i64 known = getenv("KNOWN") ? atoll(getenv("KNOWN")) : 0;
    std::unordered_map<int, int> chunk_of;
    for (int c = 0; c < chunks; c++) {
      const string name = argv[3 + c];
      chunk_of[atoi(name.c_str() + name.find_last_of("/c") + 1)] = c;
    }
    i64 used = 0, elsewhere = 0, place = 0;
    for (const Mark& m : read_all<Mark>(file)) {
      if (known && place == known) fresh = extra.size();
      place++;
      auto p = chunk_of.find(m.chunk_a), q = chunk_of.find(m.chunk_b);
      if (p == chunk_of.end() || q == chunk_of.end()) {  // a run in parts: the other end lies in another part
        elsewhere++;
        continue;
      }
      const auto &A = id_of[p->second], &B = id_of[q->second];
      if (m.a < 0 || m.b < 0 || m.a >= (int)A.size() || m.b >= (int)B.size()) {
        fprintf(stderr, "%s does not belong to this run\n", file);
        return 1;
      }
      const uint16_t w = cost.unit(m.weight);
      if (A[m.a] == B[m.b] || !w) continue;
      extra.push_back(solver.relation(node(A[m.a]), node(B[m.b]), m.d, w, w));
      used++;
    }
    if (known && place <= known) fresh = extra.size();
    say("%lld relations from marks, %lld to other parts of the roll left out", (long long)used, (long long)elsewhere);
  }
  // Relations are sorted by their first node: same_of[i] relations along the sheet, then the steps, then the others.
  vector<uint16_t> same_of(nodes, 0);
  {
    vector<int> at(nodes + 1, 0);
    for (auto& relations : same)
      for (auto& e : relations) {
        const int a = node(e.a);
        same_of[a]++;
        at[a + 1]++;
      }
    for (auto& e : steps) at[node(e.a) + 1]++;
    for (auto& e : extra) at[e.a + 1]++;
    for (int i = 0; i < nodes; i++) at[i + 1] += at[i];
    // Room for marks: a count that holds all the way round a whole scroll brings 300,000 relations. Only used room costs memory.
    if (getenv("LIVE")) solver.relations.reserve((size_t)at[nodes] + 20000000);
    solver.relations.resize(at[nodes]);
    for (auto& relations : same) {
      for (auto& e : relations) {
        const int a = node(e.a);
        solver.relations[at[a]++] = solver.relation(a, node(e.b), e.d, e.weight, e.weight);
      }
      vector<SameSheet>().swap(relations);
    }
    for (auto& e : steps) {
      e.a = node(e.a);
      e.b = node(e.b);
      e.r = solver.label[e.b] - solver.label[e.a] - e.r;
      solver.relations[at[e.a]++] = e;
    }
    for (size_t i = 0; i < extra.size(); i++) {
      const auto& e = extra[i];
      if (i >= fresh) solver.added.push_back(at[e.a]);
      solver.relations[at[e.a]++] = e;
    }
    std::sort(solver.added.begin(), solver.added.end());
  }
  const size_t step_count = steps.size();
  vector<Tension::Relation>().swap(steps);
  vector<Tension::Relation>().swap(extra);
  const double cost_before = solver.energy() / SC, t1 = omp_get_wtime();
  if (const char* file = getenv("CHECKPOINT")) {
    solver.checkpoint = file;
    stop_flag = &solver.stop;
    signal(SIGTERM, [](int) { *stop_flag = true; });
    signal(SIGINT, [](int) { *stop_flag = true; });
  }
  if (const char* file = getenv("START")) solver.start = file;
  solver.every = setting("EVERY", 300);
  if (!solver.solve(code, (int)setting("BASE", 9), setting("TALK", 0) != 0)) {
    say("stopped from outside; start again with the same settings to go on from %s", solver.checkpoint.c_str());
    return 3;
  }
  const double t2 = omp_get_wtime();
  const bool proven = solver.optimal();
  if (const char* file = getenv("KEEP"); file && !solver.keep(file)) say("cannot write %s", file);
  if (const char* folder = getenv("LIVE")) {
    say("%s; waiting for marks", proven ? "proven minimum" : "NOT OPTIMAL");
    if (!live(solver, id_of, argv + 3, cost, folder)) return 4;
  }
  const double cost_after = solver.energy() / SC;
  auto along_the_sheets = [&](auto&& f) {  // f(relation) for all same-sheet relations
    size_t i = 0;
    for (int a = 0; a < nodes; a++) {
      for (int c = 0; c < same_of[a]; c++) f(solver.relations[i++]);
      while (i < solver.relations.size() && solver.relations[i].a == a) i++;
    }
  };
  double same_weight = 0, broken_weight = 0;
  along_the_sheets([&](const Tension::Relation& e) {
    same_weight += e.hi;
    if (e.r) broken_weight += e.hi;
  });
  say("%s: cost %.0f -> %.0f, %d set moves, %lld paths, %.0f s; broken same-sheet weight %.2f%%",
      proven ? "proven minimum" : "NOT OPTIMAL", cost_before, cost_after, solver.moves, (long long)solver.paths,
      t2 - t1, 100 * broken_weight / std::max(same_weight, 1e-30));

  // ==== 8. Output. Confidence = share of the same-sheet weight at a sheetlet that agrees with its number.
  if (!ground.empty()) {
    const int level = solver.label[ground[0]];
    i64 off = 0;
    for (int v : ground) off += solver.label[v] != level;
    if (off) say("warning: %lld ground nodes left their level", (long long)off);
  }
  vector<f32> weight(nodes, 0), agreeing(nodes, 0);
  along_the_sheets([&](const Tension::Relation& e) {
    weight[e.a] += e.hi;
    weight[e.b] += e.hi;
    if (!e.r) {
      agreeing[e.a] += e.hi;
      agreeing[e.b] += e.hi;
    }
  });
  int lowest = 1 << 30, highest = -lowest;
  const int base = ground.empty() ? 0 : solver.label[ground[0]];
  for (int i = 0; i < count; i++) {
    const int v = solver.label[node(i)] - base;
    lowest = std::min(lowest, v);
    highest = std::max(highest, v);
  }
  for (int c = 0; c < chunks; c++) {
    const auto& id = id_of[c];
    vector<Label> out(id.size());
    for (size_t i = 0; i < id.size(); i++) {
      const int s = id[i], j = node(s);
      out[i] = {solver.label[j] - base, orientation[s], weight[j] > 0 ? (int)lround(1000 * agreeing[j] / weight[j]) : 0,
                0};
    }
    if (!write_labels(string(argv[3 + c]) + ".lab", out)) {
      fprintf(stderr, "cannot write %s.lab\n", argv[3 + c]);
      return 1;
    }
  }
  FILE* f = fopen(argv[2], "w");
  if (!f) {
    fprintf(stderr, "cannot write %s\n", argv[2]);
    return 1;
  }
  fprintf(f,
          "{\"sheetlets\": %d, \"relations\": %lld, \"steps\": %zu, \"cost\": %.1f, \"proven_minimum\": %s, "
          "\"same_violated_pct\": %.3f, \"label_min\": %d, \"label_max\": %d, \"chirality\": %d, \"seconds\": %.0f}\n",
          count, (long long)same_count, step_count, cost_after, proven ? "true" : "false",
          100 * broken_weight / std::max(same_weight, 1e-30), lowest, highest, core.chirality, omp_get_wtime() - start_time);
  fclose(f);
  say("numbers %d..%d written", lowest, highest);
  return 0;
}
