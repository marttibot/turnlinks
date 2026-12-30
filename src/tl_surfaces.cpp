// tl_surfaces.cpp : the smooth field behind the surfaces of a numbered scroll.  Part of TurnLinks, MIT licence.
//
// Every numbered point of a sheet says which value a field U should have there: its turn, plus the part of a turn round
// the core since the numbering cut. U grows evenly along the sheet and by one from sheet to sheet, so it is smooth
// everywhere but at the core. This program finds the smooth field that fits all the points at once:
//     minimum of  sum w (U(p) - u)^2  +  the bending of U, which counts most along the sheets
// U is a cubic B-spline on a regular grid (Unser 1999). The minimum is
// found with conjugate gradients. Turn k is then the surface  U - part of a turn = k:  closed, and never through its
// neighbour, because U has one value at every place.
//
// A library for tl_surfaces.py. All positions are voxels of the surface level, z y x.
#include <omp.h>

#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <vector>

using f32 = float;
using i64 = int64_t;
using std::vector;

struct Grid {
  i64 nz, ny, nx;
  i64 size() const { return nz * ny * nx; }
};

// Weights of the four control points round a place that lies the part f behind the second one, and their slopes.
static inline void weights(f32 f, f32* w) {
  const f32 g = 1 - f;
  w[0] = g * g * g / 6;
  w[3] = f * f * f / 6;
  w[1] = (3 * f * f * f - 6 * f * f + 4) / 6;
  w[2] = 1 - w[0] - w[1] - w[3];
}
static inline void slopes(f32 f, f32* w) {
  const f32 g = 1 - f;
  w[0] = -g * g / 2;
  w[3] = f * f / 2;
  w[1] = (3 * f * f - 4 * f) / 2;
  w[2] = -w[0] - w[1] - w[3];
}

// A place in units of the grid (1 = second control point), taken apart
struct Cell {
  i64 i, j, k;
  f32 z[4], y[4], x[4];
  Cell(const Grid& g, const f32* c) {
    i = std::min((i64)c[0], g.nz - 3), j = std::min((i64)c[1], g.ny - 3), k = std::min((i64)c[2], g.nx - 3);
    weights(c[0] - i, z), weights(c[1] - j, y), weights(c[2] - k, x);
  }
  i64 row(const Grid& g, int a, int b) const { return ((i + a - 1) * g.ny + j + b - 1) * g.nx + k - 1; }
};

static inline f32 value(const Grid& g, const f32* u, const f32* place) {
  const Cell c(g, place);
  f32 sum = 0;
  for (int a = 0; a < 4; a++)
    for (int b = 0; b < 4; b++) {
      const f32* r = u + c.row(g, a, b);
      sum += c.z[a] * c.y[b] * (c.x[0] * r[0] + c.x[1] * r[1] + c.x[2] * r[2] + c.x[3] * r[3]);
    }
  return sum;
}

static inline void spread(const Grid& g, f32* out, const f32* place, f32 v, bool squared) {
  Cell c(g, place);
  if (squared)
    for (f32* w : {c.z, c.y, c.x})
      for (int a = 0; a < 4; a++) w[a] *= w[a];
  for (int a = 0; a < 4; a++)
    for (int b = 0; b < 4; b++) {
      f32* r = out + c.row(g, a, b);
      const f32 w = v * c.z[a] * c.y[b];
      for (int d = 0; d < 4; d++) r[d] += w * c.x[d];
    }
}

// The points are sorted by the plane of their cell: first[z] .. first[z + 1]. A point writes into four planes, so every
// fourth plane can be done at the same time.
template <class Do>
static void every_point(const Grid& g, const i64* first, const f32* weight, Do&& work) {
  for (int colour = 0; colour < 4; colour++)
#pragma omp parallel for schedule(dynamic, 1)
    for (i64 z = colour; z < g.nz; z += 4)
      for (i64 i = first[z]; i < first[z + 1]; i++)
        if (weight[i] > 0) work(i);
}

