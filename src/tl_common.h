// tl_common.h: what the TurnLinks programs share: short type names, settings, and the binary records of a run folder.
// Part of TurnLinks. MIT licence.
//
// A run folder holds one set of files per chunk of window layers, with the prefix cNNNNN (NNNNN = first layer):
//   .sl    SHEETLET_FLOATS x float32 per sheetlet, see SheetletField; the sheetlets of one window follow each other
//   .hg    one Grid per sheetlet: the sheetlet as a height map
//   .rel   4 x int32 per relation: sheetlet a, sheetlet b, shared surface points, points shared with the best rival
//   .nd    8 x float32 per surface point: z, y, x, nz, ny, nx, sheetlet, coherence
//   .ori   float32 per sheetlet: cosine between its normal and the outward direction (+1 = points outward), 0 = unknown
//   .wrel  int32, int32, float32 per relation: sheetlet a, sheetlet b, weight
//   .den   float32 per sheetlet: sheet spacings to the next sheetlet of its window, -1 = unknown
//   .lab   4 x int32 per sheetlet: turn number, orientation of its normal, confidence 0..1000, 0
// Positions are voxels of the surface level, always in the order z, y, x.
#pragma once
#include <cstdint>
#include <cstdlib>

typedef float f32;
typedef int64_t i64;

// Columns of a .sl record. WINDOW holds y * WINDOW_ROW + x of the window; HEIGHT is the place along the window normal.
enum SheetletField { LAYER, WINDOW, CZ, CY, CX, NZ, NY, NX, HEIGHT, SUPPORT, POINTS, RESIDUAL, ORDER, UNUSED };
constexpr int SHEETLET_FLOATS = 14;
constexpr int WINDOW_ROW = 4096;

// Height map of a sheetlet. A point of it is  centre + u * uaxis + v * vaxis + height * normal,  with vaxis = normal x
// uaxis (cross product in x, y, z). u and v run from -28 to 28 voxels in 9 steps of 7; the node of (u, v) has the index
// (u + 28) / 7 * 9 + (v + 28) / 7.
struct Grid {
  f32 centre[3], normal[3], uaxis[3];
  int16_t height[81];   // 1/128 voxel
  uint8_t support[82];  // 0 = no surface points near this node, 255 = many; the last byte only fills the record
};
static_assert(sizeof(Grid) == 280, "grid record");

// Numeric setting from an environment variable (docs/SETTINGS.md).
inline double setting(const char* name, double preset) {
  const char* s = getenv(name);
  return s ? atof(s) : preset;
}
