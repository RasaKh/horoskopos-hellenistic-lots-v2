#define _POSIX_C_SOURCE 200809L
#include "heph.h"
#include <stdio.h>
#include <time.h>
static double now(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return (double)t.tv_sec + 1e-9 * (double)t.tv_nsec; }
int main(int argc, char **argv) {
    heph_set *s = NULL;
    double p[3], acc = 0.0, t;
    char bad[512];
    if (argc < 2) return 2;
    t = now();
    heph_status st = heph_open_dir(argv[1], &s, bad, sizeof bad);
    if (st != HEPH_OK) { fprintf(stderr, "open: %s (%s)\n", heph_strerror(st), bad); return 2; }
    printf("open (headers only):     %.3f s\n", now() - t);
    t = now();
    if ((st = heph_preload(s)) != HEPH_OK) { fprintf(stderr, "preload: %s\n", heph_strerror(st)); return 2; }
    printf("preload (decode bodies): %.3f s\n", now() - t);
    const char *b[] = {"moon", "mars", "mercury", "jupiter", "ceres", "chiron"};
    for (int k = 0; k < 6; k++) {
        double lo, hi;
        if (heph_coverage(s, b[k], &lo, &hi) != HEPH_OK) { printf("%-8s not loaded, skipped\n", b[k]); continue; }
        if (lo < 2451545.0 - 36525.0) lo = 2451545.0 - 36525.0;
        int n = 1000000, errs = 0;
        t = now();
        for (int i = 0; i < n; i++) {
            double jd = lo + (double)(i % 100000) * 0.37;
            if (heph_position(s, b[k], jd, "earth", p) != HEPH_OK) { errs++; continue; }
            acc += p[0];
        }
        printf("%-8s geocentric: %.2f us/call%s\n", b[k], (now() - t) / n * 1e6, errs ? " (with errors!)" : "");
    }
    heph_close(s);
    return acc == 0.12345;   /* keep the loop from being optimized away */
}
