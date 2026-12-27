// tl_density: how many sheets lie between two surface pieces that follow each other in a window?
// Part of TurnLinks. MIT licence.
//
// Integrates a public field of the sheet spacing (sheets per voxel = 8 / value) from every sheetlet to the next one
// of its window, along the window normal.
//
// usage : tl_density PREFIX spacing.raw nz ny nx z0 y0 x0
//         spacing.raw: uint8 box of nz x ny x nx voxels that starts at voxel z0 y0 x0 of the surface level; 0 =
//         unknown. Needs PREFIX.sl and PREFIX.hg.
// output: PREFIX.den, float32 per sheetlet: number of sheet spacings up to the next sheetlet of its window (in order of
//         height), -1 = none or unknown
#include <fcntl.h>
#include <omp.h>
#include <sys/mman.h>

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <string>
#include <vector>

#include "tl_common.h"
using std::vector;

int main(int argc, char** argv) {
  if (argc < 9) {
    fprintf(stderr, "usage: tl_density PREFIX spacing.raw nz ny nx z0 y0 x0\n");
    return 1;
  }
  const std::string prefix = argv[1];
  const i64 nz = atoll(argv[3]), ny = atoll(argv[4]), nx = atoll(argv[5]);
  const f32 z0 = atof(argv[6]), y0 = atof(argv[7]), x0 = atof(argv[8]);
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
    if (fread(bytes.data(), 1, bytes.size(), f) != bytes.size() || bytes.size() % record) exit(1);
    fclose(f);
    return bytes;
  };
  auto sl_bytes = read_file(prefix + ".sl", 56), hg_bytes = read_file(prefix + ".hg", 280);
  const f32* sheetlets = (const f32*)sl_bytes.data();
  const Grid* grids = (const Grid*)hg_bytes.data();
  const int count = sl_bytes.size() / 56;
  if ((int)(hg_bytes.size() / 280) != count) return 1;
  const int fd = open(argv[2], O_RDONLY);
  const uint8_t* field = (const uint8_t*)mmap(nullptr, nz * ny * nx, PROT_READ, MAP_SHARED, fd, 0);
  if (fd < 0 || field == MAP_FAILED) {
    fprintf(stderr, "cannot map the field\n");
    return 1;
  }
  auto field_at = [&](f32 z, f32 y, f32 x) -> f32 {  // nearest voxel, 0 outside the box
    const i64 a = lround(z - z0), b = lround(y - y0), c = lround(x - x0);
    return a < 0 || b < 0 || c < 0 || a >= nz || b >= ny || c >= nx ? 0.f : field[(a * ny + b) * nx + c];
  };

  vector<f32> spacings(count, -1.f);
  i64 known = 0;
  double sum = 0;
#pragma omp parallel for schedule(dynamic, 4096) reduction(+ : known, sum)
  for (int i = 0; i < count - 1; i++) {
    const f32 *here = sheetlets + i * SHEETLET_FLOATS, *next = here + SHEETLET_FLOATS;
    if (here[LAYER] != next[LAYER] || here[WINDOW] != next[WINDOW]) continue;
    const Grid &A = grids[i], &B = grids[i + 1];
    // normal x uaxis, for vectors stored as z, y, x
    const f32 vaxis[3] = {A.normal[1] * A.uaxis[2] * -1 + A.normal[2] * A.uaxis[1] * 1,
                          A.normal[2] * A.uaxis[0] * -1 + A.normal[0] * A.uaxis[2] * 1,
                          A.normal[0] * A.uaxis[1] * -1 + A.normal[1] * A.uaxis[0] * 1};
    // Mean over 9 rays between the two height maps. First only rays with surface points on both ends; if there are
    // none, all rays. A ray on which the two sheetlets touch or cross counts as 0 spacings.
    double total = 0, rays = 0;
    for (int pass = 0; pass < 2 && rays == 0; pass++)
      for (int p = 2; p <= 6; p += 2)
        for (int q = 2; q <= 6; q += 2) {
          const int node = p * 9 + q;
          if (!pass && (A.support[node] < 30 || B.support[node] < 30)) continue;
          const f32 from = A.height[node] / 128.f, to = B.height[node] / 128.f;
          if (to <= from) {
            if (!pass) rays += 1;
            continue;
          }
          const f32 u = 7 * p - 28, v = 7 * q - 28;
          const int steps = std::max(2, (int)std::ceil((to - from) / 0.5f));
          double density = 0;
          int seen = 0;
          for (int k = 0; k < steps; k++) {
            const f32 h = from + (to - from) * (k + 0.5f) / steps,
                      value = field_at(A.centre[0] + u * A.uaxis[0] + v * vaxis[0] + h * A.normal[0],
                                       A.centre[1] + u * A.uaxis[1] + v * vaxis[1] + h * A.normal[1],
                                       A.centre[2] + u * A.uaxis[2] + v * vaxis[2] + h * A.normal[2]);
            if (value > 0) {
              density += 8 / std::max(value, 8.f);
              seen++;
            }
          }
          if (seen * 2 < steps) continue;
          total += density / seen * (to - from);
          rays += 1;
        }
    if (rays > 0) {
      spacings[i] = total / rays;
      known++;
      sum += spacings[i];
    }
  }
  const std::string name = prefix + ".den", part = name + ".part";  // the name says that the file is complete
  FILE* f = fopen(part.c_str(), "wb");
  if (!f || fwrite(spacings.data(), 4, count, f) != (size_t)count || fclose(f) || rename(part.c_str(), name.c_str())) {
    fprintf(stderr, "cannot write %s\n", part.c_str());
    return 1;
  }
  fprintf(stderr, "sheetlets %d, with a count to the next one %.3f, mean %.3f\n", count, known / (double)count,
          sum / std::max<i64>(1, known));
  return 0;
}
