"""Make CambZ's title screen: a compressed stream of VDU codes that draws it.

    uv run python -I tools/make-title.py [PICTURE] [--out FILE] [--preview FILE.png]

The picture (default docs/images/CambZ Punting Beneath King's College.png)
should be about 1.25 times as wide as it is high: MODE 0 is 640 by 256 pixels,
each twice as tall as it is wide, so the screen is 640 by 512 in square units.
It is reduced to 640 by 256 in grey with a box filter, which averages its
stippled shading, and thresholded at half way. Reducing the stipple directly
makes moire; dithering the grey again (Floyd-Steinberg or ordered) blurs the
lettering, and Floyd-Steinberg packs 16% worse. Both were tried.

The picture is then turned into the bytes a program sends to the VDU drivers
to draw it, as Panos lets a program draw: MODE 0, the cursor off, logical
colour 1 black (VDU 19) so that the picture appears whole, then each 8 by 8
cell that is not all black as character 128, defined (VDU 23) and printed.
A character printed keeps its pixels when it is defined again, so one will do;
for an earlier picture a cache of all 128 saved only 92 of 2120 definitions,
and compressed worse. A gap of one or two black
cells is spaces, a longer one a move of the cursor (VDU 31). The last cell of
the last row is printed at the graphics cursor (VDU 5), as printing there with
the text cursor would scroll the screen. Last, colour 1 is white again.

The file begins with two lengths, two bytes each, lowest first: the codes
compressed, which follow, and the codes. The program reads the file in one go
and expands it in one go, and sends the codes on in one write, so that the
host never waits for the 32016 between bytes.

The stream is compressed with LZSS: a flag byte for each eight items, its bits
from the lowest saying whether each is a byte as it is (0) or a copy (1) of
two bytes, 12 bits of distance back less 1 and 4 of length less 3, from a
window of 4096 bytes. The program on Panos ("panos_title" in src/czio.c)
expands it and sends it to rawvdu:. It is written to build/title/title-dat,
or with --out to another file, such as a story's own picture; with --preview the picture is also written as the screen shows it, each row
doubled, to look at.
"""
import collections, pathlib, sys
from PIL import Image

root_dirpath = pathlib.Path(__file__).resolve().parent.parent
WIDTH, HEIGHT = 640, 256
ROWS, COLUMNS = HEIGHT // 8, WIDTH // 8
CHARACTER = 128
WINDOW, MIN_LENGTH, MAX_LENGTH = 4096, 3, 18


def mode0(picture_filepath):
    grey = Image.open(picture_filepath).convert("L").resize((WIDTH, HEIGHT), Image.BOX)
    return grey.point(lambda v: 255 if v >= 128 else 0).convert("1", dither=Image.Dither.NONE)


def cells(image):
    """Each cell's 8 bytes, a row of 8 pixels to a byte, leftmost in the top bit."""
    pixels = image.load()
    def cell(row, column):
        return bytes(sum(0x80 >> bit for bit in range(8) if pixels[column * 8 + bit, row * 8 + line])
                     for line in range(8))
    return [[cell(row, column) for column in range(COLUMNS)] for row in range(ROWS)]


def vdu_stream(image):
    out = bytearray([22, 0,                         # MODE 0
                     23, 1, 0, 0, 0, 0, 0, 0, 0, 0,  # cursor off
                     19, 1, 0, 0, 0, 0])             # colour 1 black
    at = 0                                           # the text cursor, as row * COLUMNS + column
    for row, row_cells in enumerate(cells(image)):
        for column, pattern in enumerate(row_cells):
            if pattern == bytes(8):
                continue
            out += bytes([23, CHARACTER]) + pattern
            if (row, column) == (ROWS - 1, COLUMNS - 1):
                x, y = 16 * column, 1023 - 32 * row  # the cell's top left-hand corner
                out += bytes([5, 25, 4, x & 255, x >> 8, y & 255, y >> 8, CHARACTER, 4])
                continue
            here = row * COLUMNS + column
            if 0 < here - at <= 2:
                out += b" " * (here - at)
            elif here != at:
                out += bytes([31, column, row])
            out.append(CHARACTER)
            at = here + 1
    out += bytes([19, 1, 7, 0, 0, 0])                # colour 1 white
    return bytes(out)


def lzss(data):
    heads = collections.defaultdict(list)            # 3 bytes: where they were seen
    out = bytearray()
    i = 0
    while i < len(data):
        flags, items = 0, bytearray()
        for bit in range(8):
            if i >= len(data):
                break
            best_length, best_distance = 0, 0
            for j in reversed(heads[data[i:i + MIN_LENGTH]]):
                if i - j > WINDOW:
                    break
                length = 0
                while length < MAX_LENGTH and i + length < len(data) and data[j + length] == data[i + length]:
                    length += 1
                if length > best_length:
                    best_length, best_distance = length, i - j
                    if length == MAX_LENGTH:
                        break
            if best_length >= MIN_LENGTH:
                flags |= 1 << bit
                value = ((best_distance - 1) << 4) | (best_length - MIN_LENGTH)
                items += bytes([value >> 8, value & 255])
                step = best_length
            else:
                items.append(data[i])
                step = 1
            for k in range(i, i + step):
                heads[data[k:k + MIN_LENGTH]].append(k)
            i += step
        out.append(flags)
        out += items
    return bytes(out)


def unlzss(data):
    """What the program on Panos does, to check the compression."""
    out = bytearray()
    i = 0
    while i < len(data):
        flags = data[i]
        i += 1
        for bit in range(8):
            if i >= len(data):
                break
            if flags & (1 << bit):
                value = (data[i] << 8) | data[i + 1]
                i += 2
                for _ in range((value & 15) + MIN_LENGTH):
                    out.append(out[-((value >> 4) + 1)])
            else:
                out.append(data[i])
                i += 1
    return bytes(out)


def main(argv):
    preview_filepath = None
    out_filepath = root_dirpath / "build/title/title-dat"
    if "--out" in argv:
        i = argv.index("--out")
        out_filepath = pathlib.Path(argv[i + 1]).resolve()
        del argv[i:i + 2]
    if "--preview" in argv:
        i = argv.index("--preview")
        preview_filepath = argv[i + 1]
        del argv[i:i + 2]
    picture_filepath = argv[0] if argv else root_dirpath / "docs/images/CambZ Punting Beneath King's College.png"
    image = mode0(picture_filepath)
    stream = vdu_stream(image)
    packed = lzss(stream)
    assert unlzss(packed) == stream
    out_filepath.parent.mkdir(parents=True, exist_ok=True)
    assert len(packed) < 65536 and len(stream) < 65536
    header = len(packed).to_bytes(2, "little") + len(stream).to_bytes(2, "little")
    out_filepath.write_bytes(header + packed)
    if preview_filepath:
        image.resize((WIDTH, HEIGHT * 2), Image.NEAREST).save(preview_filepath)
    print(f"made {out_filepath}: {len(stream)} bytes of VDU codes in {len(packed)}")


if __name__ == "__main__":
    main(sys.argv[1:])
