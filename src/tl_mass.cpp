// tl_mass: how many sheets lie between two surface pieces that follow each other in a window, by the papyrus between
// them?  Part of TurnLinks. MIT licence.
//
// The X-ray density along a line through the roll adds up, also where sheets are pressed together so tightly that nobody
// can tell them apart. One turn of the sheet adds the mass of one sheet. So the mass between two sheetlets, divided by
// the mass of a sheet, counts the sheets between them. Unlike tl_density it needs no other prediction.
//
// usage : tl_mass PREFIX ct.raw nz ny nx z0 y0 x0 AIR SHEET
//         ct.raw: uint8 box of nz x ny x nx voxels that starts at voxel z0 y0 x0 of the surface level; 0 = outside of
//         the scan. Needs PREFIX.sl.
//         AIR   = CT value of the gaps inside the roll
//         SHEET = mass of one sheet, CT value above air x voxels: a number, or z:mass,z:mass,... for a roll that is
//                 not the same at all heights (straight lines between the heights, constant outside)
// output: PREFIX.den, float32 per sheetlet: number of sheets up to the next sheetlet of its window (in order of
//         height), -1 = none or unknown
#include <fcntl.h>
#include <omp.h>
#include <sys/mman.h>

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <sstream>
#include <string>
#include <vector>

#include "tl_common.h"
using std::vector;

// The mass of a sheet at a height.
struct Sheet {
  vector<double> z, mass;
  bool read(const char* text) {
    std::istringstream all(text);
    for (std::string item; getline(all, item, ',');) {
      const size_t colon = item.find(':');
      z.push_back(colon == std::string::npos ? 0 : atof(item.c_str()));
      mass.push_back(atof(item.c_str() + (colon == std::string::npos ? 0 : colon + 1)));
      if (mass.back() <= 0 || (z.size() > 1 && z.back() <= z[z.size() - 2])) return false;
    }
    return !z.empty();
  }
  double at(double height) const {
    const size_t j = std::upper_bound(z.begin(), z.end(), height) - z.begin();
    if (j == 0) return mass[0];
    if (j == z.size()) return mass.back();
    return mass[j - 1] + (mass[j] - mass[j - 1]) * (height - z[j - 1]) / (z[j] - z[j - 1]);
  }
};

