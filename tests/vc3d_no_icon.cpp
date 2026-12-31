// VC3D's package for the Mac of 29 December 2026 ends at its start where Qt 6.11.1 turns the icon of its window into a picture of the system
// (docs/VILLA.md). Loaded before it, this leaves out that one call, QGuiApplication::setWindowIcon; the icon in the Dock comes from the package.
// Part of TurnLinks, MIT licence.
//
//   clang++ -dynamiclib -undefined dynamic_lookup -o no_icon.dylib vc3d_no_icon.cpp
//   DYLD_INSERT_LIBRARIES=$PWD/no_icon.dylib /Applications/VC3D.app/Contents/MacOS/VC3D --agent-bridge
extern void icon(const void *) __asm("__ZN15QGuiApplication13setWindowIconERK5QIcon");
static void nothing(const void *) {}
__attribute__((used)) static struct {
  const void *instead, *of;
} swap __attribute__((section("__DATA,__interpose"))) = {(const void *)nothing, (const void *)icon};
