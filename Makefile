# make          builds the C++ programs and three libraries into src/ (needs g++ or clang++ with OpenMP, about 1 min;
#               on a Mac Apple's compiler and "brew install libomp")
# make check    quick self tests: the solver against exhaustive search, counting by mass, constraints, surfaces (no download)
# make test     all self tests, also of the pages and of the evaluation, on artificial scrolls (no download)
# make clean    removes what make has built
#
# -march=native is quick, but the programs then run only on this kind of processor, and the last digits of some
# intermediate files depend on it. Without it:
#   make clean && make CXXFLAGS="-O3 -std=gnu++17"
ifeq ($(shell uname -s),Darwin)
LIBOMP ?= $(shell brew --prefix libomp)
OPENMP ?= -Xpreprocessor -fopenmp -I$(LIBOMP)/include -L$(LIBOMP)/lib -lomp
CXXFLAGS ?= -O3 -ffast-math -std=gnu++17
endif
OPENMP ?= -fopenmp
CXXFLAGS ?= -O3 -march=native -ffast-math -std=gnu++17
PYTHON ?= python3
PROGRAMS = src/tl_sheetlets src/tl_texture src/tl_density src/tl_mass src/tl_label src/tl_join
VOLCOMP = src/third_party/volcomp

all: $(PROGRAMS) src/libvolcomp.so src/libsurfaces.so src/libsolver.so

src/tl_%: src/tl_%.cpp src/tl_common.h src/tl_cost.h src/tl_tension.h
	$(CXX) $(CXXFLAGS) $(OPENMP) -o $@ $<

src/libvolcomp.so: $(VOLCOMP)/volcomp_lib.c $(VOLCOMP)/volcomp_lib.h $(VOLCOMP)/volcomp.h
	$(CC) -O3 -fPIC -shared -o $@ $< -lm

src/libsurfaces.so: src/tl_surfaces.cpp
	$(CXX) $(CXXFLAGS) $(OPENMP) -shared -fPIC -o $@ $<

src/libsolver.so: src/tl_solver.cpp src/tl_tension.h
	$(CXX) $(CXXFLAGS) $(OPENMP) -shared -fPIC -o $@ $<

src/eval/libfr20.so: src/eval/fr20.cpp
	$(CXX) $(CXXFLAGS) $(OPENMP) -shared -fPIC -o $@ $<

tests/test_tension: tests/test_tension.cpp src/tl_tension.h
	$(CXX) -O2 -std=gnu++17 $(OPENMP) -o $@ $<

check: all tests/test_tension src/eval/libfr20.so
	tests/test_tension
	$(PYTHON) tests/test_solver.py
	$(PYTHON) tests/test_circulation.py
	$(PYTHON) tests/test_mass.py
	$(PYTHON) tests/test_place.py
	$(PYTHON) tests/test_marks.py
	$(PYTHON) tests/test_collect.py
	$(PYTHON) tests/test_live.py
	$(PYTHON) tests/test_store.py
	$(PYTHON) tests/test_same_scan.py
	$(PYTHON) tests/test_fetch.py
	$(PYTHON) tests/test_witness.py
	$(PYTHON) tests/test_join.py
	$(PYTHON) tests/test_rays.py
	$(PYTHON) tests/test_handmade.py
	$(PYTHON) tests/test_next_to.py
	$(PYTHON) tests/test_fibres.py
	$(PYTHON) tests/test_rhythm.py
	$(PYTHON) tests/test_left_out.py
	$(PYTHON) tests/test_who_is_right.py
	$(PYTHON) tests/test_surfaces.py
	$(PYTHON) tests/test_trust.py
	$(PYTHON) tests/test_strip.py
	$(PYTHON) tests/test_links.py
	$(PYTHON) tests/test_serve_marks.py
	$(PYTHON) tests/test_onto.py
	$(PYTHON) tests/test_few.py
	$(PYTHON) tests/test_windings.py
	$(PYTHON) tests/test_no_solver.py
	$(PYTHON) src/eval/fr20.py --try
	$(PYTHON) tests/test_by_patches.py
	$(PYTHON) tests/test_at.py
	$(PYTHON) tests/test_torn_patches.py
	$(PYTHON) tests/test_max_unroll.py
	$(PYTHON) tests/test_find_matrix.py
	$(PYTHON) tests/test_find_switches.py
	$(PYTHON) tests/test_look.py
	$(PYTHON) tests/test_touching.py
	$(PYTHON) tests/test_how_far.py
	$(PYTHON) tests/test_run.py
	$(PYTHON) tests/test_share.py
	$(PYTHON) tests/test_button.py

test: check
	$(PYTHON) tests/test_sense.py
	$(PYTHON) tests/test_flatten.py
	$(PYTHON) tests/test_two_layouts.py
	$(PYTHON) tests/test_layers.py
	$(PYTHON) tests/test_page.py
	$(PYTHON) tests/test_page_depth.py
	$(PYTHON) tests/test_paris4.py
	$(PYTHON) src/eval/selftest.py

clean:
	rm -f $(PROGRAMS) src/libvolcomp.so src/libsurfaces.so src/libsolver.so src/eval/libfr20.so tests/test_tension

.PHONY: all check test clean
