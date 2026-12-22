# The host build, for testing: the same source on a modern machine, with the
# options that make it behave most like Acorn's compiler (K&R C, unsigned char).
# The system's clang, which has the sanitizers' libraries: on a Mac, another
# clang may come first in the PATH
CC = $(shell [ -x /usr/bin/clang ] && echo /usr/bin/clang || echo clang)
SDK_FLAGS = $(shell xcrun --sdk macosx --show-sdk-path >/dev/null 2>&1 && echo -isysroot $$(xcrun --sdk macosx --show-sdk-path))
CFLAGS = -std=gnu89 -funsigned-char -w -Wno-return-type -O1 -g -fsanitize=address,undefined -DHOST $(SDK_FLAGS)
SOURCES = $(wildcard src/*.c)
HEADERS = $(wildcard src/*.h)

build/cambz-host: $(SOURCES) $(HEADERS)
	mkdir -p build
	$(CC) $(CFLAGS) -o $@ $(SOURCES)

clean:
	rm -f build/cambz-host

.PHONY: clean
