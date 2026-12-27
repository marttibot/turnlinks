// tl_texture: does the fibre pattern of one surface piece carry on into the next?
// Part of TurnLinks. MIT licence.
//
// Papyrus carries crossed fibres. Across a short cut, two pieces of one sheet show the same fibres; the sheet above or
// below shows other ones. This program samples the CT on every sheetlet, averages it along the fibre direction into
// narrow strips, and correlates the strips on both sides of the line half way between two neighbouring windows.
//
// usage : tl_texture PREFIX ct.raw nz ny nx z0 y0 x0 out.tex
//         ct.raw: uint8 box of nz x ny x nx voxels that starts at voxel z0 y0 x0 of the surface level, at that level.
//         Needs PREFIX.sl, PREFIX.hg (tl_sheetlets with HG=1) and PREFIX.ori (tl_orient.py).
// output: 32 bytes per pair of sheetlets of neighbouring windows that lie within GAP voxels at the cut, see struct Pair
// Settings are environment variables, see docs/SETTINGS.md.
//
// On processors with AVX-512 the CT is read 16 places at a time, which is about twice as fast. Other processors use the
// plain code beside it. The two round differently: about 0.25 % of the pairs change by more than 0.01.
#include <fcntl.h>
#ifdef __AVX512F__
#include <immintrin.h>
#endif
#include <omp.h>
#include <sys/mman.h>
#include <unistd.h>

#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <string>
#include <unordered_map>
#include <vector>

#include "tl_common.h"
using std::vector;

struct Pair {
  int a, b;                  // sheetlets
  f32 similarity;            // of the strips on both sides of the cut, -1..1; -2 = no texture
  f32 gap;                   // distance of the two surfaces at the cut, outward positive (voxels)
  f32 clarity_a, clarity_b;  // similarity of neighbouring strips inside a and inside b: how clear the fibres are
  f32 main, side;            // offset between the two window centres: across the cut, along the cut (voxels)
};

// A strip runs over the whole width of a window (LENGTH voxels, 1 voxel per place) and is STRIP_WIDTH voxels wide.
// Every place holds the mean CT value at DEPTHS depths.
static const int LENGTH = 57, DEPTHS = 5, STRIPS = 8, STRIP_WIDTH = 7, PAD = 64;  // PAD = LENGTH, rounded up
struct alignas(64) Strip {
  f32 value[DEPTHS][PAD];
  f32 weight[PAD];
};
struct PackedStrip {  // the same in bytes, for storage
  int8_t value[DEPTHS][LENGTH];
  uint8_t weight[LENGTH];
};
struct Texture {  // of one sheetlet: strips that run along the v axis, and strips that run along the u axis
  PackedStrip along_v[STRIPS], along_u[STRIPS];
  bool ok;
};
static void pack(const Strip& p, PackedStrip& o) {
  for (int i = 0; i < LENGTH; i++) o.weight[i] = (uint8_t)std::lround(p.weight[i] * 255);
  for (int k = 0; k < DEPTHS; k++)
    for (int i = 0; i < LENGTH; i++) o.value[k][i] = (int8_t)std::lround(p.value[k][i] * 50);
}
static void unpack(const PackedStrip& p, Strip& o) {
  for (int i = 0; i < LENGTH; i++) o.weight[i] = p.weight[i] / 255.f;
  for (int k = 0; k < DEPTHS; k++)
    for (int i = 0; i < LENGTH; i++) o.value[k][i] = p.value[k][i] / 50.f;
}

static f32 dot3(const f32* a, const f32* b) { return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]; }
// Vectors are stored as z, y, x; the product is the usual one in x, y, z.
static void cross3(const f32* a, const f32* b, f32* o) {
  const f32 ax = a[2], ay = a[1], az = a[0], bx = b[2], by = b[1], bz = b[0];
  o[2] = ay * bz - az * by;
  o[1] = az * bx - ax * bz;
  o[0] = ax * by - ay * bx;
}

// Weighted correlation of two strips, mean over the depths; b is shifted by `lag` along the strip. -2 = too little
// overlap.
static f32 correlation(const Strip& a, const Strip& b, int lag) {
  const int i0 = std::max(0, lag), n = std::min(LENGTH, LENGTH + lag) - i0;
  const f32 *wa = a.weight + i0, *wb = b.weight + i0 - lag;
  alignas(64) f32 w[PAD];
  f32 s = 0;
#pragma omp simd reduction(+ : s)
  for (int i = 0; i < n; i++) {
    const f32 v = wa[i] * wb[i];
    w[i] = v < 0.05f ? 0.f : v;
    s += w[i];
  }
  if (s < 0.35f * LENGTH) return -2;
  f32 t = 0;
  for (int k = 0; k < DEPTHS; k++) {
    const f32 *x = a.value[k] + i0, *y = b.value[k] + i0 - lag;
    f32 sx = 0, sy = 0, xx = 0, yy = 0, xy = 0;
#pragma omp simd reduction(+ : sx, sy, xx, yy, xy)
    for (int i = 0; i < n; i++) {
      const f32 p = w[i] * x[i], q = w[i] * y[i];
      sx += p;
      sy += q;
      xx += p * x[i];
      yy += q * y[i];
      xy += p * y[i];
    }
    t += (xy - sx * sy / s) / std::sqrt((xx - sx * sx / s) * (yy - sy * sy / s) + 1e-6f);
  }
  return t / DEPTHS;
}