// The bending of the field: out += D' M D u, where D are the second differences at every node. Along a sheet the field has
// to be smooth, or a wrong number would dent it; across the sheets it may bend, because their distance changes. So the
// second differences are turned into the directions z, t (along the sheet) and n (across it), and have weights of their own:
// along[0] for zz, zt, tt, along[1] for tn and zn, along[2] for nn. side = the direction n in the plane at every node,
// y and x as 1/127, or no array: then all weights are along[0]. flat = size of a cell in the plane / its height.
// along[3] is the small weight of the slope itself, as in a soap film: such a surface has no hills and hollows of its own
// where there are no points. (The slope counts from that of a coarser field, see surf_solve.)
struct Bending {
  const f32* along;
  const int8_t* side;
  f32 flat;
};
static void bend(const Grid& g, const f32* u, f32* out, const Bending& b) {
  const i64 n = g.nx, Z = g.nx * g.ny;
  const f32 T = b.along[0], M = b.side ? 2 * b.along[1] : 2 * T, N = b.side ? b.along[2] : T, S = b.along[3], hz = b.flat, hzz = hz * hz;
  for (int colour = 0; colour < 3; colour++)  // a node writes into the planes above and below
#pragma omp parallel
  {
    vector<f32> room(9 * (n + 2), 0.f);  // one row of what every node gives back, with a zero at both ends
    f32* w[9];
    for (int k = 0; k < 9; k++) w[k] = room.data() + k * (n + 2) + 1;
    f32 *a = w[0], *d = w[1], *e = w[2], *f = w[3], *h = w[4], *k = w[5], *pz = w[6], *py = w[7], *px = w[8];
#pragma omp for schedule(static)
    for (i64 z = 1 + colour; z < g.nz - 1; z += 3)
      for (i64 y = 1; y < g.ny - 1; y++) {
        const f32 *c = u + z * Z + y * n, *up = c + Z, *lo = c - Z, *hi = c + n, *be = c - n;
        const int8_t* side = b.side ? b.side + 2 * (z * Z + y * n) : nullptr;
#pragma omp simd
        for (i64 x = 1; x < n - 1; x++) {
          const f32 zz = hzz * (up[x] - 2 * c[x] + lo[x]), yy = hi[x] - 2 * c[x] + be[x], xx = c[x + 1] - 2 * c[x] + c[x - 1];
          const f32 yx = 0.25f * (hi[x + 1] - hi[x - 1] - be[x + 1] + be[x - 1]);
          const f32 zy = 0.25f * hz * (up[x + n] - up[x - n] - lo[x + n] + lo[x - n]), zx = 0.25f * hz * (up[x + 1] - up[x - 1] - lo[x + 1] + lo[x - 1]);
          const f32 ny = side ? side[2 * x] / 127.f : 1.f, nx = side ? side[2 * x + 1] / 127.f : 0.f;
          const f32 nn = N * (ny * ny * yy + nx * nx * xx + 2 * ny * nx * yx), tt = T * (nx * nx * yy + ny * ny * xx - 2 * ny * nx * yx);
          const f32 tn = M * (ny * nx * (xx - yy) + (ny * ny - nx * nx) * yx), zn = M * (ny * zy + nx * zx), zt = 2 * T * (ny * zx - nx * zy);
          a[x] = hzz * T * zz;
          d[x] = ny * ny * nn + nx * nx * tt - ny * nx * tn;
          e[x] = nx * nx * nn + ny * ny * tt + ny * nx * tn;
          f[x] = 0.25f * (2 * ny * nx * (nn - tt) + (ny * ny - nx * nx) * tn);
          h[x] = 0.25f * hz * (ny * zn - nx * zt);
          k[x] = 0.25f * hz * (nx * zn + ny * zt);
          pz[x] = S * hzz * (up[x] - c[x]), py[x] = S * (hi[x] - c[x]), px[x] = S * (c[x + 1] - c[x]);
        }
        // and back to the nodes around, row by row
        f32* o = out + z * Z + y * n;
#pragma omp simd
        for (i64 x = 0; x < n; x++) o[x + Z] += a[x] + pz[x] + k[x - 1] - k[x + 1];
#pragma omp simd
        for (i64 x = 0; x < n; x++) o[x - Z] += a[x] - k[x - 1] + k[x + 1];
#pragma omp simd
        for (i64 x = 0; x < n; x++) o[x + n] += d[x] + py[x] + f[x - 1] - f[x + 1];
#pragma omp simd
        for (i64 x = 0; x < n; x++) o[x - n] += d[x] - f[x - 1] + f[x + 1];
#pragma omp simd
        for (i64 x = 0; x < n; x++) o[x] += e[x - 1] + e[x + 1] + px[x - 1] - pz[x] - py[x] - px[x] - 2 * (a[x] + d[x] + e[x]);
#pragma omp simd
        for (i64 x = 0; x < n; x++) o[x + Z + n] += h[x], o[x - Z - n] += h[x];
#pragma omp simd
        for (i64 x = 0; x < n; x++) o[x + Z - n] -= h[x], o[x - Z + n] -= h[x];
      }
  }
}

// ---------------------------------------------------------------- curves
// One scan plane of the field. running() is U minus the part of a turn since the cut; its slope points outward.
struct Plane {
  Grid g;
  const f32* u;
  const double *low, *cell;  // first corner and size of the cells
  double z, core_y, core_x, cos_cut, sin_cut, sense;
  double running(double y, double x, double& dy, double& dx, double& part) const {
    auto at = [&](double v, int axis, i64 n) { return (f32)std::min(std::max((v - low[axis]) / cell[axis] + 1, 1.0), n - 2.001); };
    const f32 place[3] = {at(z, 0, g.nz), at(y, 1, g.ny), at(x, 2, g.nx)};
    const Cell c(g, place);
    f32 sy[4], sx[4];
    slopes(place[1] - c.j, sy), slopes(place[2] - c.k, sx);
    double v = 0;
    dy = dx = 0;
    for (int a = 0; a < 4; a++)
      for (int b = 0; b < 4; b++) {
        const f32* r = u + c.row(g, a, b);
        const double t = c.x[0] * r[0] + c.x[1] * r[1] + c.x[2] * r[2] + c.x[3] * r[3];
        v += c.z[a] * c.y[b] * t;
        dy += c.z[a] * sy[b] * t;
        dx += c.z[a] * c.y[b] * (sx[0] * r[0] + sx[1] * r[1] + sx[2] * r[2] + sx[3] * r[3]);
      }
    const double Y = y - core_y, X = x - core_x, r2 = Y * Y + X * X + 1e-9;
    part = std::atan2(-sin_cut * X + cos_cut * Y, cos_cut * X + sin_cut * Y) / (2 * M_PI);
    if (part < 0) part += 1;
    dy = dy / cell[1] - sense * X / r2 / (2 * M_PI);
    dx = dx / cell[2] + sense * Y / r2 / (2 * M_PI);
    return v - sense * part;
  }
};

