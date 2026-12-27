// The solver of TurnLinks in a program of your own: one header, no libraries but OpenMP.   MIT licence.
//   g++ -O3 -std=gnu++17 -fopenmp -o solver examples/solver.cpp && ./solver
#include <cstdio>

#include "../src/tl_tension.h"

int main() {
  // Two sheets of 1,000 pieces each: 0 to 999 and 1000 to 1999. Every piece is linked to the next one of its sheet. At
  // piece 500 the links are wrong and lead over to the other sheet, but they are weaker there.
  const int many = 1000;
  tl::Tension t(2 * many);  // all numbers begin at 0
  for (int i = 0; i + 1 < many; i++)
    for (int sheet = 0; sheet < 2; sheet++) {
      const bool wrong = i == 500;
      const int a = i + many * sheet, b = i + 1 + many * (wrong ? 1 - sheet : sheet), weight = wrong ? 500 : 800;
      t.add(a, b, 0, weight, weight);  // the same number; so much for every step less, so much for every step more
    }
  // Up to piece 400 one can see that the second sheet lies one winding further out
  for (int i = 0; i <= 400; i += 10) t.add(i, i + many, 1, 300, 60);  // less than one apart costs 300 a step, more only 60
  t.solve();
  auto say = [&](const char* when) {
    printf("%s: cost %.0f, proven minimum: %s. Pieces 400 and 900 of the first sheet: %d and %d, of the second: %d and %d\n", when, t.energy(),
           t.optimal() ? "yes" : "no", t.label[400], t.label[900], t.label[400 + many], t.label[900 + many]);
  };
  say("without marks");

  // Somebody follows both sheets across this place
  const int first = t.attach(400, 600, 0, 20000), second = t.attach(1400, 1600, 0, 20000);
  const auto s = t.settle();
  say("with two marks");
  printf("  %zu pieces have another number, %ld were looked at\n", s.changed.size(), (long)s.visited);

  t.detach(first);
  t.detach(second);
  t.settle();
  say("without them again");
}
