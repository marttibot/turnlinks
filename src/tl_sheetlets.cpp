// tl_sheetlets: binary surface prediction -> locally flattened surface pieces ("sheetlets") and the links between them.
// Part of TurnLinks. MIT licence.
//
// usage : tl_sheetlets bits nz ny nx z0 y0 x0 layer0 layer1 OUT
//         bits: a box of nz x ny x nx voxels of the binary surface volume, 1 bit per voxel, packed along x
//         (numpy.packbits order). z0 y0 x0: global voxel of its first bit, multiples of 3. layer0 .. layer1 - 1: the
//         window layers to make. The box must reach 48 voxels further than these layers.
// output: OUT.sl, OUT.rel, OUT.nd and, with HG=1, OUT.hg; the records are described in tl_common.h
// tl_run.py prepares the input. Settings are environment variables, see docs/SETTINGS.md.
//
// Windows sit on a fixed global lattice (28 x 28 x 24 voxels), so neighbouring chunks that share one window layer agree
// on it exactly.
#include <omp.h>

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
typedef uint32_t u32;

struct V3 {
  f32 x, y, z;
};
static inline V3 operator-(V3 a, V3 b) { return {a.x - b.x, a.y - b.y, a.z - b.z}; }
static inline f32 dot(V3 a, V3 b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
static inline V3 cross(V3 a, V3 b) { return {a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x}; }
static inline V3 unit(V3 a) {
  f32 l = std::sqrt(dot(a, a)) + 1e-20f;
  return {a.x / l, a.y / l, a.z / l};
}

struct SurfacePoint {
  V3 at, normal;
  f32 coherence;  // 0..1: how clearly the prediction has one direction here
};
struct Sheetlet {
  int window;
  V3 centre, normal;
  f32 height, support, points;
};

// Eigenvalues (decreasing) and eigenvectors (rows of v) of a symmetric 3 x 3 matrix a = xx, yy, zz, xy, xz, yz, by
// Jacobi rotations.
static void eigen3(const double a[6], double w[3], double v[3][3]) {
  double A[3][3] = {{a[0], a[3], a[4]}, {a[3], a[1], a[5]}, {a[4], a[5], a[2]}},
         V[3][3] = {{1, 0, 0}, {0, 1, 0}, {0, 0, 1}};
  for (int it = 0; it < 40; it++) {
    int p = 0, q = 1;  // largest element off the diagonal
    double m = std::fabs(A[0][1]);
    if (std::fabs(A[0][2]) > m) {
      m = std::fabs(A[0][2]);
      p = 0;
      q = 2;
    }
    if (std::fabs(A[1][2]) > m) {
      m = std::fabs(A[1][2]);
      p = 1;
      q = 2;
    }
    if (m < 1e-12 * (std::fabs(A[0][0]) + std::fabs(A[1][1]) + std::fabs(A[2][2]) + 1e-30)) break;
    double theta = (A[q][q] - A[p][p]) / (2 * A[p][q]),
           t = (theta >= 0 ? 1 : -1) / (std::fabs(theta) + std::sqrt(theta * theta + 1)), c = 1 / std::sqrt(t * t + 1),
           s = t * c;
    for (int k = 0; k < 3; k++) {
      double x = A[k][p], y = A[k][q];
      A[k][p] = c * x - s * y;
      A[k][q] = s * x + c * y;
    }
    for (int k = 0; k < 3; k++) {
      double x = A[p][k], y = A[q][k];
      A[p][k] = c * x - s * y;
      A[q][k] = s * x + c * y;
    }
    for (int k = 0; k < 3; k++) {
      double x = V[k][p], y = V[k][q];
      V[k][p] = c * x - s * y;
      V[k][q] = s * x + c * y;
    }
  }
  int o[3] = {0, 1, 2};
  std::sort(o, o + 3, [&](int i, int j) { return A[i][i] > A[j][j]; });
  for (int i = 0; i < 3; i++) {
    w[i] = A[o[i]][o[i]];
    for (int k = 0; k < 3; k++) v[i][k] = V[k][o[i]];
  }
}

// Solves A x = b for a symmetric positive definite matrix; false when it is not.
template <int N>
static bool cholesky(double A[N][N], const double b[N], double x[N]) {
  double L[N][N] = {};
  for (int i = 0; i < N; i++)
    for (int j = 0; j <= i; j++) {
      double s = A[i][j];
      for (int k = 0; k < j; k++) s -= L[i][k] * L[j][k];
      if (i == j) {
        if (s <= 1e-12) return false;
        L[i][i] = std::sqrt(s);
      } else
        L[i][j] = s / L[j][j];
    }
  double y[N];
  for (int i = 0; i < N; i++) {
    double s = b[i];
    for (int k = 0; k < i; k++) s -= L[i][k] * y[k];
    y[i] = s / L[i][i];
  }
  for (int i = N - 1; i >= 0; i--) {
    double s = y[i];
    for (int k = i + 1; k < N; k++) s -= L[k][i] * x[k];
    x[i] = s / L[i][i];
  }
  return true;
}

int main(int argc, char** argv) {
  if (argc < 11) {
    fprintf(stderr,
            "usage: tl_sheetlets bits nz ny nx z0 y0 x0 layer0 layer1 out\n  z0,y0,x0: global voxel of the first bit "
            "(multiples of 3); layers layer0..layer1-1 are window layers of the global lattice\n");
    return 1;
  }
  std::string bits_file = argv[1], prefix = argv[10];
  const int nz = atoi(argv[2]), ny = atoi(argv[3]), nx = atoi(argv[4]), box_z = atoi(argv[5]), box_y = atoi(argv[6]),
            box_x = atoi(argv[7]), layer0 = atoi(argv[8]), layer1 = atoi(argv[9]);
  const int BLOCK = 3, STEP = (int)setting("STEP", 28), STEPZ = (int)setting("STEPZ", 24);
  const double RT = setting("RT", 28), RN = setting("RN", 30), MINSEP = setting("MINSEP", 2.6),
               MINSUP = setting("MINSUP", 0.06);
  const f32 MINCOH = setting("MINCOH", 0.4), MAXEXT = setting("MAXEXT", 3.6), SPLIT = setting("SPLIT", 0.9),
            SPLITH = setting("SPLITH", 1.3);
  if (box_z % BLOCK || box_y % BLOCK || box_x % BLOCK) {
    fprintf(stderr, "offsets must be multiples of %d\n", BLOCK);
    return 1;
  }
  double t0 = omp_get_wtime();
  auto report = [&](const char* s) { fprintf(stderr, "[%.1fs] %s\n", omp_get_wtime() - t0, s); };
  const i64 row_bytes = (nx + 7) / 8;
  vector<uint8_t> bits((i64)nz * ny * row_bytes);
  {
    FILE* f = fopen(bits_file.c_str(), "rb");
    if (!f || fread(bits.data(), 1, bits.size(), f) != bits.size()) {
      fprintf(stderr, "cannot read %s\n", bits_file.c_str());
      return 1;
    }
    fclose(f);
  }
  auto is_surface = [&](int z, int y, int x) -> int {
    if (z < 0 || y < 0 || x < 0 || z >= nz || y >= ny || x >= nx) return 0;
    return (bits[((i64)z * ny + y) * row_bytes + (x >> 3)] >> (7 - (x & 7))) & 1;
  };
  const int bz = nz / BLOCK, by = (ny + BLOCK - 1) / BLOCK,
            bx = (nx + BLOCK - 1) / BLOCK;  // blocks of 3 x 3 x 3 voxels
  const i64 plane = (i64)by * bx;

  // ==== 1. Surface points: at most a few per block, in the middle of the predicted sheet, with a normal from the
  // structure tensor. Computed in slabs of SUB blocks, so that the tensor field never covers the whole chunk.
  const int SUB = (int)setting("SUB", 16);  // in blocks
  typedef std::array<f32, 6> Tensor;        // xx, yy, zz, xy, xz, yz
  vector<vector<SurfacePoint>> points_of_layer(bz);
  const f32 k[3] = {0.4026f, 0.2442f, 0.0545f};  // Gaussian over 5 places, sigma 1
  vector<Tensor> raw, smooth_z, smooth_y, smoothed;
  int raw0 = 0, raw1 = 0;  // raw holds the block layers raw0 .. raw1 - 1
  for (int slab = 0; slab < bz; slab += SUB) {
    const int top = std::min(bz, slab + SUB), s0 = std::max(0, slab - 2), s1 = std::min(bz, top + 2);
    int c0 = s0;  // first layer still to be made; the ones that the slab below has made are taken over
    {
      vector<Tensor> t((s1 - s0) * plane, Tensor{0, 0, 0, 0, 0, 0});
      if (raw1 > s0) {
        std::copy(raw.begin() + (s0 - raw0) * plane, raw.begin() + (raw1 - raw0) * plane, t.begin());
        c0 = raw1;
      }
      raw.swap(t);
      raw0 = s0;
      raw1 = s1;
    }
    const int z0 = std::max(0, c0 * BLOCK - 3), z1 = std::min(nz, s1 * BLOCK + 3), dz = z1 - z0;
#pragma omp parallel for schedule(dynamic, 1)
    for (int strip = 0; strip < by; strip += 16) {  // strips of 16 blocks in y
      const int y0 = strip * BLOCK - 4, y1 = std::min(ny, (strip + 16) * BLOCK) + 4, H = y1 - y0;
      static thread_local vector<f32> a, b;
      a.assign((i64)dz * H * nx, 0);
      auto row = [&](int z, int y) { return ((i64)z * H + y) * nx; };
      bool any = false;
      for (int z = 0; z < dz; z++)  // unpack
        for (int y = 0; y < H; y++) {
          int yy = y + y0;
          if (yy < 0 || yy >= ny) continue;
          const uint8_t* r = &bits[((i64)(z + z0) * ny + yy) * row_bytes];
          f32* p = &a[row(z, y)];
          for (i64 q = 0; q < row_bytes; q++)
            if (r[q]) {
              any = true;
              for (int e = 0; e < 8 && q * 8 + e < nx; e++) p[q * 8 + e] = (r[q] >> (7 - e)) & 1;
            }
        }
      if (!any) continue;
      b.assign((i64)dz * H * nx, 0);
      for (int z = 0; z < dz; z++)  // smooth along x, y and z
        for (int y = 0; y < H; y++) {
          const f32* __restrict p = &a[row(z, y)];
          f32* __restrict q = &b[row(z, y)];
          for (int x = 2; x < nx - 2; x++)
            q[x] = k[0] * p[x] + k[1] * (p[x - 1] + p[x + 1]) + k[2] * (p[x - 2] + p[x + 2]);
        }
      for (int z = 0; z < dz; z++)
        for (int y = 0; y < H; y++) {
          f32* __restrict q = &a[row(z, y)];
          const f32 *p0 = &b[row(z, y)], *p1 = &b[row(z, std::max(0, y - 1))], *p2 = &b[row(z, std::min(H - 1, y + 1))],
                    *p3 = &b[row(z, std::max(0, y - 2))], *p4 = &b[row(z, std::min(H - 1, y + 2))];
          for (int x = 0; x < nx; x++) q[x] = k[0] * p0[x] + k[1] * (p1[x] + p2[x]) + k[2] * (p3[x] + p4[x]);
        }
      for (int z = 0; z < dz; z++)
        for (int y = 0; y < H; y++) {
          f32* __restrict q = &b[row(z, y)];
          const f32 *p0 = &a[row(z, y)], *p1 = &a[row(std::max(0, z - 1), y)],
                    *p2 = &a[row(std::min(dz - 1, z + 1), y)], *p3 = &a[row(std::max(0, z - 2), y)],
                    *p4 = &a[row(std::min(dz - 1, z + 2), y)];
          for (int x = 0; x < nx; x++) q[x] = k[0] * p0[x] + k[1] * (p1[x] + p2[x]) + k[2] * (p3[x] + p4[x]);
        }
      // sums of the gradient products per block, a row of blocks at a time
      static thread_local vector<f32> sums;
      for (int Z = c0; Z < s1; Z++)
        for (int Y = strip; Y < std::min(by, strip + 16); Y++) {
          sums.assign(6 * (nx + 2), 0);
          f32* __restrict xx = &sums[0];
          f32* __restrict yy = xx + nx + 2;
          f32* __restrict zz = yy + nx + 2;
          f32* __restrict xy = zz + nx + 2;
          f32* __restrict xz = xy + nx + 2;
          f32* __restrict yz = xz + nx + 2;
          for (int gz = Z * BLOCK; gz < std::min(nz, (Z + 1) * BLOCK); gz++)
            for (int gy = Y * BLOCK; gy < std::min(ny, (Y + 1) * BLOCK); gy++) {
              const int z = gz - z0, y = gy - y0;
              const f32 *c = &b[row(z, y)], *yp = &b[row(z, y + 1)], *ym = &b[row(z, y - 1)],
                        *zp = &b[row(std::min(dz - 1, z + 1), y)], *zm = &b[row(std::max(0, z - 1), y)];
#pragma omp simd
              for (int x = 1; x < nx - 1; x++) {
                const f32 dx = c[x + 1] - c[x - 1], dy = yp[x] - ym[x], dz1 = zp[x] - zm[x];
                xx[x] += dx * dx;
                yy[x] += dy * dy;
                zz[x] += dz1 * dz1;
                xy[x] += dx * dy;
                xz[x] += dx * dz1;
                yz[x] += dy * dz1;
              }
            }
          Tensor* t = &raw[((i64)(Z - s0) * by + Y) * bx];
          for (int q = 0; q < 6; q++) {
            const f32* p = &sums[q * (nx + 2)];
            for (int X = 0; X < bx; X++) t[X][q] = p[X * 3] + p[X * 3 + 1] + p[X * 3 + 2];
          }
        }
    }
    // smooth the tensor over 5 blocks in every direction
    const i64 cells = (top - slab) * plane;
    smooth_z.resize(cells);
    smooth_y.resize(cells);
    smoothed.resize(cells);
#pragma omp parallel for schedule(dynamic, 1)
    for (int z = slab; z < top; z++) {
      auto layer = [&](int l) { return (const f32*)&raw[(std::max(0, std::min(bz - 1, l)) - s0) * plane]; };
      const f32 *p0 = layer(z), *p1 = layer(z - 1), *p2 = layer(z + 1), *p3 = layer(z - 2), *p4 = layer(z + 2);
      f32* __restrict o = (f32*)&smooth_z[(z - slab) * plane];
      for (i64 i = 0; i < plane * 6; i++) o[i] = k[0] * p0[i] + k[1] * (p1[i] + p2[i]) + k[2] * (p3[i] + p4[i]);
      for (int y = 0; y < by; y++) {
        auto line = [&](int l) {
          return (const f32*)&smooth_z[((i64)(z - slab) * by + std::max(0, std::min(by - 1, l))) * bx];
        };
        const f32 *q0 = line(y), *q1 = line(y - 1), *q2 = line(y + 1), *q3 = line(y - 2), *q4 = line(y + 2);
        f32* __restrict u = (f32*)&smooth_y[((i64)(z - slab) * by + y) * bx];
        for (i64 i = 0; i < (i64)bx * 6; i++) u[i] = k[0] * q0[i] + k[1] * (q1[i] + q2[i]) + k[2] * (q3[i] + q4[i]);
      }
      for (int y = 0; y < by; y++) {
        const Tensor* p = &smooth_y[((i64)(z - slab) * by + y) * bx];
        Tensor* o2 = &smoothed[((i64)(z - slab) * by + y) * bx];
        for (int x = 0; x < bx; x++) {
          const Tensor &q0 = p[x], &q1 = p[std::max(0, x - 1)], &q2 = p[std::min(bx - 1, x + 1)],
                       &q3 = p[std::max(0, x - 2)], &q4 = p[std::min(bx - 1, x + 2)];
          for (int q = 0; q < 6; q++) o2[x][q] = k[0] * q0[q] + k[1] * (q1[q] + q2[q]) + k[2] * (q3[q] + q4[q]);
        }
      }
    }
#pragma omp parallel for schedule(dynamic, 1)
    for (int z = slab; z < top; z++)
      for (int y = 0; y < by; y++) {
        const uint8_t* rows[9] = {};  // the 9 rows of voxels of this row of blocks
        for (int c = 0; c < BLOCK; c++)
          for (int b = 0; b < BLOCK; b++)
            if (z * BLOCK + c < nz && y * BLOCK + b < ny)
              rows[c * 3 + b] = &bits[((i64)(z * BLOCK + c) * ny + y * BLOCK + b) * row_bytes];
        for (int x = 0; x < bx; x++) {
          V3 p[27];  // surface voxels of the block
          int np = 0;
          const int byte = (x * BLOCK) >> 3, shift = 13 - ((x * BLOCK) & 7);
          for (int i = 0; i < 9; i++) {
            if (!rows[i]) continue;
            int three = ((rows[i][byte] << 8 | (byte + 1 < row_bytes ? rows[i][byte + 1] : 0)) >> shift) & 7;
            if (!three) continue;
            for (int a = 0; a < BLOCK; a++)
              if (three >> (2 - a) & 1 && x * BLOCK + a < nx)
                p[np++] = {f32(x * BLOCK + a), f32(y * BLOCK + i % 3), f32(z * BLOCK + i / 3)};
          }
          if (np < 3 || np >= 27) continue;
          double a[6], w[3], v[3][3];
          const Tensor& s = smoothed[((i64)(z - slab) * by + y) * bx + x];
          for (int q = 0; q < 6; q++) a[q] = s[q];
          eigen3(a, w, v);
          const double trace = w[0] + w[1] + w[2];
          if (trace <= 0) continue;
          const f32 coherence = (w[0] - w[1]) / trace;
          if (coherence < MINCOH) continue;
          const V3 n = {(f32)v[0][0], (f32)v[0][1], (f32)v[0][2]};
          // voxels sorted along the normal; a gap of more than 1.2 voxels separates two sheets
          std::pair<f32, int> depth[27];
          for (int i = 0; i < np; i++) depth[i] = {dot(p[i], n), i};
          std::sort(depth, depth + np);
          for (int i = 1, start = 0; i <= np; i++)
            if (i == np || depth[i].first - depth[i - 1].first > 1.2f) {
              const int c = i - start;
              if (c >= 3) {
                V3 m = {0, 0, 0};
                for (int j = start; j < i; j++) {
                  const V3& q = p[depth[j].second];
                  m.x += q.x;
                  m.y += q.y;
                  m.z += q.z;
                }
                m.x /= c;
                m.y /= c;
                m.z /= c;
                // how far does the prediction reach to both sides? Too thick: several sheets fused, no point here
                f32 lo = 0, hi = 0;
                while (lo < 6 && is_surface(lround(m.z - n.z * (lo + .5f)), lround(m.y - n.y * (lo + .5f)),
                                            lround(m.x - n.x * (lo + .5f))))
                  lo += .5f;
                while (hi < 6 && is_surface(lround(m.z + n.z * (hi + .5f)), lround(m.y + n.y * (hi + .5f)),
                                            lround(m.x + n.x * (hi + .5f))))
                  hi += .5f;
                if (lo + hi <= MAXEXT) {
                  const f32 e = (hi - lo) / 2;  // to the middle of the sheet
                  m.x += n.x * e;
                  m.y += n.y * e;
                  m.z += n.z * e;
                  points_of_layer[z].push_back({m, n, coherence});
                }
              }
              start = i;
            }
        }
      }
  }
  vector<SurfacePoint> points;
  {
    size_t s = 0;
    for (auto& t : points_of_layer) s += t.size();
    points.reserve(s);
    for (auto& t : points_of_layer) {
      points.insert(points.end(), t.begin(), t.end());
      vector<SurfacePoint>().swap(t);
    }
  }
  const int point_count = points.size();
  vector<uint8_t>().swap(bits);
  // sort the points by block: those of block b are points[head[b]] .. points[head[b + 1] - 1]
  const i64 block_count = bz * plane;
  vector<u32> head(block_count + 1, 0);
  auto block_of = [&](const V3& c) {
    int z = std::min(bz - 1, std::max(0, (int)(c.z / BLOCK))), y = std::min(by - 1, std::max(0, (int)(c.y / BLOCK))),
        x = std::min(bx - 1, std::max(0, (int)(c.x / BLOCK)));
    return ((i64)z * by + y) * bx + x;
  };
  {
    for (auto& q : points) head[block_of(q.at) + 1]++;
    for (i64 i = 0; i < block_count; i++) head[i + 1] += head[i];
    vector<SurfacePoint> sorted(point_count);
    vector<u32> next(head.begin(), head.end() - 1);
    for (auto& q : points) sorted[next[block_of(q.at)]++] = q;
    points.swap(sorted);
  }
  fprintf(stderr, "surface points %d\n", point_count);
  report("points");

  // ==== 2. Windows on the global lattice. In every window the points are flattened by one common shape; then each
  // sheet is one height, and the heights are the sheetlets.
  const int wy0 = box_y / STEP, wx0 = box_x / STEP, wy = (box_y + ny) / STEP - wy0 + 1,
            wx = (box_x + nx) / STEP - wx0 + 1, wz = layer1 - layer0;
  const i64 window_count = (i64)wz * wy * wx;
  vector<vector<Sheetlet>> sheetlets(window_count);
  vector<vector<std::pair<int, int>>> members(window_count);  // point, sheetlet of the window
  vector<V3> centres(window_count);
  vector<f32> residuals(window_count, 0);
  const bool HG = setting("HG", 0) > 0;
  vector<vector<Grid>> grids(HG ? window_count : 0);
#pragma omp parallel
  {
    // point of a window: height t along the window normal, place (u, v) in the window plane, slope of its sheet there
    struct Local {
      f32 t, u, v, slope_u, slope_v, weight;
      int point;
    };
    vector<Local> local;
    vector<double> column[6], slope_j[2][7], pull;  // the same by columns: t, u, v, both slopes, weight; see 2b
    vector<f32> flat, density, peaks, near_middle;
    vector<std::pair<f32, int>> candidates;
    vector<int> near;
#pragma omp for schedule(dynamic, 64)
    for (i64 wi = 0; wi < window_count; wi++) {
      const int z = wi / ((i64)wy * wx), y = (wi / wx) % wy, x = wi % wx;
      const V3 c = {f32((x + wx0) * STEP + STEP / 2 - box_x), f32((y + wy0) * STEP + STEP / 2 - box_y),
                    f32((z + layer0) * STEPZ + STEPZ / 2 - box_z)};
      centres[wi] = c;

      // 2a. window normal: main direction of the point normals, nearer points count more
      const double reach = std::max(RT, RN);
      const int R = (int)std::ceil(reach / BLOCK) + 1, cz = (int)std::floor(c.z / BLOCK),
                cy = (int)std::floor(c.y / BLOCK), cx = (int)std::floor(c.x / BLOCK);
      near.clear();
      double a[6] = {0};
      for (int dz = -R; dz <= R; dz++) {
        const int Z = cz + dz;
        if (Z < 0 || Z >= bz) continue;
        for (int dy = -R; dy <= R; dy++) {
          const int Y = cy + dy;
          if (Y < 0 || Y >= by) continue;
          const int X0 = std::max(0, cx - R), X1 = std::min(bx - 1, cx + R);
          if (X0 > X1) continue;
          const i64 r0 = ((i64)Z * by + Y) * bx;
          for (u32 j = head[r0 + X0]; j < head[r0 + X1 + 1]; j++) {
            const V3 d = points[j].at - c;
            const f32 r2 = dot(d, d);
            if (r2 > reach * reach) continue;
            near.push_back(j);
            const double w = std::exp(-r2 / 288.0);
            const V3& n = points[j].normal;
            a[0] += w * n.x * n.x;
            a[1] += w * n.y * n.y;
            a[2] += w * n.z * n.z;
            a[3] += w * n.x * n.y;
            a[4] += w * n.x * n.z;
            a[5] += w * n.y * n.z;
          }
        }
      }
      if (near.size() < 40) continue;
      double w[3], v[3][3];
      eigen3(a, w, v);
      if (w[0] < 0.7 * (w[0] + w[1] + w[2])) continue;  // no common direction, for example at a sharp fold
      const V3 normal = {(f32)v[0][0], (f32)v[0][1], (f32)v[0][2]},
               uaxis = unit(std::fabs(normal.z) < 0.9f ? cross(normal, V3{0, 0, 1}) : cross(normal, V3{0, 1, 0})),
               vaxis = cross(normal, uaxis);
      local.clear();
      for (int j : near) {
        const V3 d = points[j].at - c;
        const f32 t = dot(d, normal), u = dot(d, uaxis), vv = dot(d, vaxis);
        if (std::fabs(t) > RN || u * u + vv * vv > RT * RT) continue;
        const f32 nt = dot(points[j].normal, normal);
        if (std::fabs(nt) < 0.6f) continue;
        local.push_back(
            {t, u, vv, dot(points[j].normal, uaxis) / nt, dot(points[j].normal, vaxis) / nt, points[j].coherence, j});
      }
      if (local.size() < 30) continue;

      // 2b. flattening coordinate  h = t + s0 u + s1 v + s2 u^2/2 + s3 u v + s4 v^2/2 + s5 t u + s6 t v: tilt, bend and
      // fanning that all sheets of the window share. First from the point normals (robust least squares) ...
      double shape[7] = {0};
      const int N = local.size();
      for (auto& q : column) q.resize(N);
      for (auto& j : slope_j)
        for (auto& q : j) q.resize(N);
      pull.resize(N);
      double *T = column[0].data(), *U = column[1].data(), *V = column[2].data(), *SU = column[3].data(),
             *SV = column[4].data(), *WT = column[5].data();
      for (int i = 0; i < N; i++) {
        const Local& p = local[i];
        const double t = p.t, u = p.u, vv = p.v, su = p.slope_u, sv = p.slope_v;
        T[i] = t;
        U[i] = u;
        V[i] = vv;
        SU[i] = su;
        SV[i] = sv;
        // derivatives of the slopes in u and in v by the 7 coefficients
        const double j1[7] = {1, 0, u, vv, 0, t - su * u, -su * vv}, j2[7] = {0, 1, 0, u, vv, -sv * u, t - sv * vv};
        for (int g = 0; g < 7; g++) {
          slope_j[0][g][i] = j1[g];
          slope_j[1][g][i] = j2[g];
        }
      }
      {
        const double* __restrict t = T;
        const double* __restrict u = U;
        const double* __restrict vv = V;
        double* __restrict o = WT;
#pragma omp simd
        for (int i = 0; i < N; i++) o[i] = std::exp(-(t[i] * t[i]) / 392.0 - (u[i] * u[i] + vv[i] * vv[i]) / 512.0);
        for (int i = 0; i < N; i++) o[i] *= local[i].weight;
      }
      // weighted normal equations of 7 unknowns from columns j (one or two rows per point) and right-hand sides e
      auto equations = [&](const vector<double>(*j)[7], const double* const* e, int sides, double A[7][7],
                           double b[7]) {
        const double* __restrict w = pull.data();
        for (int g = 0; g < 7; g++) {
          double q = 0;
          for (int r = 0; r < sides; r++) {
            const double* __restrict x = j[r][g].data();
            const double* __restrict y = e[r];
#pragma omp simd reduction(+ : q)
            for (int i = 0; i < N; i++) q += w[i] * x[i] * y[i];
          }
          b[g] = q;
          for (int h = g; h < 7; h++) {
            double p = 0;
            for (int r = 0; r < sides; r++) {
              const double* __restrict x = j[r][g].data();
              const double* __restrict y = j[r][h].data();
#pragma omp simd reduction(+ : p)
              for (int i = 0; i < N; i++) p += w[i] * x[i] * y[i];
            }
            A[g][h] = A[h][g] = p;
          }
        }
      };
      for (int it = 0; it < 4; it++) {
        double A[7][7], b[7], solution[7];
        {
          double* __restrict o = pull.data();
          const double* __restrict t = T;
          const double* __restrict u = U;
          const double* __restrict vv = V;
          const double* __restrict su = SU;
          const double* __restrict sv = SV;
          const double* __restrict w = WT;
          if (it == 0)
            std::copy(w, w + N, o);
          else
#pragma omp simd
            for (int i = 0; i < N; i++) {
              const double k = 1 + shape[5] * u[i] + shape[6] * vv[i],
                           eu = su[i] * k - (shape[0] + shape[2] * u[i] + shape[3] * vv[i] + shape[5] * t[i]),
                           ev = sv[i] * k - (shape[1] + shape[3] * u[i] + shape[4] * vv[i] + shape[6] * t[i]);
              o[i] = w[i] / (1 + (eu * eu + ev * ev) / 0.01);
            }
        }
        const double* sides[2] = {SU, SV};
        equations(slope_j, sides, 2, A, b);
        const double scale = A[0][0] + 1e-9;  // weak pull towards a flat shape
        A[0][0] += 1e-4 * scale;
        A[1][1] += 1e-4 * scale;
        for (int i = 2; i < 5; i++) A[i][i] += scale * 4;
        for (int i = 5; i < 7; i++) A[i][i] += scale * 8;
        if (!cholesky<7>(A, b, solution)) break;
        memcpy(shape, solution, sizeof shape);
      }
      flat.resize(local.size());
      for (size_t i = 0; i < local.size(); i++) {
        const Local& p = local[i];
        flat[i] = p.t + shape[0] * p.u + shape[1] * p.v + .5 * shape[2] * p.u * p.u + shape[3] * p.u * p.v +
                  .5 * shape[4] * p.v * p.v + shape[5] * p.t * p.u + shape[6] * p.t * p.v;
      }
      // histogram of the flattened heights, bins of half a voxel, smoothed with sigma 0.6 voxels
      near_middle.resize(N);
      {
        f32* __restrict o = near_middle.data();
        const double* __restrict u = U;
        const double* __restrict vv = V;
#pragma omp simd
        for (int i = 0; i < N; i++) o[i] = std::exp(-(f32)(u[i] * u[i] + vv[i] * vv[i]) / 800.f);
        for (int i = 0; i < N; i++) o[i] *= local[i].weight;
      }
      auto make_density = [&]() {
        const int bins = (int)(4 * RN) + 80, EDGE = 8;  // EDGE = spare bins on both sides
        density.assign(bins + 2 * EDGE, 0);
        for (int i = 0; i < N; i++) {
          const f32 b = (flat[i] + (f32)RN + 20) * 2 - 0.5f;
          const int k = (int)std::floor(b);
          if (k < -4 || k > bins + 3) continue;
          const f32 fr = b - k, ww = near_middle[i];
          f32* __restrict o = &density[k - 3 + EDGE];
#pragma omp simd
          for (int d = 0; d < 8; d++) {
            const f32 e = ((d - 3) - fr) * 0.5f;
            o[d] += ww * std::exp(-e * e / 0.72f);
          }
        }
        density.erase(density.begin(), density.begin() + EDGE);
        density.resize(bins);
      };
      // its peaks, strongest first, at least MINSEP voxels apart and at least a tenth of the third strongest
      auto find_peaks = [&]() {
        peaks.clear();
        candidates.clear();
        for (int k = 1; k + 1 < (int)density.size(); k++)
          if (density[k] > density[k - 1] && density[k] >= density[k + 1] && density[k] > 0)
            candidates.push_back({density[k], k});
        std::sort(candidates.rbegin(), candidates.rend());
        if (candidates.empty()) return;
        const f32 strong = candidates[std::min<size_t>(candidates.size() - 1, 2)].first;
        vector<int> accepted;
        for (auto& e : candidates) {
          if (e.first < 0.10f * strong) break;
          bool ok = true;
          for (int g : accepted)
            if (std::abs(g - e.second) * 0.5f < MINSEP) {
              ok = false;
              break;
            }
          if (ok) accepted.push_back(e.second);
        }
        std::sort(accepted.begin(), accepted.end());
        for (int k : accepted) {  // parabola through three bins
          const f32 l = density[k - 1], m = density[k], r = density[k + 1],
                    s = (l - r) / (2 * (l - 2 * m + r) + 1e-20f);
          peaks.push_back((k + 0.5f + std::max(-.5f, std::min(.5f, s))) / 2 - (f32)RN - 20);
        }
      };
      auto nearest = [&](f32 h, f32& distance) {  // peak next to a height, -1 = there are no peaks
        auto it = std::lower_bound(peaks.begin(), peaks.end(), h);
        distance = 1e9;
        int found = -1;
        if (it != peaks.end() && std::fabs(*it - h) < distance) {
          distance = std::fabs(*it - h);
          found = it - peaks.begin();
        }
        if (it != peaks.begin() && std::fabs(*(it - 1) - h) < distance) {
          distance = std::fabs(*(it - 1) - h);
          found = it - peaks.begin() - 1;
        }
        return found;
      };
      // ... then from the peaks: every point is drawn to the nearest peak, three rounds
      double residual = 0;
      static thread_local vector<double> height_j[7];  // derivatives of the flattened height by the 7 coefficients
      for (auto& q : height_j) q.resize(N);
      for (int i = 0; i < N; i++) {
        height_j[0][i] = U[i];
        height_j[1][i] = V[i];
        height_j[2][i] = .5 * U[i] * U[i];
        height_j[3][i] = U[i] * V[i];
        height_j[4][i] = .5 * V[i] * V[i];
        height_j[5][i] = T[i] * U[i];
        height_j[6][i] = T[i] * V[i];
      }
      for (int it = 0; it < 3; it++) {
        make_density();
        find_peaks();
        if (peaks.size() < 2) break;
        double A[7][7], b[7], change[7], sw = 0;
        residual = 0;
        static thread_local vector<double> miss;  // way to the nearest peak
        miss.resize(N);
        {
          double* __restrict o = pull.data();
          const double* __restrict t = T;
          const double* __restrict u = U;
          const double* __restrict vv = V;
#pragma omp simd
          for (int i = 0; i < N; i++) o[i] = std::exp(-(t[i] * t[i]) / 512. - (u[i] * u[i] + vv[i] * vv[i]) / 648.);
          for (int i = 0; i < N; i++) {
            f32 distance;
            const int k = nearest(flat[i], distance);
            const double e = k < 0 || distance > 1.6f ? 0 : peaks[k] - flat[i];
            miss[i] = e;
            o[i] = k < 0 || distance > 1.6f ? 0 : local[i].weight * o[i] / (1 + e * e);
            sw += o[i];
            residual += o[i] * e * e;
          }
        }
        const double* sides[1] = {miss.data()};
        equations(&height_j, sides, 1, A, b);
        if (sw < 10) break;
        residual = std::sqrt(residual / sw);
        A[0][0] += sw * 20;
        A[1][1] += sw * 20;
        for (int i = 2; i < 5; i++) A[i][i] += sw * 2e3;
        for (int i = 5; i < 7; i++) A[i][i] += sw * 4e3;
        if (!cholesky<7>(A, b, change)) break;
        for (int g = 0; g < 7; g++) shape[g] += change[g];
        for (size_t i = 0; i < local.size(); i++) {
          const Local& p = local[i];
          flat[i] += change[0] * p.u + change[1] * p.v + .5 * change[2] * p.u * p.u + change[3] * p.u * p.v +
                     .5 * change[4] * p.v * p.v + change[5] * p.t * p.u + change[6] * p.t * p.v;
        }
      }
      make_density();
      find_peaks();
      if (peaks.empty()) continue;

      // 2c. A peak can hold the end of one sheet and the start of the next one. So its points are grouped over the
      // window plane in cells of CELL voxels: neighbouring cells belong together when their heights agree, and groups
      // at clearly different heights become separate sheetlets.
      const int peak_count = peaks.size(), local_count = local.size();
      const int CELL = 6, HALF = (int)(RT / CELL) + 2, W = 2 * HALF + 1;  // W x W cells
      int all_cells = 0;                                                  // cells inside the window circle
      for (int i = -(int)RT; i <= RT; i += CELL)
        for (int j = -(int)RT; j <= RT; j += CELL)
          if (i * i + j * j <= RT * RT) all_cells++;
      vector<int> sheet_of(local_count, -1);  // point -> sheet
      vector<f32> sheet_height;
      {
        vector<vector<int>> points_of_peak(peak_count);
        for (int i = 0; i < local_count; i++) {
          f32 distance;
          const int k = nearest(flat[i], distance);
          if (k >= 0 && distance <= 1.5f) points_of_peak[k].push_back(i);
        }
        vector<f32> cell_sum(W * W), cell_n(W * W);
        vector<int> cell_group(W * W), stack;
        for (int k = 0; k < peak_count; k++) {
          if (SPLIT <= 0) {
            for (int i : points_of_peak[k]) sheet_of[i] = sheet_height.size();
            sheet_height.push_back(peaks[k]);
            continue;
          }
          std::fill(cell_sum.begin(), cell_sum.end(), 0.f);
          std::fill(cell_n.begin(), cell_n.end(), 0.f);
          std::fill(cell_group.begin(), cell_group.end(), -1);
          auto cell = [&](int i) {
            return ((int)std::floor(local[i].u / CELL) + HALF) * W + (int)std::floor(local[i].v / CELL) + HALF;
          };
          for (int i : points_of_peak[k]) {
            const int c = cell(i);
            cell_sum[c] += flat[i];
            cell_n[c] += 1;
          }
          struct Group {
            double sum = 0;
            int points = 0, cells = 0;
          };
          vector<Group> groups;
          for (int c0 = 0; c0 < W * W; c0++)
            if (cell_n[c0] > 0 && cell_group[c0] < 0) {
              const int g = groups.size();
              groups.push_back({});
              cell_group[c0] = g;
              stack.assign(1, c0);
              while (!stack.empty()) {
                const int c = stack.back();
                stack.pop_back();
                groups[g].sum += cell_sum[c];
                groups[g].points += (int)cell_n[c];
                groups[g].cells++;
                const int y = c / W, x = c % W;
                for (int dy = -1; dy <= 1; dy++)
                  for (int dx = -1; dx <= 1; dx++) {
                    const int Y = y + dy, X = x + dx;
                    if (Y < 0 || X < 0 || Y >= W || X >= W) continue;
                    const int e = Y * W + X;
                    if (cell_n[e] > 0 && cell_group[e] < 0 &&
                        std::fabs(cell_sum[e] / cell_n[e] - cell_sum[c] / cell_n[c]) <=
                            SPLIT * (dy && dx ? 1.3f : 1.f)) {
                      cell_group[e] = g;
                      stack.push_back(e);
                    }
                  }
              }
            }
          // largest group first; the others join a group at nearly the same height or stand alone
          vector<int> by_size(groups.size()), joined_to(groups.size(), -1);
          for (size_t i = 0; i < by_size.size(); i++) by_size[i] = i;
          std::sort(by_size.begin(), by_size.end(), [&](int x, int y) { return groups[x].points > groups[y].points; });
          vector<std::array<double, 3>> kept;  // sum of heights, points, number of the sheet
          for (int g : by_size) {
            const double h = groups[g].sum / groups[g].points;
            int found = -1;
            double best = SPLITH;
            for (size_t t = 0; t < kept.size(); t++) {
              const double d = std::fabs(kept[t][0] / kept[t][1] - h);
              if (d < best) {
                best = d;
                found = t;
              }
            }
            if (found < 0 && !kept.empty() && groups[g].cells < 5) continue;
            if (found < 0) {
              kept.push_back({0, 0, (double)sheet_height.size()});
              found = kept.size() - 1;
              sheet_height.push_back(0);
            }
            kept[found][0] += groups[g].sum;
            kept[found][1] += groups[g].points;
            joined_to[g] = found;
          }
          for (auto& t : kept) sheet_height[(int)t[2]] = t[0] / t[1];
          for (int i : points_of_peak[k]) {
            const int g = joined_to[cell_group[cell(i)]];
            if (g >= 0) sheet_of[i] = (int)kept[g][2];
          }
        }
      }
      {  // sort the sheets by height
        vector<int> o(sheet_height.size()), rank(sheet_height.size());
        for (size_t i = 0; i < o.size(); i++) o[i] = i;
        std::sort(o.begin(), o.end(), [&](int a, int b) { return sheet_height[a] < sheet_height[b]; });
        peaks.resize(sheet_height.size());
        for (size_t i = 0; i < o.size(); i++) {
          rank[o[i]] = i;
          peaks[i] = sheet_height[o[i]];
        }
        for (int& s : sheet_of)
          if (s >= 0) s = rank[s];
      }

      // 2d. sheetlets: mean position and normal of the points; those with too little support are left out
      const int sheet_count = peaks.size();
      vector<uint8_t> occupied((size_t)sheet_count * W * W, 0);
      vector<double> n_points(sheet_count, 0);
      vector<std::array<double, 6>> sums(sheet_count, std::array<double, 6>{});
      vector<std::pair<int, int>> assigned;
      for (int i = 0; i < local_count; i++) {
        const int s = sheet_of[i];
        if (s < 0) continue;
        const Local& p = local[i];
        occupied[(size_t)s * W * W + ((int)std::floor(p.u / CELL) + HALF) * W + (int)std::floor(p.v / CELL) + HALF] = 1;
        n_points[s] += 1;
        auto& A = sums[s];
        const SurfacePoint& q = points[p.point];
        const f32 sign = dot(q.normal, normal) > 0 ? 1 : -1;
        A[0] += q.at.x;
        A[1] += q.at.y;
        A[2] += q.at.z;
        A[3] += sign * q.normal.x;
        A[4] += sign * q.normal.y;
        A[5] += sign * q.normal.z;
        assigned.push_back({p.point, s});
      }
      vector<int> number(sheet_count, -1);  // sheet -> place of its sheetlet in the window
      for (int i = 0; i < sheet_count; i++) {
        int cells = 0;
        for (int g = 0; g < W * W; g++) cells += occupied[(size_t)i * W * W + g];
        const f32 support = cells / (f32)all_cells;
        if (n_points[i] < 6 || support < MINSUP) continue;
        number[i] = sheetlets[wi].size();
        sheetlets[wi].push_back(
            {(int)wi,
             {(f32)(sums[i][0] / n_points[i]), (f32)(sums[i][1] / n_points[i]), (f32)(sums[i][2] / n_points[i])},
             unit({(f32)sums[i][3], (f32)sums[i][4], (f32)sums[i][5]}),
             peaks[i],
             support,
             (f32)n_points[i]});
      }
      for (auto& e : assigned)
        if (number[e.second] >= 0) members[wi].push_back({e.first, number[e.second]});
      residuals[wi] = residual;

      // 2e. height map: residual height of the points, smoothed onto a 9 x 9 grid, on top of the common shape
      if (HG) {
        const int K = sheetlets[wi].size();
        vector<f32> sw(K * 81, 0.f), sr(K * 81, 0.f);
        f32 kernel[2][64];
        for (int i = 0; i < local_count; i++) {
          const int s = sheet_of[i];
          if (s < 0 || number[s] < 0) continue;
          const Local& p = local[i];
          const f32 r = flat[i] - peaks[s];
#pragma omp simd
          for (int g = 0; g < 16; g++) {
            const f32 a = p.u + 28 - 7 * g, b = p.v + 28 - 7 * g;
            kernel[0][g] = std::exp(-a * a / 60.f);
            kernel[1][g] = std::exp(-b * b / 60.f);
          }
          f32* __restrict W0 = &sw[number[s] * 81];
          f32* __restrict R0 = &sr[number[s] * 81];
          for (int a = 0; a < 9; a++) {
            const f32 ka = p.weight * kernel[0][a];
#pragma omp simd
            for (int b = 0; b < 9; b++) {
              const f32 k = ka * kernel[1][b];
              W0[a * 9 + b] += k;
              R0[a * 9 + b] += k * r;
            }
          }
        }
        for (int i = 0; i < sheet_count; i++)
          if (number[i] >= 0) {
            Grid g;
            memset(&g, 0, sizeof g);
            g.centre[0] = c.z + box_z;
            g.centre[1] = c.y + box_y;
            g.centre[2] = c.x + box_x;
            g.normal[0] = normal.z;
            g.normal[1] = normal.y;
            g.normal[2] = normal.x;
            g.uaxis[0] = uaxis.z;
            g.uaxis[1] = uaxis.y;
            g.uaxis[2] = uaxis.x;
            for (int a = 0; a < 9; a++)
              for (int b = 0; b < 9; b++) {
                const f32 w = sw[number[i] * 81 + a * 9 + b], r = sr[number[i] * 81 + a * 9 + b] / (w + 0.8f);
                const double u = 7 * a - 28, vv = 7 * b - 28;
                // solve  h = t (1 + s5 u + s6 v) + s0 u + ...  for t
                const double fan = 1 + shape[5] * u + shape[6] * vv,
                             t = (peaks[i] + r -
                                  (shape[0] * u + shape[1] * vv + .5 * shape[2] * u * u + shape[3] * u * vv +
                                   .5 * shape[4] * vv * vv)) /
                                 (std::fabs(fan) < 0.3 ? 0.3 : fan);
                g.height[a * 9 + b] = (int16_t)lround(std::max(-250., std::min(250., t)) * 128);
                g.support[a * 9 + b] = (uint8_t)std::min(255.f, w * 40);
              }
            grids[wi].push_back(g);
          }
      }
    }
  }
  report("windows");
  vector<int> first(window_count + 1, 0);  // number of the first sheetlet of every window
  for (i64 i = 0; i < window_count; i++) first[i + 1] = first[i] + sheetlets[i].size();
  const int sheetlet_count = first[window_count];

  // ==== 3. Relations. Two overlapping windows share surface points. Their sheetlets are matched one to one by the
  // number of shared points, and the match must keep the order of the sheets (dynamic programming as for two
  // sequences).
  struct Relation {
    int a, b, shared, rival;  // rival = points that a or b shares with its best other partner
  };
  vector<vector<Relation>> relations(omp_get_max_threads());
  vector<i64> dropped(omp_get_max_threads(), 0);
  vector<vector<std::pair<int, int>>>& by_point = members;
  for (auto& v : by_point) std::sort(v.begin(), v.end());
  const int RZ = (int)std::ceil(2 * RT / STEPZ), RXY = (int)std::ceil(2 * RT / STEP);
#pragma omp parallel for schedule(dynamic, 64)
  for (i64 wi = 0; wi < window_count; wi++) {
    const int na = sheetlets[wi].size();
    if (!na) continue;
    auto& out = relations[omp_get_thread_num()];
    const int z = wi / ((i64)wy * wx), y = (wi / wx) % wy, x = wi % wx;
    vector<f32> shared, best;
    vector<char> keep;
    for (int dz = 0; dz <= RZ; dz++)
      for (int dy = -RXY; dy <= RXY; dy++)
        for (int dx = -RXY; dx <= RXY; dx++) {
          if (dz == 0 && (dy < 0 || (dy == 0 && dx <= 0))) continue;  // every pair of windows once
          const int Z = z + dz, Y = y + dy, X = x + dx;
          if (Z >= wz || Y < 0 || Y >= wy || X < 0 || X >= wx) continue;
          const i64 wj = ((i64)Z * wy + Y) * wx + X;
          const int nb = sheetlets[wj].size();
          if (!nb) continue;
          shared.assign(na * nb, 0);
          const auto &A = by_point[wi], &B = by_point[wj];
          size_t i = 0, j = 0;
          bool any = false;
          while (i < A.size() && j < B.size()) {
            if (A[i].first < B[j].first)
              i++;
            else if (A[i].first > B[j].first)
              j++;
            else {
              shared[A[i].second * nb + B[j].second] += 1;
              any = true;
              i++;
              j++;
            }
          }
          if (!any) continue;
          double direction = 0;  // do the two window normals point the same way?
          for (int p = 0; p < na; p++)
            for (int r = 0; r < nb; r++)
              if (shared[p * nb + r] > 0)
                direction += dot(sheetlets[wi][p].normal, sheetlets[wj][r].normal) * shared[p * nb + r];
          const bool reversed = direction < 0;
          auto col = [&](int r) { return reversed ? nb - 1 - r : r; };
          best.assign((na + 1) * (nb + 1), 0);
          for (int p = 1; p <= na; p++)
            for (int r = 1; r <= nb; r++) {
              f32 v = std::max(best[(p - 1) * (nb + 1) + r], best[p * (nb + 1) + r - 1]);
              const f32 m = shared[(p - 1) * nb + col(r - 1)];
              if (m > 0) v = std::max(v, best[(p - 1) * (nb + 1) + r - 1] + m);
              best[p * (nb + 1) + r] = v;
            }
          keep.assign(na * nb, 0);
          for (int p = na, r = nb; p > 0 && r > 0;) {  // walk back
            const f32 v = best[p * (nb + 1) + r], m = shared[(p - 1) * nb + col(r - 1)];
            if (m > 0 && std::fabs(v - (best[(p - 1) * (nb + 1) + r - 1] + m)) < 1e-3) {
              keep[(p - 1) * nb + col(r - 1)] = 1;
              p--;
              r--;
            } else if (std::fabs(v - best[(p - 1) * (nb + 1) + r]) < 1e-3)
              p--;
            else
              r--;
          }
          for (int p = 0; p < na; p++)
            for (int r = 0; r < nb; r++) {
              const f32 n = shared[p * nb + r];
              if (n < 4) continue;
              if (!keep[p * nb + r]) {
                dropped[omp_get_thread_num()]++;
                continue;
              }
              f32 rival = 0;
              for (int g = 0; g < nb; g++)
                if (g != r) rival = std::max(rival, shared[p * nb + g]);
              for (int g = 0; g < na; g++)
                if (g != p) rival = std::max(rival, shared[g * nb + r]);
              out.push_back({first[wi] + p, first[wj] + r, (int)n, (int)rival});
            }
        }
  }

  // ==== 4. Output
  auto create = [&](const char* end) {
    FILE* f = fopen((prefix + end).c_str(), "wb");
    if (!f) {
      fprintf(stderr, "cannot write %s%s\n", prefix.c_str(), end);
      exit(1);
    }
    return f;
  };
  auto finish = [&](FILE* f, const char* end) {  // a full disk must not look like a finished chunk
    const bool bad = ferror(f);
    if (fclose(f) || bad) {
      fprintf(stderr, "cannot write %s%s: is the disk full?\n", prefix.c_str(), end);
      exit(1);
    }
  };
  i64 relation_count = 0, dropped_count = 0;
  for (auto& v : relations) relation_count += v.size();
  for (i64 d : dropped) dropped_count += d;
  {
    FILE* f = create(".rel");
    for (auto& v : relations) fwrite(v.data(), sizeof(Relation), v.size(), f);
    finish(f, ".rel");
  }
  {
    FILE* f = create(".sl");
    const int ROW = 4096;  // layer and y * ROW + x of the window are two exact whole numbers in float32
    for (i64 wi = 0; wi < window_count; wi++) {
      const int z = wi / ((i64)wy * wx), y = (wi / wx) % wy, x = wi % wx;
      int place = 0;
      for (auto& s : sheetlets[wi]) {
        const f32 r[14] = {(f32)(z + layer0),  (f32)((y + wy0) * ROW + (x + wx0)),
                           s.centre.z + box_z, s.centre.y + box_y,
                           s.centre.x + box_x, s.normal.z,
                           s.normal.y,         s.normal.x,
                           s.height,           s.support,
                           s.points,           residuals[wi],
                           (f32)place++,       0};
        fwrite(r, 4, 14, f);
      }
    }
    finish(f, ".sl");
  }
  if (HG) {
    FILE* f = create(".hg");
    for (auto& v : grids) fwrite(v.data(), sizeof(Grid), v.size(), f);
    finish(f, ".hg");
    vector<vector<Grid>>().swap(grids);
  }
  // surface points of the layers of this chunk, each with the sheetlet of the nearest window centre
  {
    vector<int> owner(point_count, -1);
    vector<f32> distance(point_count, 1e30f);
    for (i64 wi = 0; wi < window_count; wi++)
      for (auto& e : members[wi]) {
        const V3 d = points[e.first].at - centres[wi];
        const f32 r = dot(d, d);
        if (r < distance[e.first]) {
          distance[e.first] = r;
          owner[e.first] = first[wi] + e.second;
        }
      }
    const f32 from = layer0 * STEPZ - box_z, to = layer1 * STEPZ - box_z;
    FILE* f = create(".nd");
    i64 written = 0, seen = 0;
    const int THIN = std::max(1, (int)setting("THIN", 1));  // keeps every THIN-th point
    vector<f32> buffer;
    for (int i = 0; i < point_count; i++) {
      if (owner[i] < 0 || points[i].at.z < from || points[i].at.z >= to || seen++ % THIN) continue;
      const f32 r[8] = {points[i].at.z + box_z, points[i].at.y + box_y, points[i].at.x + box_x, points[i].normal.z,
                        points[i].normal.y,     points[i].normal.x,     (f32)owner[i],          points[i].coherence};
      buffer.insert(buffer.end(), r, r + 8);
      written++;
    }
    fwrite(buffer.data(), 4, buffer.size(), f);
    finish(f, ".nd");
    fprintf(
        stderr,
        "windows with sheets %lld, sheetlets %d, relations %lld (order matching removed %lld), points written %lld\n",
        (long long)std::count_if(sheetlets.begin(), sheetlets.end(),
                                 [](const vector<Sheetlet>& v) { return !v.empty(); }),
        sheetlet_count, (long long)relation_count, (long long)dropped_count, (long long)written);
  }
  report("done");
  return 0;
}
