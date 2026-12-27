// stands in for OpenMP where the solver runs in a browser, with one thread
#pragma once
inline double omp_get_wtime() { return 0; }
inline int omp_get_max_threads() { return 1; }
inline int omp_get_thread_num() { return 0; }