int main(int argc, char** argv) {
  if (argc != 11) {
    fprintf(stderr, "usage: tl_mass PREFIX ct.raw nz ny nx z0 y0 x0 AIR SHEET\n");
    return 1;
  }
  const std::string prefix = argv[1];
  const i64 nz = atoll(argv[3]), ny = atoll(argv[4]), nx = atoll(argv[5]);
  const double z0 = atof(argv[6]), y0 = atof(argv[7]), x0 = atof(argv[8]), air = atof(argv[9]);
  const double most = 170;  // CT value at which a voxel is cut off: grains of sand and metal weigh more than papyrus
  Sheet sheet;
  if (!sheet.read(argv[10])) {
    fprintf(stderr, "cannot read the mass of a sheet: %s\n", argv[10]);
    return 1;
  }
  FILE* f = fopen((prefix + ".sl").c_str(), "rb");
  if (!f) {
    fprintf(stderr, "cannot read %s.sl\n", prefix.c_str());
    return 1;
  }
  fseek(f, 0, SEEK_END);
  vector<f32> sheetlets(ftell(f) / sizeof(f32));
  rewind(f);
  if (fread(sheetlets.data(), sizeof(f32), sheetlets.size(), f) != sheetlets.size()) return 1;
  fclose(f);
  const i64 count = sheetlets.size() / SHEETLET_FLOATS;
  const int fd = open(argv[2], O_RDONLY);
  const uint8_t* ct = (const uint8_t*)mmap(nullptr, nz * ny * nx, PROT_READ, MAP_SHARED, fd, 0);
  if (fd < 0 || ct == MAP_FAILED) {
    fprintf(stderr, "cannot map the CT box\n");
    return 1;
  }
  // CT value above air, linear between the voxels, 0 outside of the box and of the scan
  auto papyrus = [&](double z, double y, double x) -> double {
    const i64 a = (i64)std::floor(z), b = (i64)std::floor(y), c = (i64)std::floor(x);
    if (a < 0 || b < 0 || c < 0 || a >= nz - 1 || b >= ny - 1 || c >= nx - 1) return 0;
    const double p = z - a, q = y - b, r = x - c;
    const uint8_t *v = ct + (a * ny + b) * nx + c, *w = v + ny * nx;
    const double value = (1 - p) * ((1 - q) * ((1 - r) * v[0] + r * v[1]) + q * ((1 - r) * v[nx] + r * v[nx + 1])) +
                         p * ((1 - q) * ((1 - r) * w[0] + r * w[1]) + q * ((1 - r) * w[nx] + r * w[nx + 1]));
    return value > 0 ? std::min(value, most) - air : 0;
  };

  vector<f32> sheets(count, -1.f);
  i64 known = 0;
  double sum = 0;
#pragma omp parallel for schedule(dynamic, 4096) reduction(+ : known, sum)
  for (i64 i = 0; i < count - 1; i++) {
    const f32 *a = &sheetlets[i * SHEETLET_FLOATS], *b = a + SHEETLET_FLOATS;
    if (a[LAYER] != b[LAYER] || a[WINDOW] != b[WINDOW]) continue;
    // mean normal of the two, and two directions across it
    double n[3], length = 0;
    for (int k = 0; k < 3; k++) n[k] = (double)a[NZ + k] + b[NZ + k], length += n[k] * n[k];
    length = std::sqrt(length);
    if (length < 1.2) continue;
    double on_a = 0, on_b = 0;
    for (int k = 0; k < 3; k++) n[k] /= length, on_a += n[k] * a[NZ + k], on_b += n[k] * b[NZ + k];
    const double side = std::hypot(n[1], n[2]);
    if (side < 0.2) continue;
    const double e[3] = {0, n[2] / side, -n[1] / side},
                 g[3] = {n[1] * e[2] - n[2] * e[1], -n[0] * e[2], n[0] * e[1]};
    // mean over 9 lines along the normal, from the plane of one sheetlet to the plane of the other
    double total = 0;
    for (int u = -5; u <= 5; u += 5)
      for (int v = -5; v <= 5; v += 5) {
        double p[3], from = 0, to = 0;
        for (int k = 0; k < 3; k++) {
          p[k] = ((double)a[CZ + k] + b[CZ + k]) / 2 + u * e[k] + v * g[k];
          from += (a[CZ + k] - p[k]) * a[NZ + k];
          to += (b[CZ + k] - p[k]) * b[NZ + k];
        }
        from /= on_a;
        to /= on_b;
        if (to <= from) continue;  // the two planes cross here: nothing between them
        const int steps = std::max(2, (int)std::ceil((to - from) / 0.5));
        const double step = (to - from) / steps;
        double line = 0;
        for (int k = 0; k < steps; k++) {
          const double t = from + (k + 0.5) * step;
          line += papyrus(p[0] + t * n[0] - z0, p[1] + t * n[1] - y0, p[2] + t * n[2] - x0);
        }
        total += line * step;
      }
    sheets[i] = std::max(0., total / 9 / sheet.at((a[CZ] + b[CZ]) / 2));
    known++;
    sum += sheets[i];
  }
  const std::string name = prefix + ".den", part = name + ".part";  // the name says that the file is complete
  f = fopen(part.c_str(), "wb");
  if (!f || fwrite(sheets.data(), sizeof(f32), count, f) != (size_t)count || fclose(f) || rename(part.c_str(), name.c_str())) {
    fprintf(stderr, "cannot write %s\n", part.c_str());
    return 1;
  }
  fprintf(stderr, "sheetlets %lld, with a count to the next one %.3f, mean %.3f\n", (long long)count,
          known / std::max<double>(1, count), sum / std::max<i64>(1, known));
  return 0;
}