extern "C" {

void surf_evaluate(i64 nz, i64 ny, i64 nx, const f32* u, i64 count, const f32* place, f32* out) {
  const Grid g{nz, ny, nx};
#pragma omp parallel for schedule(static)
  for (i64 i = 0; i < count; i++) out[i] = value(g, u, place + 3 * i);
}

// Places where the field does not rise outward: at every node with check = 1 the running number is compared 3 voxels further
// in and further out in the direction `side`. Where it rises by less than `least` per voxel, and at every node with
// check = 2, the two places are written down, and the rise that U should have between them: at least `wanted` per voxel.
// Returns their number, sorted by planes: first[z] .. first[z + 1].
i64 surf_flat(i64 nz, i64 ny, i64 nx, const f32* u, const double* low, const double* cell, const int8_t* side, const uint8_t* check, const double* core_y,
               const double* core_x, double cut, double sense, double least, double wanted, i64 most, f32* outer, f32* inner, f32* rise, i64* first) {
  const double reach = 3;
  vector<vector<std::array<f32, 7>>> found(nz);
#pragma omp parallel for schedule(dynamic, 1)
  for (i64 i = 1; i < nz - 2; i++) {
    const double z = low[0] + (i - 1) * cell[0];
    const Plane plane{{nz, ny, nx}, u, low, cell, z, core_y[i], core_x[i], std::cos(cut), std::sin(cut), sense};
    for (i64 j = 2; j < ny - 3; j++)
      for (i64 k = 2; k < nx - 3; k++) {
        const i64 at = (i * ny + j) * nx + k;
        if (!check[at]) continue;
        const double y = low[1] + (j - 1) * cell[1], x = low[2] + (k - 1) * cell[2], my = reach * side[2 * at] / 127, mx = reach * side[2 * at + 1] / 127;
        double dy, dx, a, b;
        const double out = plane.running(y + my, x + mx, dy, dx, a), in = plane.running(y - my, x - mx, dy, dx, b);
        double round_core = a - b;  // the part of a turn between the two places
        round_core -= std::round(round_core);
        const double got = out + sense * a - in - sense * b - sense * round_core;
        if (check[at] == 2 || got < 2 * reach * least)
          found[i].push_back({(f32)i, (f32)(j + my / cell[1]), (f32)(k + mx / cell[2]), (f32)i, (f32)(j - my / cell[1]), (f32)(k - mx / cell[2]),
                              (f32)(std::max(2 * reach * wanted, got) + sense * round_core)});
      }
  }
  i64 n = 0;
  for (i64 i = 0; i < nz; i++) {
    first[i] = n;
    for (auto& e : found[i])
      if (n < most) {
        for (int c = 0; c < 3; c++) outer[3 * n + c] = e[c], inner[3 * n + c] = e[3 + c];
        rise[n++] = e[6];
      }
  }
  first[nz] = n;
  return n;
}

// Conjugate gradients from the u that is there. Returns the number of steps; left = the part of the residual that remains.
// The arrays at the end are pairs of places in one plane between which U should rise by `rise` (surf_flat), with the weight
// `firm`, and a coarser field: where there are no points, U takes over its slope.
int surf_solve(i64 nz, i64 ny, i64 nx, f32* u, const i64* first, const f32* place, const f32* weight, const f32* wanted, const f32* along,
                const int8_t* side, double flat, int steps, double enough, double* left, const i64* first_pair, const f32* outer, const f32* inner,
                const f32* rise, double firm, const f32* coarse) {
  const Grid g{nz, ny, nx};
  const i64 n = g.size();
  const Bending bending{along, side, (f32)flat};
  const vector<f32> weight_pair(first_pair[nz], (f32)firm);
  auto pairs = [&](const f32* v, f32* out, bool with_rise) {
    every_point(g, first_pair, weight_pair.data(), [&](i64 i) {
      const f32 off = (f32)firm * (value(g, v, outer + 3 * i) - value(g, v, inner + 3 * i) - (with_rise ? rise[i] : 0));
      spread(g, out, outer + 3 * i, off, false), spread(g, out, inner + 3 * i, -off, false);
    });
  };
  vector<f32> r(n), p(n), q(n), scale(n);  // scale = 1 / diagonal of the matrix
  every_point(g, first, weight, [&](i64 i) { spread(g, scale.data(), place + 3 * i, weight[i], true); });
  every_point(g, first, weight, [&](i64 i) { spread(g, r.data(), place + 3 * i, weight[i] * (value(g, u, place + 3 * i) - wanted[i]), false); });
  bend(g, u, r.data(), bending);
  const f32 slope_only[4] = {0, 0, 0, along[3]};
  bend(g, coarse, q.data(), {slope_only, nullptr, (f32)flat});
#pragma omp parallel for
  for (i64 i = 0; i < n; i++) r[i] -= q[i];
  pairs(u, r.data(), true);
  every_point(g, first_pair, weight_pair.data(), [&](i64 i) { spread(g, scale.data(), outer + 3 * i, (f32)firm, true), spread(g, scale.data(), inner + 3 * i, (f32)firm, true); });
  const f32 own = along[0] * (6 * (f32)std::pow(flat, 4) + 7) + 6 * (side ? along[2] : along[0]) + 6 * along[3];
  double rz = 0;
#pragma omp parallel for reduction(+ : rz)
  for (i64 i = 0; i < n; i++) {
    scale[i] = 1 / (scale[i] + own);
    r[i] = -r[i];
    p[i] = scale[i] * r[i];
    rz += (double)r[i] * p[i];
  }
  const double start = rz + 1e-30;
  int k = 0;
  for (; k < steps && rz > enough * enough * start; k++) {
    std::fill(q.begin(), q.end(), 0.f);
    every_point(g, first, weight, [&](i64 i) { spread(g, q.data(), place + 3 * i, weight[i] * value(g, p.data(), place + 3 * i), false); });
    bend(g, p.data(), q.data(), bending);
    pairs(p.data(), q.data(), false);
    double pq = 0, next = 0;
#pragma omp parallel for reduction(+ : pq)
    for (i64 i = 0; i < n; i++) pq += (double)p[i] * q[i];
    const f32 a = rz / pq;
#pragma omp parallel for reduction(+ : next)
    for (i64 i = 0; i < n; i++) {
      u[i] += a * p[i];
      r[i] -= a * q[i];
      next += (double)r[i] * scale[i] * r[i];
    }
    const f32 b = next / rz;
    rz = next;
#pragma omp parallel for
    for (i64 i = 0; i < n; i++) p[i] = scale[i] * r[i] + b * p[i];
  }
  *left = std::sqrt(rz / start);
  return k;
}

// Outside the roll (inside = 0) U goes on from the edge of the roll in every plane: at every place the lowest value that can
// be reached from the edge if U rises by `rise` per voxel (fast sweeping, Zhao 2005). So U has no hills there, and a
// turn that is torn off finds its way round to the place where its sheet begins again.
void surf_around(i64 nz, i64 ny, i64 nx, f32* u, const uint8_t* inside, double hy, double hx, double rise) {
#pragma omp parallel for schedule(dynamic, 4)
  for (i64 k = 0; k < nz; ++k) {
    f32* v = u + k * ny * nx;
    const uint8_t* in = inside + k * ny * nx;
    const f32 far = 1e30f;
    for (i64 i = 0; i < ny * nx; ++i)
      if (!in[i]) v[i] = far;
    const double wy = 1 / (hy * hy), wx = 1 / (hx * hx);
    for (int round = 0; round < 60; ++round) {
      bool changed = false;
      for (int way = 0; way < 4; ++way)
        for (i64 a = 0; a < ny; ++a)
          for (i64 b = 0; b < nx; ++b) {
            const i64 y = way & 1 ? ny - 1 - a : a, x = way & 2 ? nx - 1 - b : b, i = y * nx + x;
            if (in[i]) continue;
            const double p = std::min(y ? v[i - nx] : far, y + 1 < ny ? v[i + nx] : far), q = std::min(x ? v[i - 1] : far, x + 1 < nx ? v[i + 1] : far);
            double best = std::min(p + rise * hy, q + rise * hx);
            if (p < far && q < far) {  // from both directions at once
              const double m = (p * wy + q * wx) / (wy + wx), d = rise * rise - (p - q) * (p - q) * wy * wx / (wy + wx);
              if (d > 0 && m + std::sqrt(d / (wy + wx)) > std::max(p, q)) best = std::min(best, m + std::sqrt(d / (wy + wx)));
            }
            if (best < v[i] - 1e-3) v[i] = best, changed = true;
          }
      if (!changed) break;
    }
  }
}

// Where do the turns first .. first + turns - 1 leave the cut? For every plane and turn the distance from the core, or -1.
void surf_starts(i64 nz, i64 ny, i64 nx, const f32* u, const double* low, const double* cell, i64 planes, const double* z, const double* core_y,
            const double* core_x, double cut, double sense, double far, i64 first, i64 turns, f32* out) {
#pragma omp parallel for schedule(dynamic, 4)
  for (i64 p = 0; p < planes; p++) {
    const Plane plane{{nz, ny, nx}, u, low, cell, z[p], core_y[p], core_x[p], std::cos(cut), std::sin(cut), sense};
    f32* o = out + p * turns;
    std::fill(o, o + turns, -1.f);
    double dy, dx, part, before = 1e30;
    const double a = cut + 1e-4, s = std::sin(a), c = std::cos(a), step = 0.5;
    for (double r = 2; r < far; r += step) {
      double w = plane.running(core_y[p] + r * s, core_x[p] + r * c, dy, dx, part);
      if (part > 0.5) w += sense;  // just before the cut instead of just after it
      if (w > before)
        for (i64 k = std::max(first, (i64)std::ceil(before)); k <= std::floor(w) && k < first + turns; k++)
          if (o[k - first] < 0) o[k - first] = r - step * (w - k) / (w - before);
      before = w;
    }
  }
}

// Turn k in one plane, once round the core from the cut to the cut in the direction of growing angle: points (y, x) at most
// `step` voxels apart, nearer to each other in sharp folds. Returns their number, 0 if the curve does not come back. The
// field can be flat or fall outward for a stretch. There the curve goes on in its direction and bends back afterwards.
i64 surf_trace(i64 nz, i64 ny, i64 nx, const f32* u, const double* low, const double* cell, double z, double core_y, double core_x, double cut, double sense,
                double k, double start, double step, const uint8_t* roll, i64 rows, i64 columns, const double* at, i64 most, f32* out) {
  const Plane plane{{nz, ny, nx}, u, low, cell, z, core_y, core_x, std::cos(cut), std::sin(cut), sense};
  const double RISE = 0.004;  // of a turn per voxel: below this the field says nothing
  const double SMALL = 0.2, BEND = 0.6;  // voxels, the shortest step; radians, the sharpest bend of one step
  const double FAR = 8, LONG = 100;      // voxels: a curve that is so far from its value for so long, in the roll, has lost its way
  auto in_roll = [&](double y, double x) {
    const i64 j = (i64)std::floor((y - at[0]) / at[2]), i = (i64)std::floor((x - at[1]) / at[3]);
    return j >= 0 && i >= 0 && j < rows && i < columns && roll[j * columns + i];
  };
  double y = core_y + start * std::sin(cut + 1e-4), x = core_x + start * std::cos(cut + 1e-4), dy, dx, part;
  double turned = 0;  // how far round the core the curve has come. In a fold at the cut it can fall below 0 for a while
  auto unwrap = [&] { return turned + std::remainder(part - turned, 1.0); };
  auto onto = [&](double& y, double& x, double most) {  // moves a place onto the curve, if it is nearer than `most`
    double moved = 0;
    for (int i = 0; i < 8; i++) {
      double off = plane.running(y, x, dy, dx, part) - k;
      off += sense * (part - unwrap());
      const double steep = dy * dy + dx * dx;
      if (steep < RISE * RISE) return false;
      if (std::fabs(off) < 1e-3) return true;
      const double my = -off * dy / steep, mx = -off * dx / steep;
      if ((moved += std::hypot(my, mx)) > most) return false;
      y += my, x += mx;
    }
    return false;
  };
  onto(y, x, 3);
  double way = dy * dy + dx * dx > RISE * RISE ? std::atan2(dx, -dy) : cut + M_PI / 2;  // outward is to the right of it (y x: growing angle)
  double ahead = step, astray = 0;  // how long the curve has been off its value by now
  out[0] = y, out[1] = x;
  for (i64 n = 1; n < most; n++) {
    double ny_, nx_, turn;
    for (;; ahead = std::max(ahead / 2, SMALL)) {
      ny_ = y + ahead * std::sin(way), nx_ = x + ahead * std::cos(way);
      const bool there = onto(ny_, nx_, 0.6 * ahead);
      turn = std::remainder(std::atan2(dx, -dy) - way, 2 * M_PI);
      if (there && std::fabs(turn) < BEND) {
        astray = 0;
        break;
      }
      if (ahead > SMALL) continue;
      ahead = 0.5;  // the field says nothing here, or the curve has left its place: straight on, and slowly back
      ny_ = y + ahead * std::sin(way), nx_ = x + ahead * std::cos(way);
      const double oy = -std::cos(way), ox = std::sin(way), off = plane.running(ny_, nx_, dy, dx, part) - k + sense * (part - unwrap());
      const double rise = dy * oy + dx * ox;
      if (in_roll(ny_, nx_)) astray = std::fabs(off) > std::max(0.75, FAR * std::hypot(dy, dx)) ? astray + ahead : 0;
      if (astray > LONG) return 0;
      turn = 0;
      if (rise > RISE) {
        const double m = std::min(std::max(-off / rise, -0.25), 0.25);
        ny_ += m * oy, nx_ += m * ox;
        turn = std::min(std::max(std::remainder(std::atan2(dx, -dy) - way, 2 * M_PI), -0.15), 0.15);
      }
      break;
    }
    y = ny_, x = nx_, way += turn, ahead = std::min(step, 1.6 * ahead);
    out[2 * n] = y, out[2 * n + 1] = x;
    const double now = unwrap();
    if (now >= 1) {  // once round: the last point is put onto the cut
      const double f = (1 - turned) / (now - turned + 1e-12);
      for (int c = 0; c < 2; c++) out[2 * n + c] = out[2 * n - 2 + c] + f * (out[2 * n + c] - out[2 * n - 2 + c]);
      return n + 1;
    }
    if (now < -0.3) return 0;
    turned = now;
  }
  return 0;
}

// Where every turn leaves the cut (surf_starts): where the turn before it has arrived there. In a fold of the roll at the
// cut a turn crosses it three times, and only so all turns agree on the same one of these places.
void surf_chain(i64 nz, i64 ny, i64 nx, const f32* u, const double* low, const double* cell, i64 planes, const double* z, const double* core_y,
                const double* core_x, double cut, double sense, double step, i64 first, i64 turns, const uint8_t* roll, i64 rows, i64 columns,
                const double* at, i64 most, f32* start) {
#pragma omp parallel for schedule(dynamic, 1)
  for (i64 p = 0; p < planes; p++) {
    vector<f32> curve(2 * most);
    f32 *own = start + p * turns, arrived = -1;
    for (i64 i = 0; i < turns; i++) {
      const i64 j = sense > 0 ? i : turns - 1 - i;
      i64 n = 0;
      for (const f32 from : {arrived, own[j]}) {
        if (n || from <= 0) continue;
        n = surf_trace(nz, ny, nx, u, low, cell, z[p], core_y[p], core_x[p], cut, sense, first + j, from, step, roll + p * rows * columns, rows, columns, at, most,
                       curve.data());
        if (n) own[j] = from;
      }
      arrived = n ? std::hypot(curve[2 * n - 2] - core_y[p], curve[2 * n - 1] - core_x[p]) : -1;
    }
  }
}

// Where on the curve of a plane (n points, along = length up to each point) do the columns of the planes before go on? vertex = the
// last sure place of every column, from the cut to the cut. All places of the curve near it are looked up, several where the sheet
// is folded, and the one that lies the same part of the way along (guess). Of these the chain is chosen that stays near the vertices,
// goes forward along the curve and keeps their distances. So where a curve takes a detour that the one before did not take, only the
// columns beside it have to move.
void surf_follow(i64 count, const f32* vertex, const double* guess, i64 n, const f32* curve, const double* along, double* out) {
  struct Place {
    double at, away, cost;
    int before;
  };
  const double BOX = 16, NEAR = 40, HOLLOW = 2;      // voxels: how much further than the nearest place another one may be; what divides two places
  const double BACK = 0.5, FORTH = 0.05, MOST = 8;  // what a voxel back costs, a voxel more or less, and any detour at most; a voxel beside the vertex costs 1
  double low[2] = {1e30, 1e30}, high[2] = {-1e30, -1e30};
  for (i64 i = 0; i < 2 * n; i++) low[i % 2] = std::min(low[i % 2], (double)curve[i]), high[i % 2] = std::max(high[i % 2], (double)curve[i]);
  const i64 by = (i64)((high[0] - low[0]) / BOX) + 1, bx = (i64)((high[1] - low[1]) / BOX) + 1;
  vector<i64> begin(by * bx + 1, 0), box(n), order(n);
  for (i64 i = 1; i < n; i++) begin[1 + (box[i] = (i64)((curve[2 * i] - low[0]) / BOX) * bx + (i64)((curve[2 * i + 1] - low[1]) / BOX))]++;
  for (i64 b = 0; b < by * bx; b++) begin[b + 1] += begin[b];
  vector<i64> next(begin.begin(), begin.end() - 1);
  for (i64 i = 1; i < n; i++) order[next[box[i]]++] = i;  // the pieces of the curve that end in a box, one after the other

  vector<vector<Place>> places(count);
  vector<i64> near;
  places[0].push_back({0, 0, 0, -1});  // the ends stay on the cut
  places[count - 1].push_back({along[n - 1], 0, 0, -1});
  for (i64 v = 1; v + 1 < count; v++) {
    const f32* q = vertex + 2 * v;
    auto away = [&](i64 j, double& at) {  // from the piece of the curve that ends in point j
      const double ay = curve[2 * j - 2], ax = curve[2 * j - 1], vy = curve[2 * j] - ay, vx = curve[2 * j + 1] - ax;
      const double t = std::min(std::max(((q[0] - ay) * vy + (q[1] - ax) * vx) / (vy * vy + vx * vx + 1e-12), 0.0), 1.0);
      at = along[j - 1] + t * (along[j] - along[j - 1]);
      return std::hypot(q[0] - ay - t * vy, q[1] - ax - t * vx);
    };
    double best = 1e30, at;
    for (double reach = 1.2 * NEAR;; reach *= 2) {
      near.clear();
      const i64 j0 = std::max((i64)std::floor((q[0] - reach - low[0]) / BOX), (i64)0), j1 = std::min((i64)std::floor((q[0] + reach - low[0]) / BOX), by - 1);
      const i64 i0 = std::max((i64)std::floor((q[1] - reach - low[1]) / BOX), (i64)0), i1 = std::min((i64)std::floor((q[1] + reach - low[1]) / BOX), bx - 1);
      for (i64 j = j0; j <= j1; j++)
        if (i0 <= i1) near.insert(near.end(), order.begin() + begin[j * bx + i0], order.begin() + begin[j * bx + i1 + 1]);
      for (const i64 j : near) best = std::min(best, away(j, at));
      if (best + NEAR < reach || (j0 == 0 && i0 == 0 && j1 == by - 1 && i1 == bx - 1)) break;
    }
    std::sort(near.begin(), near.end());
    // every hollow in the distance along the curve is a place, if the distance rises by HOLLOW on both sides of it
    double least = 1e30, most = 0, where = 0;
    bool down = true;
    auto take = [&] {
      if (down && least < best + NEAR) places[v].push_back({where, least, 0, -1});
    };
    for (size_t i = 0; i < near.size(); i++) {
      if (i && near[i] > near[i - 1] + 1) take(), least = 1e30, down = true;  // the curve has been further away
      const double d = away(near[i], at);
      if (down) {
        if (d < least) least = d, where = at;
        if (d > least + HOLLOW) take(), most = d, down = false;
      } else {
        most = std::max(most, d);
        if (d < most - HOLLOW) least = d, where = at, down = true;
      }
    }
    take();
    const i64 j = std::min(std::max((i64)(std::lower_bound(along, along + n, guess[v]) - along), (i64)1), n - 1);
    const double t = (guess[v] - along[j - 1]) / (along[j] - along[j - 1] + 1e-12);
    double p[2];
    for (int c = 0; c < 2; c++) p[c] = curve[2 * j - 2 + c] + t * (curve[2 * j + c] - curve[2 * j - 2 + c]);
    places[v].push_back({guess[v], std::hypot(p[0] - q[0], p[1] - q[1]), 0, -1});
  }
  for (i64 v = 1; v < count; v++) {
    const double gap = std::hypot(vertex[2 * v] - vertex[2 * v - 2], vertex[2 * v + 1] - vertex[2 * v - 1]);
    for (Place& p : places[v]) {
      p.cost = 1e30;
      for (size_t i = 0; i < places[v - 1].size(); i++) {
        const Place& q = places[v - 1][i];
        const double forward = p.at - q.at, cost = q.cost + p.away + (forward < 0 ? -BACK * forward : std::min(FORTH * std::fabs(forward - gap), MOST));
        if (cost < p.cost) p.cost = cost, p.before = (int)i;
      }
    }
  }
  for (i64 v = count - 1, i = 0; v >= 0; v--) out[v] = places[v][i].at, i = places[v][i].before;
}

// The columns that have a hold: of those that stay near their place (stays) the most that go forward along the curve, each at
// least `apart` beyond the one before. The first and the last column always have one. Answers how many there are.
i64 surf_apart(i64 count, const double* at, const uint8_t* stays, double apart, i64* hold) {
  vector<double> ends{at[0]};  // of all chains of a length the one that has come least far: how far, its last column, and for every column the one before it
  vector<i64> last{0}, before(count, 0);
  for (i64 v = 1; v + 1 < count; v++) {
    if (!stays[v] || at[v] > at[count - 1] - apart) continue;
    const i64 n = std::upper_bound(ends.begin(), ends.end(), at[v] - apart) - ends.begin();
    if (!n) continue;
    before[v] = last[n - 1];
    if (n == (i64)ends.size()) {
      ends.push_back(at[v]), last.push_back(v);
    } else if (at[v] < ends[n]) {
      ends[n] = at[v], last[n] = v;
    }
  }
  const i64 n = ends.size();
  for (i64 i = n - 1, v = last[n - 1]; i >= 0; v = before[v], i--) hold[i] = v;
  hold[n] = count - 1;
  return n + 1;
}

// Draws columns further apart than `wide` together and pushes those nearer than `narrow` apart, and so on to their neighbours:
// `times` times a quarter of what is too much. The first and the last column stay.
void surf_ease(i64 count, double* at, double narrow, double wide, i64 times) {
  vector<double> more(count - 1);
  for (i64 t = 0; t < times; t++) {
    for (i64 v = 0; v + 1 < count; v++) more[v] = std::max(at[v + 1] - at[v] - wide, 0.0) - std::max(narrow - at[v + 1] + at[v], 0.0);
    for (i64 v = 1; v + 1 < count; v++) at[v] += (more[v] - more[v - 1]) / 4;
  }
}

// Moves vertices onto the points of the sheet. The points are sorted into boxes of `box` voxels: first_in_box. For every
// vertex the offset along its normal to the points of a sheet closer than reach[v] (0.45 of the way to the next turn),
// the weight of these points, and the part of the weight of points that carry the number of this turn themselves.
void surf_snap(i64 count, const f32* vertex, const f32* normal, const f32* reach, const int32_t* turn, const f32* point, const f32* point_normal,
          const int32_t* number, const i64* first_in_box, i64 bz, i64 by, i64 bx, const double* low, double box, double beside, f32* offset, f32* weight,
          f32* own) {
#pragma omp parallel
  {
    vector<std::array<f32, 3>> near;
#pragma omp for schedule(dynamic, 4096)
    for (i64 v = 0; v < count; v++) {
      offset[v] = weight[v] = own[v] = 0;
      const f32 *q = vertex + 3 * v, *n = normal + 3 * v;
      if (!(reach[v] > 0)) continue;
      near.clear();
      const i64 a = (i64)std::floor((q[0] - low[0]) / box), b = (i64)std::floor((q[1] - low[1]) / box), c = (i64)std::floor((q[2] - low[2]) / box);
      for (i64 i = std::max<i64>(a - 1, 0); i <= std::min(a + 1, bz - 1); i++)
        for (i64 j = std::max<i64>(b - 1, 0); j <= std::min(b + 1, by - 1); j++) {
          const i64 c0 = std::max<i64>(c - 1, 0), c1 = std::min(c + 1, bx - 1);
          if (c0 > c1) continue;
          for (i64 e = first_in_box[(i * by + j) * bx + c0]; e < first_in_box[(i * by + j) * bx + c1 + 1]; e++) {
            const f32 *p = point + 3 * e, *m = point_normal + 3 * e;
            const f32 dz = p[0] - q[0], dy = p[1] - q[1], dx = p[2] - q[2], h = dz * n[0] + dy * n[1] + dx * n[2];
            const f32 aside = dz * dz + dy * dy + dx * dx - h * h, same = m[0] * n[0] + m[1] * n[1] + m[2] * n[2];
            if (std::fabs(h) > 2 * reach[v] || aside > beside * beside || std::fabs(same) < 0.5f) continue;
            const f32 height = (dz * m[0] + dy * m[1] + dx * m[2]) / same;  // where the sheet of the point meets the normal
            if (std::fabs(height) < reach[v]) near.push_back({height, std::exp(-4 * aside / (f32)(beside * beside)), (f32)(number[e] == turn[v])});
          }
        }
      double mine = 0;
      for (auto& e : near) mine += e[1] * e[2];
      if (mine >= 0.5)  // a sheet with the number of this turn comes before the neighbour that lies on it
        near.erase(std::remove_if(near.begin(), near.end(), [](const std::array<f32, 3>& e) { return e[2] == 0; }), near.end());
      f32 centre = 0, wide = reach[v];
      for (int round = 0; round < 3 && !near.empty(); round++, wide = std::max(1.5f, wide / 2)) {
        double s = 0, w = 0, o = 0;
        for (auto& e : near) {
          const f32 t = (e[0] - centre) / wide, r = e[1] * std::exp(-t * t);
          s += r * e[0], w += r, o += r * e[2];
        }
        if (w < 1e-3) break;
        centre = s / w, weight[v] = w, own[v] = o / w;
      }
      offset[v] = centre;
    }
  }
}
}

