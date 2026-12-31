// The surfaces of a spiral fit of the Vesuvius Challenge team (flow field of two cylindrical cubic B-spline lattices, two stages of three RK4 steps each; linear
// transform by height; radii of the windings), from the numbers of its checkpoint.  Part of TurnLinks, MIT licence. The formulas are those of villa's
// spiral-fitting (transforms.py, flow_fields.py, gap_parameterization.py), written anew; fr20.py compares this with a second version in NumPy.
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <vector>

struct Lattice { const float* v; int64_t nz, all; const int64_t *n, *off; int rings; };
struct Model { double lo[3], range[3], dr; const float* linear; int linears; Lattice lat[2]; const float* gap; int gz, gx; const int64_t* first; int windings; const double* axis; int az0, azn; };

static inline void weights(double f, double w[4]) {
  double g = 1 - f;
  w[0] = g * g * g / 6; w[1] = (3 * f * f * f - 6 * f * f + 4) / 6; w[2] = (-3 * f * f * f + 3 * f * f + 3 * f + 1) / 6; w[3] = f * f * f / 6;
}
static inline void taps(double x, int size, int i[4], double w[4]) {
  x = std::min(std::max(x, 0.0), double(size - 1));
  double x0 = std::floor(x);
  for (int t = 0; t < 4; t++) i[t] = std::min(std::max(int(x0) + t - 1, 0), size - 1);
  weights(x - x0, w);
}
static void field(const Model& m, int stage, const double a[3], double out[3]) {
  const double two_pi = 2 * M_PI;
  double z = a[0] * 2 - 1, y = a[1] * 2 - 1, x = a[2] * 2 - 1, phi = std::atan2(y, x), r = std::min(std::hypot(y, x), 1.0), sum[3] = {0, 0, 0};
  double turn = std::fmod(phi, two_pi);
  if (turn < 0) turn += two_pi;
  for (const Lattice& l : m.lat) {
    int zi[4], ri[4];
    double zw[4], rw[4];
    taps(0.5 * (z + 1) * double(l.nz - 1), int(l.nz), zi, zw);
    taps(r * (l.rings - 1), l.rings, ri, rw);
    for (int q = 0; q < 4; q++) {
      if (ri[q] == 0) continue;
      int64_t n = l.n[ri[q]], from = l.off[ri[q]];
      double p = turn * (double(n) / two_pi), p0 = std::floor(p), pw[4];
      weights(p - p0, pw);
      for (int t = 0; t < 4; t++) {
        int64_t j = (int64_t(p0) + t - 1) % n;
        if (j < 0) j += n;
        j += from;
        double w = pw[t] * rw[q];
        for (int c = 0; c < 3; c++) {
          const float* v = l.v + (int64_t(stage) * 3 + c) * l.nz * l.all;
          for (int s = 0; s < 4; s++) sum[c] += w * zw[s] * v[int64_t(zi[s]) * l.all + j];
        }
      }
    }
  }
  double s = std::sin(phi), c = std::cos(phi);
  out[0] = sum[0]; out[1] = sum[1] * s + sum[2] * c; out[2] = sum[1] * c - sum[2] * s;
}
extern "C" void lift(const Model* mm, int64_t n, const double* z, const double* f, const double* k, float* out) {
  const Model& m = *mm;
  const double four = std::log1p(std::exp(4.0)), scale = 200.0 * 20 / 19 * four * (1 + std::exp(-4.0));  // logaddexp(0, 4)
#pragma omp parallel for schedule(dynamic, 2048)
  for (int64_t i = 0; i < n; i++) {
    // the radius of this winding at this height and angle
    double v = std::min(std::max((z[i] - m.lo[0]) / m.range[0] * (m.gz - 1), 0.0), double(m.gz - 1));
    int vi = std::min(int(v), m.gz - 2), ki = int(std::floor(k[i]));
    double r = m.dr * f[i], last = double(m.first[m.windings - 1]), part = k[i] - ki;
    for (int w = 0; w <= ki; w++) {
      if (w == ki && part == 0) break;
      double x = (m.first[w] + f[i] * double(m.first[w + 1] - m.first[w])) * (m.gx - 1) / last;
      int xi = std::min(std::max(int(x), 0), m.gx - 2);
      auto at = [&](int row) { return double(m.gap[int64_t(row) * m.gx + xi]) * (1 - x + xi) + double(m.gap[int64_t(row) * m.gx + xi + 1]) * (x - xi); };
      double u = (at(vi) * (1 - v + vi) + at(vi + 1) * (v - vi)) * 0.3, e = 4 + scale * u, soft = e > 0 ? e + std::log1p(std::exp(-e)) : std::log1p(std::exp(e));
      r += (1 + (m.dr - 1) * soft / four) * (w == ki ? part : 1);
    }
    double p[3] = {z[i], r * std::sin(2 * M_PI * f[i]), -r * std::cos(2 * M_PI * f[i])}, a[3];
    for (int c = 0; c < 3; c++) a[c] = (p[c] - m.lo[c]) / m.range[c];
    const double h = 1.0 / 3;
    for (int stage = 0; stage < 2; stage++)
      for (int step = 0; step < 3; step++) {
        double k1[3], k2[3], k3[3], k4[3], b[3];
        field(m, stage, a, k1);
        for (int c = 0; c < 3; c++) b[c] = a[c] + h / 2 * k1[c];
        field(m, stage, b, k2);
        for (int c = 0; c < 3; c++) b[c] = a[c] + h / 2 * k2[c];
        field(m, stage, b, k3);
        for (int c = 0; c < 3; c++) b[c] = a[c] + h * k3[c];
        field(m, stage, b, k4);
        for (int c = 0; c < 3; c++) a[c] += h / 6 * (k1[c] + 2 * k2[c] + 2 * k3[c] + k4[c]);
      }
    for (int c = 0; c < 3; c++) p[c] = a[c] * m.range[c] + m.lo[c];
    // the linear transform at this height: the exponential of a matrix of two by two
    double g = std::min(std::max((p[0] - m.lo[0]) / m.range[0] * (m.linears - 1), 0.0), double(m.linears - 1));
    int gi = std::min(int(g), m.linears - 2);
    double l[4];
    for (int c = 0; c < 4; c++) l[c] = 40 * (double(m.linear[4 * gi + c]) * (1 - g + gi) + double(m.linear[4 * gi + 4 + c]) * (g - gi));
    double mid = (l[0] + l[3]) / 2, a0 = l[0] - mid, a3 = l[3] - mid, d2 = a0 * a0 + l[1] * l[2], ch, sh;
    double d = std::sqrt(std::fabs(d2));
    if (d2 >= 0) { ch = std::cosh(d); sh = d > 1e-9 ? std::sinh(d) / d : 1; } else { ch = std::cos(d); sh = d > 1e-9 ? std::sin(d) / d : 1; }
    double e = std::exp(mid), y = e * ((ch + a0 * sh) * p[1] + l[1] * sh * p[2]), x = e * (l[2] * sh * p[1] + (ch + a3 * sh) * p[2]);
    double at = std::min(std::max(p[0] - m.az0, 0.0), double(m.azn - 1));
    int ai = std::min(int(at), m.azn - 2);
    for (int c = 0; c < 2; c++) (c ? x : y) += m.axis[2 * ai + c] * (1 - at + ai) + m.axis[2 * ai + 2 + c] * (at - ai);
    out[3 * i] = float(p[0]); out[3 * i + 1] = float(y); out[3 * i + 2] = float(x);
  }
}