// Mean of `count` strips from `start` in direction `dir`, each shifted to match the ones before it, because fibres can
// run at a small angle to the strips. false = too little texture.
static bool average_strips(const Strip* strips, int start, int dir, int count, Strip& mean) {
  if (start < 0 || start >= STRIPS) return false;
  memset(&mean, 0, sizeof mean);
  alignas(64) f32 weight[PAD];
  for (int i = 0; i < LENGTH; i++) weight[i] = strips[start].weight[i];
  for (int k = 0; k < DEPTHS; k++)
    for (int i = 0; i < LENGTH; i++) mean.value[k][i] = strips[start].value[k][i] * weight[i];
  int shift = 0, used = 1;
  for (int c = 1; c < count; c++) {
    const int s = start + c * dir;
    if (s < 0 || s >= STRIPS) break;
    Strip so_far;
    for (int i = 0; i < LENGTH; i++) so_far.weight[i] = std::min(1.f, weight[i]);
    for (int k = 0; k < DEPTHS; k++)
      for (int i = 0; i < LENGTH; i++) so_far.value[k][i] = mean.value[k][i] / std::max(weight[i], 1e-3f);
    int best_shift = shift;
    f32 best = -2;
    for (int g = shift - 2; g <= shift + 2; g++) {
      const f32 v = correlation(so_far, strips[s], g) - 0.01f * std::abs(g - shift);
      if (v > best) {
        best = v;
        best_shift = g;
      }
    }
    shift = best_shift;
    used++;
    const int from = std::max(0, shift), to = std::min(LENGTH, LENGTH + shift);
    const f32* add = strips[s].weight - shift;
    for (int i = from; i < to; i++) weight[i] += add[i];
    for (int k = 0; k < DEPTHS; k++)
      for (int i = from; i < to; i++) mean.value[k][i] += strips[s].value[k][i - shift] * add[i];
  }
  for (int k = 0; k < DEPTHS; k++)
    for (int i = 0; i < LENGTH; i++) mean.value[k][i] /= std::max(weight[i], 1e-3f);
  f32 total = 0;
  for (int i = 0; i < LENGTH; i++) {
    mean.weight[i] = std::min(1.f, weight[i] / used * 1.3f);
    total += mean.weight[i];
  }
  return total > 0.35f * LENGTH;
}