// One height for every cell of a surface (tl_onto.py): score[rows][cols][heights], larger is better; from a cell to the next one a step of
// one height costs `slope`, a jump over many never more than `jump`. Semi-global matching: the best ways to every cell along eight
// directions, added up. best: the height, with its part between two of them; -1 where there is no cell.
extern "C" void one_height(const f32* score, const uint8_t* there, i64 rows, i64 cols, int heights, f32 slope, f32 jump, f32* best) {
  const int way[8][2] = {{0, 1}, {0, -1}, {1, 0}, {-1, 0}, {1, 1}, {-1, -1}, {1, -1}, {-1, 1}};
  const size_t cells = (size_t)rows * cols;
  vector<f32> sum(cells * heights, 0.f);
#pragma omp parallel for schedule(dynamic, 1)
  for (int q = 0; q < 8; q++) {
    const int down = way[q][0], right = way[q][1];
    vector<f32> all(cells * heights, 0.f), from(heights);
    for (i64 a = 0; a < rows; a++)
      for (i64 b = 0; b < cols; b++) {
        const i64 r = down >= 0 ? a : rows - 1 - a, c = right >= 0 ? b : cols - 1 - b, before_r = r - down, before_c = c - right;
        const f32* own = score + (r * cols + c) * heights;
        f32* out = &all[(r * cols + c) * heights];
        const bool ok = there[r * cols + c];
        if (before_r < 0 || before_c < 0 || before_r >= rows || before_c >= cols) {
          for (int h = 0; h < heights; h++) out[h] = ok ? own[h] : 0;
          continue;
        }
        const f32* before = &all[(before_r * cols + before_c) * heights];
        const f32 top = *std::max_element(before, before + heights);
        for (int h = 0; h < heights; h++) from[h] = std::max(before[h], top - jump);
        for (int h = 1; h < heights; h++) from[h] = std::max(from[h], from[h - 1] - slope);
        for (int h = heights - 2; h >= 0; h--) from[h] = std::max(from[h], from[h + 1] - slope);
        for (int h = 0; h < heights; h++) out[h] = (ok ? own[h] : 0) + from[h] - top;
      }
#pragma omp critical
    for (size_t k = 0; k < sum.size(); k++) sum[k] += all[k];
  }
  for (size_t c = 0; c < cells; c++) {
    best[c] = -1;
    if (!there[c]) continue;
    const f32* s = &sum[c * heights];
    const int h = std::max_element(s, s + heights) - s;
    best[c] = h;
    if (h > 0 && h < heights - 1) {  // parabola through three heights
      const f32 bend = s[h - 1] - 2 * s[h] + s[h + 1];
      if (bend < 0) best[c] += 0.5f * (s[h - 1] - s[h + 1]) / bend;
    }
  }
}
