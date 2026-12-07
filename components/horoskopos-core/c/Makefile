CC      ?= cc
CFLAGS  ?= -O2
WARN     = -std=c11 -Wall -Wextra -Wpedantic -Wconversion -Wshadow -Wstrict-prototypes \
           -Wmissing-prototypes -Wcast-qual -Wvla -Wnull-dereference -Werror
LIBS     = -llzma -lm -pthread
SAN      = -O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer -fno-sanitize-recover=all

all: libheph.a heph_query

libheph.a: src/heph.c include/heph.h third_party/jsmn.h
	$(CC) $(CFLAGS) $(WARN) -Iinclude -c src/heph.c -o heph.o
	ar rcs $@ heph.o

heph_query: tools/heph_query.c libheph.a
	$(CC) $(CFLAGS) -std=c11 -Wall -Wextra -Werror -Iinclude $< libheph.a $(LIBS) -o $@

# sanitizer builds (library compiled in, not from the archive)
san/%: tools/%.c src/heph.c
	@mkdir -p san
	$(CC) $(SAN) $(WARN) -Iinclude $^ $(LIBS) -o $@
san/test_threads: tests/test_threads.c src/heph.c
	@mkdir -p san
	$(CC) $(SAN) -std=c11 -Wall -Wextra -Werror -Iinclude $^ $(LIBS) -o $@
tsan/test_threads: tests/test_threads.c src/heph.c
	@mkdir -p tsan
	$(CC) -O1 -g -fsanitize=thread -std=c11 -Wall -Wextra -Werror -Iinclude $^ $(LIBS) -o $@
san/fuzz_one: tests/fuzz_one.c src/heph.c
	@mkdir -p san
	$(CC) $(SAN) -std=c11 -Wall -Wextra -Werror -Iinclude $^ $(LIBS) -o $@
valgrind/%: tools/%.c src/heph.c
	@mkdir -p valgrind
	$(CC) -O0 -g -std=c11 -Iinclude $^ $(LIBS) -o $@

clean:
	rm -rf *.o *.a heph_query bench san tsan valgrind

.PHONY: all clean

bench: tests/bench.c libheph.a
	$(CC) -O2 -std=c11 -Wall -Wextra -Werror -Iinclude $< libheph.a $(LIBS) -o $@
