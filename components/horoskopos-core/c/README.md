# heph: C reader for .heph files

A C11 library, `libheph`, that reads Horoskopos ephemeris files: any mix of lite, core and tile files for planets, asteroids and centaurs. Positions are geometric, in km, on ICRF axes. Times are TDB Julian dates. Results agree with the Python reader to about 3×10⁻¹⁵ relative in position and 10⁻⁸ in velocity.

```c
#include "heph.h"
heph_set *s;
char bad[512];
if (heph_open_dir("dist", &s, bad, sizeof bad) != HEPH_OK) { /* heph_strerror(), bad = failing file */ }
double p[3], v[3], au;
heph_position(s, "mars", 2451545.0, "earth", p);      /* km                     */
heph_state(s, "chiron", 2451545.0, "sun", p, v);      /* km, km/day             */
heph_constant(s, "AU", &au);
heph_close(s);
```

Build with `make`, which produces `libheph.a`, the `heph_query` CLI and `bench`. Link with `-llzma -lm -pthread`. Requirements: POSIX.1-2008 (`pread`, `uselocale`, `opendir`) and liblzma (public domain/0BSD); only liblzma's decoder is needed. The JSON header is tokenized with vendored [jsmn](https://github.com/zserge/jsmn) (MIT) after a strict validation pass.

Speed: 0.2–1.2 µs per geocentric position (Moon 0.2, Mercury 1.2). Opening reads only headers (about 1 ms for 80 files). Decoding happens lazily per body, or all at once with `heph_preload`.

## API notes

- `heph_state`: the velocity is the derivative of one smooth polynomial. Both difference points are evaluated with the slices covering the requested date, so there are no spikes at slice or tile boundaries and it works up to the very edge of coverage.
- `heph_coverage_intervals`: coverage as gap-aware intervals. `heph_coverage` gives first and last only. "earth" coverage is the overlap of the Earth–Moon barycentre's and the Moon's.
- `heph_constant`: values from the headers (EMRAT, AU, CLIGHT, GMS).
- `heph_reliable_span`: the predictability limits recorded for chaos-limited centaurs.
- Body names "earth" and "ssb" are reserved. Names use only `[A-Za-z0-9_.-]`, up to 31 characters.
- Each loaded file keeps one read-only descriptor open until `heph_close`, so replacing or deleting a file after opening cannot make the set read the wrong bytes.

## Memory and robustness

- **Sizes:**
  - Every count and size read from a file is range-checked, all size arithmetic is overflow-checked, and every byte range is checked against the file length.
  - No body may decode to more than 512 MiB, so a crafted header cannot trigger a decompression bomb or the OOM killer.
  - Headers are limited to 64 MiB, degree to 255, slice counts to 10⁹, and objects to 4,096 keys.
- **Header parsing:** headers must be strict JSON: full grammar, strict UTF-8, no control characters in strings, valid escapes, nesting ≤ 512, no duplicate keys. The Python reader enforces identical rules, and the fuzzer checks that both accept exactly the same files. Numbers must match the JSON grammar (no hex floats, inf or nan) and are converted in the C locale via per-thread `uselocale`, whatever locale the host program uses.
- **Body data:**
  - It is CRC-32 verified before decompression, and the decompressed length must match exactly.
  - The integer stream must be consumed exactly. Varints are limited to 64 bits, and delta sums are overflow-checked.
  - Every coefficient and result must be finite.
  - A body's declared coverage must lie inside its Chebyshev slices, so polynomials are never extrapolated.
- **Orbital elements:** require a > 0 and e < 1. The mean longitude is reduced modulo 2π, and Newton iteration stops on convergence.
- **Cleanup:** every function that acquires resources releases them on a single cleanup path. `heph_open*` leaves `*out == NULL` and leaks nothing on failure.
- **Recursion:** none on untrusted input. Frame resolution has a fixed depth limit.
- **Threads:**
  - Decoding is serialized per file.
  - Decoded arrays are published with release stores and read lock-free with acquire loads, and are never modified or freed before `heph_close`.
  - Corrupt bodies are flagged once ("sticky") and then report `HEPH_E_CORRUPT` consistently.
- **Folder loading:** `heph_open_dir` loads only regular files, skipping subdirectories and broken links, and reports which file failed.

## Verification (`tests/`)

| Check | Result |
|---|---|
| `crosscheck.py`: C vs Python positions and velocities, 30 bodies, ~88,600 states sampled inside each coverage interval, plus interval edges, using the ASan+UBSan build | position ≤ 5 mm (3×10⁻¹⁵ relative), velocity ≤ 9×10⁻⁹ relative |
| `test_threads.c`: 16 threads released by a barrier onto fresh sets, mixing position, state and preload, 5 rounds; then 3 rounds that include a file with a corrupt body; under ASan and under ThreadSanitizer | identical results; consistent `HEPH_E_CORRUPT`; no races |
| Valgrind `--leak-check=full --show-leak-kinds=all` on all 80 files, a corrupt body, bad input, and a folder with a subdirectory and a broken link | 0 errors, 0 leaks |
| `fuzz.py`: 2,750 mutants under ASan+UBSan (three seed sets, including the planets file), also run through the Python reader | 0 crashes or hangs, 0 unexpected Python exceptions, 0 C/Python accept/reject mismatches |
| gcc and clang with `-Wall -Wextra -Wpedantic -Wconversion -Wshadow -Wcast-qual -Wvla -Wnull-dereference -Werror` | clean |

The fuzzer's mutations:
- **Header:** byte flips, absurd field values, size fields that look legal but would decode to gigabytes, broken header lengths, malformed or huge JSON, duplicate bodies.
- **File:** truncation, trailing junk.
- **Deep:** corrupted varints (overlong, truncated, extra bytes) and absurd decoded values, re-signed with valid LZMA2, CRC and length so they reach the decoders and maths rather than stopping at the checksum.
