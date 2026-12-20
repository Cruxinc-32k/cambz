# Provenance

Three releases of the InfoTaskForce (ITF) Infocom interpreter, written by a group
at the University of Sydney from 1987 to 1992. They are here as found, unedited
except that the files' permissions were made 644. CambZ is ported from
`itf-4.02beta/`; the other two are kept for reference.

All three come from the IF Archive, directory `if-archive/infocom/interpreters/old/itf/`
(<https://www.ifarchive.org/indexes/if-archive/infocom/interpreters/old/itf/>),
downloaded on 20 December 2026.

| Directory | Archive | SHA-256 of the archive | Z-machine versions |
|---|---|---|---|
| `itf-4.02beta/` | `itf402beta.tar.Z` | `42965a925a3f09f97feddcdcbf4fd8033fe38155470597157c83cb80fbd31f33` | 1 to 5 |
| `itf-4.01pl2/` | `itf-pl2-src.tar.Z` | `149d45a21fc8428fca2e775553c5392ea438b0891cf0d0148024541725a615af` | 1 to 5 |
| `itf-1.0/` | `itf100-unix.zip` | `0c6f14849ec3cbb3aa1c87c09915b553a33cee67c5e37a7257107047c373aae3` | 3 |

## itf-4.02beta

The archive's description: "C source code of version 4.02 Beta of the InfoTaskForce
interpreter. This version was not to be published before the end of beta testing,
but shortly after finishing this version the InfoTaskForce disappeared from sight,
so we think it is safe to make it available here." It was uploaded on 30 November
1993. All 23 files in the tar are dated 2 November 1992; `infocom.h` says "This
version: 26th September, 1992". It has no README or documentation; those of 4.01
apply.

## itf-4.01pl2

Version 4.01 with the InfoTaskForce's own patch levels 1 and 2 applied by Mike
Kienenberger, as his note at the top of `README` says. The archive is dated 22
December 1992. Its documentation (`README`, `compile.txt`, `datafile.txt`,
`zcode.txt`, `history.txt`) also describes 4.02.

## itf-1.0

The archive's description: "ITF (InfoTaskForce) Z-code interpreter, version 1.0,
dated 1987. This is the first known release of an open source Z-code interpreter."
In the zip the files are in a directory named `Infocom Adventure Executor Source
Files (1987)(InfoTaskForce)[C]`, dated 12 April 2001. `infocom.h` is dated 23 June
1987. Every file's length is a multiple of 128 bytes, padded with `^Z` (0x1A): they
passed through CP/M or MS-DOS. Strip the padding before compiling.

## Licence

None of the three has licence terms. Each file says only "(C)opyright
InfoTaskforce" (with 1987 or 1987-1992). The InfoTaskForce distributed the source
freely, by Usenet and anonymous FTP from `ftp.cse.unsw.edu.au`, and asked for
ports and bug reports (see `itf-4.01pl2/README`).