int main(int argc, char** argv) {
  if (argc < 10) {
    fprintf(stderr, "usage: tl_texture PREFIX ct.raw nz ny nx z0 y0 x0 out\n");
    return 1;
  }
  const std::string prefix = argv[1];
  const i64 nz = atoll(argv[3]), ny = atoll(argv[4]), nx = atoll(argv[5]);
  const f32 z0 = atof(argv[6]), y0 = atof(argv[7]), x0 = atof(argv[8]);
  const f32 GAP = setting("GAP", 15), AIR = setting("AIR", 65), DSTEP = setting("DSTEP", 0.75);
  const int CNT = (int)setting("CNT", 4), LAG = (int)setting("LAG", 3);
  const double t0 = omp_get_wtime();
  auto read_file = [&](const std::string& name, size_t record) {
    FILE* f = fopen(name.c_str(), "rb");
    vector<char> bytes;
    if (!f) {
      fprintf(stderr, "cannot read %s\n", name.c_str());
      exit(1);
    }
    fseek(f, 0, SEEK_END);
    bytes.resize(ftell(f));
    rewind(f);
    if (fread(bytes.data(), 1, bytes.size(), f) != bytes.size() || bytes.size() % record) {
      fprintf(stderr, "%s is not complete\n", name.c_str());
      exit(1);
    }
    fclose(f);
    return bytes;
  };
  auto sl_bytes = read_file(prefix + ".sl", 56), hg_bytes = read_file(prefix + ".hg", 280),
       ori_bytes = read_file(prefix + ".ori", 4);
  const f32* sheetlets = (const f32*)sl_bytes.data();
  const Grid* grids = (const Grid*)hg_bytes.data();
  const f32* outward = (const f32*)ori_bytes.data();
  const int count = sl_bytes.size() / 56;
  if ((int)(hg_bytes.size() / 280) != count || (int)(ori_bytes.size() / 4) != count) {
    fprintf(stderr, "file sizes do not agree\n");
    return 1;
  }
  const int fd = open(argv[2], O_RDONLY);
  const uint8_t* ct = (const uint8_t*)mmap(nullptr, nz * ny * nx, PROT_READ, MAP_SHARED, fd, 0);
  if (fd < 0 || ct == MAP_FAILED) {
    fprintf(stderr, "cannot map the CT\n");
    return 1;
  }
  auto ct_at = [&](f32 z, f32 y, f32 x) -> f32 {  // trilinear, -1 outside the box
    z -= z0;
    y -= y0;
    x -= x0;
    if (!(z >= 0 && y >= 0 && x >= 0 && z < nz - 1 && y < ny - 1 && x < nx - 1)) return -1;
    const int iz = (int)z, iy = (int)y, ix = (int)x;
    const f32 fz = z - iz, fy = y - iy, fx = x - ix;
    const uint8_t* p = ct + ((i64)iz * ny + iy) * nx + ix;
    const i64 sy = nx, sz = ny * nx;
    const f32 a = (p[0] * (1 - fx) + p[1] * fx) * (1 - fy) + (p[sy] * (1 - fx) + p[sy + 1] * fx) * fy,
              b = (p[sz] * (1 - fx) + p[sz + 1] * fx) * (1 - fy) + (p[sz + sy] * (1 - fx) + p[sz + sy + 1] * fx) * fy;
    return a * (1 - fz) + b * fz;
  };

  // ==== 1. Windows = runs of sheetlets with the same key
  struct Window {
    int first, n;
    f32 out;  // +1 = the window normal points outward (vote of its sheetlets)
    int layer, key;
  };
  vector<Window> windows;
  std::unordered_map<i64, int> window_at;
  for (int i = 0; i < count;) {
    int j = i;
    f32 vote = 0;
    while (j < count && sheetlets[j * 14] == sheetlets[i * 14] && sheetlets[j * 14 + 1] == sheetlets[i * 14 + 1]) {
      vote += outward[j] * std::min(60.f, sheetlets[j * 14 + 10]);
      j++;
    }
    const int layer = (int)sheetlets[i * 14], key = (int)sheetlets[i * 14 + 1];
    window_at[(i64)layer << 32 | key] = windows.size();
    windows.push_back({i, j - i, vote >= 0 ? 1.f : -1.f, layer, key});
    i = j;
  }
  // height of a sheetlet at (u, v), between the nodes of its grid, and how well it is supported there (0..1)
  auto height = [&](const Grid& g, f32 u, f32 v, f32& support) {
    f32 a = std::max(0.f, std::min(7.999f, (u + 28) / 7)), b = std::max(0.f, std::min(7.999f, (v + 28) / 7));
    const int i = (int)a, j = (int)b;
    const f32 fa = a - i, fb = b - j;
    auto T = [&](int p, int q) { return (f32)g.height[p * 9 + q]; };
    auto S = [&](int p, int q) { return (f32)g.support[p * 9 + q]; };
    support =
        ((S(i, j) * (1 - fb) + S(i, j + 1) * fb) * (1 - fa) + (S(i + 1, j) * (1 - fb) + S(i + 1, j + 1) * fb) * fa) /
        255;
    return ((T(i, j) * (1 - fb) + T(i, j + 1) * fb) * (1 - fa) + (T(i + 1, j) * (1 - fb) + T(i + 1, j + 1) * fb) * fa) /
           128;
  };

  // ==== 2. Where does the papyrus lie relative to the predicted surface? Mean grey profile along the outward normal,
  // from -8 to 8 voxels, over a sample of all windows; the brightest place is the usual depth.
  f32 usual_depth;
  {
    const int D = 33;
    vector<double> sum(D, 0), n(D, 0);
    for (size_t w = 0; w < windows.size(); w += std::max<size_t>(1, windows.size() / 4000))
      for (int i = windows[w].first; i < windows[w].first + windows[w].n; i++) {
        if (std::fabs(outward[i]) < 0.8) continue;
        const Grid& g = grids[i];
        f32 vaxis[3];
        cross3(g.normal, g.uaxis, vaxis);
        for (int a = -14; a <= 14; a += 7)
          for (int b = -14; b <= 14; b += 7) {
            f32 support;
            const f32 t = height(g, a, b, support);
            if (support < 0.3) continue;
            for (int d = 0; d < D; d++) {
              const f32 h = t + windows[w].out * (d - 16) * 0.5f,
                        v = ct_at(g.centre[0] + a * g.uaxis[0] + b * vaxis[0] + h * g.normal[0],
                                  g.centre[1] + a * g.uaxis[1] + b * vaxis[1] + h * g.normal[1],
                                  g.centre[2] + a * g.uaxis[2] + b * vaxis[2] + h * g.normal[2]);
              if (v >= 0) {
                sum[d] += v;
                n[d]++;
              }
            }
          }
      }
    int brightest = 16;
    double most = -1;
    fprintf(stderr, "mean grey along the outward normal (-8..8 voxels):");
    for (int d = 0; d < D; d++) {
      sum[d] /= std::max(1., n[d]);
      if (d % 2 == 0) fprintf(stderr, " %.0f", sum[d]);
    }
    for (int d = 10; d < 28; d++) {
      const double m = sum[d - 1] + sum[d] + sum[d + 1];
      if (m > most) {
        most = m;
        brightest = d;
      }
    }
    usual_depth = (brightest - 16) * 0.5f;
    const char* given = getenv("DEPTH");
    if (given) usual_depth = atof(given);
    fprintf(stderr, " | papyrus at %+.1f\n", usual_depth);
  }

  // ==== 3. Texture of one sheetlet. out = side of its window normal that is outward.
#ifdef __AVX512F__
  // The same as the plain code below, 16 places at a time.
  struct Row {
    __m512 at[3];      // z, y, x of 16 places, voxels of the box
    __mmask16 inside;  // places to use
  };
  // node of the height map before place b of a row, and how far b lies behind it
  alignas(64) static int node[PAD];
  alignas(64) static f32 behind[PAD], place_v[PAD];
  for (int b = 0; b < PAD; b++) {
    const f32 q = std::min(7.999f, b / 7.f);
    node[b] = (int)q;
    behind[b] = q - node[b];
    place_v[b] = b - 28;
  }
  // CT values at p + h * normal, trilinear; `inside` loses the places outside the box
  auto ct_row = [&](const Row& p, const __m512 step[3], const uint8_t* base, const int origin[3], __mmask16& inside) {
    __m512 c[3], f[3];
    __m512i n[3];
    const f32 size[3] = {(f32)(nz - 1), (f32)(ny - 1), (f32)(nx - 1)};
    for (int k = 0; k < 3; k++) {
      c[k] = _mm512_add_ps(p.at[k], step[k]);
      inside = _mm512_mask_cmp_ps_mask(inside, c[k], _mm512_setzero_ps(), _CMP_GE_OQ);
      inside = _mm512_mask_cmp_ps_mask(inside, c[k], _mm512_set1_ps(size[k]), _CMP_LT_OQ);
      n[k] = _mm512_cvttps_epi32(c[k]);
      f[k] = _mm512_sub_ps(c[k], _mm512_cvtepi32_ps(n[k]));
      n[k] = _mm512_sub_epi32(n[k], _mm512_set1_epi32(origin[k]));
    }
    const __m512i sy = _mm512_set1_epi32(nx), sz = _mm512_set1_epi32(ny * nx), low = _mm512_set1_epi32(255);
    const __m512i at =
        _mm512_add_epi32(_mm512_add_epi32(_mm512_mullo_epi32(n[0], sz), _mm512_mullo_epi32(n[1], sy)), n[2]);
    // Two neighbours in x are read at once, as the lower half of four bytes. The upper half is not used; it exists,
    // because the box reaches further than any sheetlet (tl_evidence.py).
    auto along_x = [&](__m512i place) {
      const __m512i two = _mm512_mask_i32gather_epi32(_mm512_setzero_si512(), inside, place, base, 1);
      const __m512 a = _mm512_cvtepi32_ps(_mm512_and_si512(two, low)),
                   b = _mm512_cvtepi32_ps(_mm512_and_si512(_mm512_srli_epi32(two, 8), low));
      return _mm512_fmadd_ps(_mm512_sub_ps(b, a), f[2], a);
    };
    const __m512 v00 = along_x(at), v01 = along_x(_mm512_add_epi32(at, sy)), v10 = along_x(_mm512_add_epi32(at, sz)),
                 v11 = along_x(_mm512_add_epi32(at, _mm512_add_epi32(sy, sz)));
    const __m512 a = _mm512_fmadd_ps(_mm512_sub_ps(v01, v00), f[1], v00),
                 b = _mm512_fmadd_ps(_mm512_sub_ps(v11, v10), f[1], v10);
    return _mm512_fmadd_ps(_mm512_sub_ps(b, a), f[0], a);
  };
#endif
  auto sample = [&](int i, f32 out, Texture& T) {
    const Grid& g = grids[i];
    f32 vaxis[3];
    cross3(g.normal, g.uaxis, vaxis);
    T.ok = false;
    static thread_local vector<Strip> work;
    work.resize(2 * STRIPS);
    Strip *along_v = work.data(), *along_u = along_v + STRIPS;
    f32 depth = usual_depth, most = -1;
#ifdef __AVX512F__
    static thread_local std::array<Row, LENGTH * PAD / 16> rows;
    const f32 corner[3] = {z0, y0, x0};
    for (int a = 0; a < LENGTH; a++) {
      const f32 u = a - 28, q = std::min(7.999f, a / 7.f);
      const int i0 = (int)q;
      const f32 fa = q - i0;
      alignas(64) f32 height_at[16] = {}, support_at[16] = {};
      for (int k = 0; k < 9; k++) {
        height_at[k] = (g.height[i0 * 9 + k] * (1 - fa) + g.height[i0 * 9 + 9 + k] * fa) / 128;
        support_at[k] = (g.support[i0 * 9 + k] * (1 - fa) + g.support[i0 * 9 + 9 + k] * fa) / 255;
      }
      const __m512 H = _mm512_load_ps(height_at), S = _mm512_load_ps(support_at);
      for (int b = 0; b < PAD; b += 16) {
        Row& r = rows[(a * PAD + b) / 16];
        const __m512i n = _mm512_load_si512(node + b), n1 = _mm512_add_epi32(n, _mm512_set1_epi32(1));
        const __m512 f = _mm512_load_ps(behind + b), v = _mm512_load_ps(place_v + b);
        auto between = [&](__m512 X) {
          const __m512 x0 = _mm512_permutexvar_ps(n, X), x1 = _mm512_permutexvar_ps(n1, X);
          return _mm512_fmadd_ps(_mm512_sub_ps(x1, x0), f, x0);
        };
        const __m512 t = between(H);
        r.inside = b + 16 <= LENGTH ? 0xffff : (1 << (LENGTH - b)) - 1;
        r.inside = _mm512_mask_cmp_ps_mask(r.inside, between(S), _mm512_set1_ps(0.04f), _CMP_GT_OQ);
        r.inside =
            _mm512_mask_cmp_ps_mask(r.inside, _mm512_mul_ps(v, v), _mm512_set1_ps(29.5f * 29.5f - u * u), _CMP_LE_OQ);
        for (int k = 0; k < 3; k++)
          r.at[k] = _mm512_fmadd_ps(
              t, _mm512_set1_ps(g.normal[k]),
              _mm512_fmadd_ps(v, _mm512_set1_ps(vaxis[k]), _mm512_set1_ps(g.centre[k] - corner[k] + u * g.uaxis[k])));
      }
    }
    // offsets into the box are counted from a voxel near the window, so that they fit into 32 bits
    const int origin[3] = {std::max(0, std::min((int)nz - 1, (int)(g.centre[0] - z0))),
                           std::max(0, std::min((int)ny - 1, (int)(g.centre[1] - y0))),
                           std::max(0, std::min((int)nx - 1, (int)(g.centre[2] - x0)))};
    const uint8_t* base = ct + ((i64)origin[0] * ny + origin[1]) * nx + origin[2];
    auto step_to = [&](f32 h, __m512* o) {
      for (int k = 0; k < 3; k++) o[k] = _mm512_set1_ps(h * g.normal[k]);
    };
    // depth of this piece: brightest offset within 1.5 voxels of the usual one, over every sixth place
    static const std::array<__mmask16, PAD / 16> sixth = [] {
      std::array<__mmask16, PAD / 16> m{};
      for (int b = 4; b < LENGTH; b += 6) m[b / 16] |= 1 << (b % 16);
      return m;
    }();
    for (int d = -3; d <= 3; d++) {
      __m512 step[3];
      step_to(out * (usual_depth + d * 0.5f), step);
      f32 sum = 0;
      int n = 0;
      for (int a = 4; a < LENGTH; a += 6)
        for (int c = 0; c < PAD / 16; c++) {
          const Row& r = rows[a * (PAD / 16) + c];
          __mmask16 use = r.inside & sixth[c];
          if (!use) continue;
          const __m512 v = ct_row(r, step, base, origin, use);
          sum += _mm512_mask_reduce_add_ps(use, v);
          n += __builtin_popcount(use);
        }
      if (n < 15) return;
      const f32 m = sum / n - 1.5f * std::fabs(d * 0.5f);
      if (m > most) {
        most = m;
        depth = usual_depth + d * 0.5f;
      }
    }
    // mean CT value in every strip, at DEPTHS depths; places in air are left out
    for (auto& p : work) memset(&p, 0, sizeof p);
    __m512 steps[DEPTHS][3];
    for (int k = 0; k < DEPTHS; k++) step_to(out * (depth + (k - 2) * DSTEP), steps[k]);
    for (int a = 0; a < LENGTH; a++) {
      Strip& V = along_v[std::min(STRIPS - 1, a / STRIP_WIDTH)];
      alignas(64) f32 value[DEPTHS][PAD], used[PAD];
      for (int b = 0; b < PAD; b += 16) {
        const Row& r = rows[(a * PAD + b) / 16];
        __mmask16 use = r.inside;
        __m512 v[DEPTHS];
        for (int k = 0; k < DEPTHS; k++) v[k] = use ? ct_row(r, steps[k], base, origin, use) : _mm512_setzero_ps();
        use = _mm512_mask_cmp_ps_mask(use, v[2], _mm512_set1_ps(AIR), _CMP_GE_OQ);
        const __m512 one = _mm512_maskz_mov_ps(use, _mm512_set1_ps(1));
        _mm512_store_ps(used + b, one);
        _mm512_store_ps(V.weight + b, _mm512_add_ps(_mm512_load_ps(V.weight + b), one));
        for (int k = 0; k < DEPTHS; k++) {
          v[k] = _mm512_maskz_mov_ps(use, v[k]);
          _mm512_store_ps(value[k] + b, v[k]);
          _mm512_store_ps(V.value[k] + b, _mm512_add_ps(_mm512_load_ps(V.value[k] + b), v[k]));
        }
      }
      for (int c = 0; c < STRIPS; c++) {
        const int b0 = c * STRIP_WIDTH, b1 = c == STRIPS - 1 ? LENGTH : b0 + STRIP_WIDTH;
        for (int b = b0; b < b1; b++) along_u[c].weight[a] += used[b];
        for (int k = 0; k < DEPTHS; k++)
          for (int b = b0; b < b1; b++) along_u[c].value[k][a] += value[k][b];
      }
    }
#else
    static thread_local vector<f32> positions;  // z, y, x and 1 = use this place, for every voxel of the window
    positions.resize(LENGTH * LENGTH * 4);
    f32* P = positions.data();
    for (int a = 0; a < LENGTH; a++)
      for (int b = 0; b < LENGTH; b++) {
        const f32 u = a - 28, v = b - 28;
        f32 support, t = height(g, u, v, support);
        f32* p = P + (a * LENGTH + b) * 4;
        for (int k = 0; k < 3; k++) p[k] = g.centre[k] + u * g.uaxis[k] + v * vaxis[k] + t * g.normal[k];
        p[3] = u * u + v * v <= 29.5f * 29.5f && support > 0.04f ? 1 : 0;
      }
    // depth of this piece: brightest offset within 1.5 voxels of the usual one, over every sixth place
    for (int d = -3; d <= 3; d++) {
      const f32 h = out * (usual_depth + d * 0.5f);
      double sum = 0;
      int n = 0;
      for (int a = 4; a < LENGTH; a += 6)
        for (int b = 4; b < LENGTH; b += 6) {
          const f32* p = P + (a * LENGTH + b) * 4;
          if (p[3] == 0) continue;
          const f32 v = ct_at(p[0] + h * g.normal[0], p[1] + h * g.normal[1], p[2] + h * g.normal[2]);
          if (v >= 0) {
            sum += v;
            n++;
          }
        }
      if (n < 15) return;
      const f32 m = sum / n - 1.5f * std::fabs(d * 0.5f);
      if (m > most) {
        most = m;
        depth = usual_depth + d * 0.5f;
      }
    }
    // mean CT value in every strip, at DEPTHS depths; places in air are left out
    for (auto& p : work) memset(&p, 0, sizeof p);
    for (int a = 0; a < LENGTH; a++)
      for (int b = 0; b < LENGTH; b++) {
        const f32* p = P + (a * LENGTH + b) * 4;
        if (p[3] == 0) continue;
        f32 v[DEPTHS];
        bool ok = true;
        for (int k = 0; k < DEPTHS && ok; k++) {
          const f32 h = out * (depth + (k - 2) * DSTEP);
          v[k] = ct_at(p[0] + h * g.normal[0], p[1] + h * g.normal[1], p[2] + h * g.normal[2]);
          ok = v[k] >= 0;
        }
        if (!ok || v[2] < AIR) continue;
        const int sa = std::min(STRIPS - 1, a / STRIP_WIDTH), sb = std::min(STRIPS - 1, b / STRIP_WIDTH);
        Strip &V = along_v[sa], &U = along_u[sb];
        V.weight[b] += 1;
        U.weight[a] += 1;
        for (int k = 0; k < DEPTHS; k++) {
          V.value[k][b] += v[k];
          U.value[k][a] += v[k];
        }
      }
#endif
    // normalise a strip: take off the local mean (Gaussian, sigma 3.5 voxels), divide by the deviation, clip
    static const auto gauss = [] {
      std::array<f32, 11> g;
      for (int i = 0; i < 11; i++) g[i] = std::exp(-i * i / (2 * 3.5f * 3.5f));
      return g;
    }();
    auto normalise = [&](Strip& p) {
      static const int REACH = 10;
      alignas(64) f32 padded[LENGTH + 2 * REACH + 16] = {}, sum[PAD] = {}, detail[PAD];
      for (int k = 0; k < DEPTHS; k++)
        for (int i = 0; i < LENGTH; i++) p.value[k][i] /= std::max(p.weight[i], 1.f);
      double total = 0;
      for (int i = 0; i < LENGTH; i++) {
        p.weight[i] = std::min(1.f, p.weight[i] / STRIP_WIDTH);
        padded[i + REACH] = p.weight[i];
        total += p.weight[i];
      }
      for (int d = -REACH; d <= REACH; d++)
        for (int i = 0; i < LENGTH; i++) sum[i] += gauss[std::abs(d)] * padded[i + d + REACH];
      for (int k = 0; k < DEPTHS; k++) {
        alignas(64) f32 mean[PAD] = {};
        for (int i = 0; i < LENGTH; i++) padded[i + REACH] = p.weight[i] * p.value[k][i];
        for (int d = -REACH; d <= REACH; d++)
          for (int i = 0; i < LENGTH; i++) mean[i] += gauss[std::abs(d)] * padded[i + d + REACH];
        f32 squares = 0;
        for (int i = 0; i < LENGTH; i++) {
          detail[i] = p.weight[i] > 0 ? p.value[k][i] - mean[i] / sum[i] : 0;
          squares += p.weight[i] * detail[i] * detail[i];
        }
        const f32 deviation = std::sqrt(squares / (f32)std::max(total, 1.)) + 1.0f;
        for (int i = 0; i < LENGTH; i++) p.value[k][i] = std::max(-2.5f, std::min(2.5f, detail[i] / deviation));
      }
    };
    for (auto& p : work) normalise(p);
    for (int i = 0; i < STRIPS; i++) {
      pack(along_v[i], T.along_v[i]);
      pack(along_u[i], T.along_u[i]);
    }
    T.ok = true;
  };

  // ==== 4. Pairs, layer by layer: only the textures of three layers are held in memory
  int lowest = 1 << 30, highest = -1;
  for (auto& w : windows) {
    lowest = std::min(lowest, w.layer);
    highest = std::max(highest, w.layer);
  }
  vector<vector<int>> in_layer(highest - lowest + 1);
  for (size_t w = 0; w < windows.size(); w++) in_layer[windows[w].layer - lowest].push_back(w);
  vector<Texture> here, above, above2;  // textures of layers l, l + 1, l + 2
  vector<int> place(count, -1);         // sheetlet -> place in the texture list of its layer
  auto fill = [&](int layer, vector<Texture>& T) {
    T.clear();
    if (layer > highest) return;
    int n = 0;
    for (int w : in_layer[layer - lowest])
      for (int i = windows[w].first; i < windows[w].first + windows[w].n; i++) place[i] = n++;
    T.resize(n);
#pragma omp parallel for schedule(dynamic, 32)
    for (size_t q = 0; q < in_layer[layer - lowest].size(); q++) {
      const Window& w = windows[in_layer[layer - lowest][q]];
      for (int i = w.first; i < w.first + w.n; i++) sample(i, w.out, T[place[i]]);
    }
  };
  vector<vector<Pair>> found(omp_get_max_threads());
  fill(lowest, here);
  fill(lowest + 1, above);
  i64 with_texture = 0, total = 0;
  for (int layer = lowest; layer <= highest; layer++) {
    fill(layer + 2, above2);
    for (auto& t : here) {
      with_texture += t.ok;
      total++;
    }
#pragma omp parallel for schedule(dynamic, 32)
    for (size_t q = 0; q < in_layer[layer - lowest].size(); q++) {
      const Window& A = windows[in_layer[layer - lowest][q]];
      auto& out = found[omp_get_thread_num()];
      // mean strips of A at a cut: the same ones come up again for several neighbours, so they are kept
      struct Kept {
        Strip mean;
        f32 clarity;
        bool ok;
      };
      static thread_local vector<Kept> kept;
      static thread_local vector<char> known;
      const int KINDS = 2 * 2 * (STRIPS + 2);  // along v or u, direction, first strip (-1 .. STRIPS)
      if ((int)kept.size() < A.n * KINDS) kept.resize(A.n * KINDS);
      known.assign(A.n * KINDS, 0);
      const Grid& ga = grids[A.first];  // all sheetlets of a window share its centre and axes
      f32 va[3];
      cross3(ga.normal, ga.uaxis, va);
      // neighbouring windows up to two steps away (layer, y, x), every pair once
      static const int NEIGHBOURS[21][3] = {{0, 0, 1},  {0, 1, 0},  {0, 1, 1},  {0, 1, -1}, {0, 0, 2}, {0, 2, 0},
                                            {0, 1, 2},  {0, 1, -2}, {0, 2, 1},  {0, 2, -1}, {1, 0, 0}, {1, 0, 1},
                                            {1, 0, -1}, {1, 1, 0},  {1, -1, 0}, {2, 0, 0},  {2, 0, 1}, {2, 0, -1},
                                            {2, 1, 0},  {2, -1, 0}, {0, 0, 0}};
      for (auto& nb : NEIGHBOURS) {
        if (!nb[0] && !nb[1] && !nb[2]) continue;
        auto it = window_at.find((i64)(layer + nb[0]) << 32 | (i64)(A.key + nb[1] * 4096 + nb[2]));
        if (it == window_at.end()) continue;
        const Window& B = windows[it->second];
        const Grid& gb = grids[B.first];
        // the two windows must lie nearly in one plane, with axes that are parallel or both reversed
        const f32 du = dot3(ga.uaxis, gb.uaxis), dn = dot3(ga.normal, gb.normal);
        if (std::fabs(du) < 0.75f || std::fabs(dn) < 0.75f || (du > 0) != (dn > 0)) continue;
        f32 vb[3];
        cross3(gb.normal, gb.uaxis, vb);
        // way from A to B in the axes of A (Du, Dv) and of B (Eu, Ev); the cut lies half way, across the longer part
        f32 D[3] = {gb.centre[0] - ga.centre[0], gb.centre[1] - ga.centre[1], gb.centre[2] - ga.centre[2]};
        const f32 Du = dot3(D, ga.uaxis), Dv = dot3(D, va), Eu = dot3(D, gb.uaxis), Ev = dot3(D, vb);
        const bool along_u = std::fabs(Du) >= std::fabs(Dv);  // B lies in the direction of u: use the strips along v
        const f32 main_a = along_u ? Du : Dv, side_a = along_u ? Dv : Du, main_b = along_u ? Eu : Ev,
                  side_b = along_u ? Ev : Eu;
        if (std::fabs(main_a) < 12 || std::fabs(main_a) > 60 || std::fabs(side_a) > 14) continue;
        const vector<Texture>& textures_b = nb[0] == 2 ? above2 : nb[0] ? above : here;
        // first strip at the cut, and the direction away from the cut, on both sides
        const f32 cut_a = main_a / 2, cut_b = -main_b / 2;
        const int start_a = main_a > 0 ? (int)std::floor((cut_a + 28) / STRIP_WIDTH + 0.25f) - 1
                                       : (int)std::ceil((cut_a + 28) / STRIP_WIDTH - 0.25f),
                  dir_a = main_a > 0 ? -1 : 1,
                  start_b = main_b > 0 ? (int)std::ceil((cut_b + 28) / STRIP_WIDTH - 0.25f)
                                       : (int)std::floor((cut_b + 28) / STRIP_WIDTH + 0.25f) - 1,
                  dir_b = main_b > 0 ? 1 : -1;
        vector<Strip> strip_b(B.n);
        vector<char> ok_b(B.n);
        vector<f32> clarity_b(B.n, -2);
        // mean strip at the cut; clarity = how alike the first two strips and the next two are
        auto prepare = [&](const Texture& T, int start, int dir, Strip& mean, f32& clarity) {
          if (!T.ok) return false;
          Strip p[STRIPS], x, y;
          for (int c = 0, i = start; c < CNT && i >= 0 && i < STRIPS; c++, i += dir)
            unpack((along_u ? T.along_v : T.along_u)[i], p[i]);
          if (average_strips(p, start, dir, 2, x) && average_strips(p, start + 2 * dir, dir, 2, y))
            for (int g = -2; g <= 2; g++) clarity = std::max(clarity, correlation(x, y, g));
          return average_strips(p, start, dir, CNT, mean);
        };
        const int kind = ((along_u ? STRIPS + 2 : 0) + std::max(-1, std::min(STRIPS, start_a)) + 1) * 2 + (dir_a > 0);
        for (int i = 0; i < A.n; i++) {
          Kept& k = kept[i * KINDS + kind];
          if (known[i * KINDS + kind]) continue;
          known[i * KINDS + kind] = 1;
          k.clarity = -2;
          k.ok = prepare(here[place[A.first + i]], start_a, dir_a, k.mean, k.clarity);
        }
        for (int j = 0; j < B.n; j++)
          ok_b[j] = prepare(textures_b[place[B.first + j]], start_b, dir_b, strip_b[j], clarity_b[j]);
        const int lag0 = (int)lround(side_a);
        if (!along_u && du < 0)  // u runs the other way in B: turn its strips round
          for (auto& p : strip_b) {
            for (int k = 0; k < DEPTHS; k++) std::reverse(p.value[k], p.value[k] + LENGTH);
            std::reverse(p.weight, p.weight + LENGTH);
          }
        for (int i = 0; i < A.n; i++) {
          const Kept& mine = kept[i * KINDS + kind];
          f32 unused;
          const Grid& g = grids[A.first + i];
          const f32 u = along_u ? cut_a : side_a / 2, v = along_u ? side_a / 2 : cut_a, t = height(g, u, v, unused);
          f32 p[3];  // point of sheetlet i on the cut
          for (int k = 0; k < 3; k++) p[k] = g.centre[k] + u * g.uaxis[k] + v * va[k] + t * g.normal[k];
          for (int j = 0; j < B.n; j++) {
            const Grid& e = grids[B.first + j];
            const f32 u2 = along_u ? cut_b : -side_b / 2, v2 = along_u ? -side_b / 2 : cut_b,
                      t2 = height(e, u2, v2, unused);
            f32 r[3];  // from there to the same place on sheetlet j
            for (int k = 0; k < 3; k++) r[k] = e.centre[k] + u2 * e.uaxis[k] + v2 * vb[k] + t2 * e.normal[k] - p[k];
            const f32 gap = dot3(r, ga.normal) * A.out;
            if (std::fabs(gap) > GAP) continue;
            f32 similarity = -2;
            if (mine.ok && ok_b[j])
              for (int d = -LAG; d <= LAG; d++)  // place x along the strip in A is x - side_a in B
                similarity = std::max(similarity, correlation(mine.mean, strip_b[j], lag0 + d));
            out.push_back({A.first + i, B.first + j, similarity, gap, mine.clarity, clarity_b[j], main_a, side_a});
          }
        }
      }
    }
    here.swap(above);
    above.swap(above2);
  }
  i64 n = 0;
  FILE* f = fopen(argv[9], "wb");
  bool good = f;
  for (auto& v : found) {
    good = good && fwrite(v.data(), sizeof(Pair), v.size(), f) == v.size();
    n += v.size();
  }
  if (!good || fclose(f)) {
    fprintf(stderr, "cannot write %s\n", argv[9]);
    return 1;
  }
  fprintf(stderr, "sheetlets %d, with texture %.3f, pairs %lld, %.1fs\n", count,
          with_texture / (double)std::max<i64>(1, total), (long long)n, omp_get_wtime() - t0);
  return 0;
}
