"""A picture as CambZ shows it: a compressed stream of VDU codes that draws it.

MODE 0 is 640 by 256 pixels, each twice as tall as it is wide, so the screen
is 640 by 512 in square units, 1.25 times as wide as it is high. A part of the
picture can be chosen first ("crop"). A picture of another shape is padded
with black, cropped or stretched to fit ("fit"), keeping its centre or one
edge ("align").

It is then made 1-bit in one of three ways ("dither"):

  threshold  reduced in grey with a box filter, which averages a picture's own
             stippled shading, and cut at half way. This is for pictures drawn
             in black and white, as CambZ's own are. Reducing the stipple
             directly makes moire; dithering the grey again blurs the
             lettering, and Floyd-Steinberg packs 16% worse. Both were tried.
  floyd      the contrast stretched, then Floyd-Steinberg error diffusion: for
             photographs, paintings and anything shaded in grey or colour
  ordered    the contrast stretched, then an 8 by 8 Bayer matrix: shading as a
             regular pattern, which compresses better than Floyd-Steinberg
  auto       threshold for a picture that is already black and white with a
             fine texture, at least as wide as the screen, otherwise floyd

The picture is then turned into the bytes a program sends to the VDU drivers
to draw it, as Panos lets a program draw: MODE 0, the cursor off, logical
colour 1 black (VDU 19) so that the picture appears whole, then each 8 by 8
cell that is not all black as character 128, defined (VDU 23) and printed.
A character printed keeps its pixels when it is defined again, so one will do;
for an earlier picture a cache of all 128 saved only 92 of 2120 definitions,
and compressed worse. A gap of one or two black cells is spaces, a longer one
a move of the cursor (VDU 31). The last cell of the last row is printed at the
graphics cursor (VDU 5), as printing there with the text cursor would scroll
the screen. Last, colour 1 is white again.

The file begins with two lengths, two bytes each, lowest first: the codes
compressed, which follow, and the codes. The program reads the file in one go
and expands it in one go, and sends the codes on in one write, so that the
host never waits for the 32016 between bytes.

The stream is compressed with LZSS: a flag byte for each eight items, its bits
from the lowest saying whether each is a byte as it is (0) or a copy (1) of
two bytes, 12 bits of distance back less 1 and 4 of length less 3, from a
window of 4096 bytes. The program on Panos ("panos_title" in src/czio.c)
expands it and sends it to rawvdu:.
"""
import collections

from PIL import Image, ImageChops, ImageFilter, ImageOps, ImageStat

WIDTH, HEIGHT = 640, 256
ASPECT = 1.25                       # width over height, in square units
ROWS, COLUMNS = HEIGHT // 8, WIDTH // 8
CHARACTER = 128
WINDOW, MIN_LENGTH, MAX_LENGTH = 4096, 3, 18

DITHERS = ("auto", "threshold", "floyd", "ordered")
FITS = ("pad", "crop", "stretch")
ALIGNS = ("centre", "top", "bottom", "left", "right")

# A picture within this of the screen's shape is stretched, whatever the fit
CLOSE_ENOUGH = 0.02

BAYER = [[0, 32, 8, 40, 2, 34, 10, 42],
         [48, 16, 56, 24, 50, 18, 58, 26],
         [12, 44, 4, 36, 14, 46, 6, 38],
         [60, 28, 52, 20, 62, 30, 54, 22],
         [3, 35, 11, 43, 1, 33, 9, 41],
         [51, 19, 59, 27, 49, 17, 57, 25],
         [15, 47, 7, 39, 13, 45, 5, 37],
         [63, 31, 55, 23, 61, 29, 53, 21]]


def grey(image):
    """In grey, with any transparency over black, the screen's background."""
    if image.mode in ("RGBA", "LA", "PA") or (image.mode == "P" and "transparency" in image.info):
        rgba = image.convert("RGBA")
        black = Image.new("RGBA", rgba.size, (0, 0, 0, 255))
        return Image.alpha_composite(black, rgba).convert("L")
    return image.convert("L")


def choose_dither(image):
    """auto: threshold for black and white art with a fine texture, else floyd.

    Black and white art, once its contrast is stretched, has few pixels in the
    middle greys, from its edges only, and differs a lot from itself blurred
    by a pixel. A dark photograph also has few middle greys, but is smooth.
    """
    g = ImageOps.autocontrast(grey(image), cutoff=1)
    histogram = g.histogram()
    middle = sum(histogram[32:224]) / sum(histogram)
    texture = ImageStat.Stat(ImageChops.difference(g, g.filter(ImageFilter.BoxBlur(1)))).mean[0]
    if middle < 0.35 and texture >= 10 and image.width >= WIDTH:
        return "threshold"
    return "floyd"


def offset(spare, align, start, end):
    """Where, of spare pixels, the picture goes: at the start, the end or between."""
    if align == start:
        return 0
    if align == end:
        return spare
    return spare // 2


def fitted(g, fit, align="centre"):
    """The grey picture the shape of the screen, in square units.

    align says which part crop keeps, and where pad puts the picture: top and
    bottom matter to a picture too tall, left and right to one too wide.
    """
    aspect = g.width / g.height
    if abs(aspect / ASPECT - 1) <= CLOSE_ENOUGH or fit == "stretch":
        return g
    if fit == "crop":
        if aspect > ASPECT:
            width = round(g.height * ASPECT)
            left = offset(g.width - width, align, "left", "right")
            return g.crop((left, 0, left + width, g.height))
        height = round(g.width / ASPECT)
        top = offset(g.height - height, align, "top", "bottom")
        return g.crop((0, top, g.width, top + height))
    if aspect > ASPECT:
        size = (g.width, round(g.width / ASPECT))
        at = (0, offset(size[1] - g.height, align, "top", "bottom"))
    else:
        size = (round(g.height * ASPECT), g.height)
        at = (offset(size[0] - g.width, align, "left", "right"), 0)
    canvas = Image.new("L", size, 0)
    canvas.paste(g, at)
    return canvas


def crop_box(text, width, height):
    """LEFT,TOP,RIGHT,BOTTOM, each in pixels or a percentage, as a box in pixels."""
    parts = [part.strip() for part in text.split(",")]
    if len(parts) != 4:
        raise ValueError("a crop is LEFT,TOP,RIGHT,BOTTOM, such as 0,10%,100%,90%")
    box = []
    for part, whole in zip(parts, (width, height, width, height)):
        try:
            box.append(round(float(part[:-1]) * whole / 100) if part.endswith("%") else int(part))
        except ValueError:
            raise ValueError(f"{part} is neither pixels nor a percentage") from None
    left, top, right, bottom = box
    if not (0 <= left < right <= width and 0 <= top < bottom <= height):
        raise ValueError(f"the crop {left},{top},{right},{bottom} is not within the picture, "
                         f"{width} by {height}")
    return tuple(box)


def ordered(g):
    """1-bit by an 8 by 8 Bayer matrix."""
    pixels = g.load()
    out = Image.new("1", g.size, 0)
    dots = out.load()
    for y in range(g.height):
        row = BAYER[y % 8]
        for x in range(g.width):
            dots[x, y] = 255 if pixels[x, y] * 64 > (row[x % 8] + 0.5) * 255 else 0
    return out


def screen_image(image, dither="threshold", fit="pad", invert=False, crop=None, align="centre"):
    """The picture as MODE 0 shows it, 640 by 256 pixels of 1 bit.

    crop, a box in the picture's pixels, is the part of it to show, before it
    is fitted. Returns the image and the dither used, which auto chooses.
    """
    if crop:
        image = image.crop(crop)
    if dither == "auto":
        dither = choose_dither(image)
    g = grey(image)
    if invert:
        g = ImageOps.invert(g)
    g = fitted(g, fit, align)
    if dither == "threshold":
        g = g.resize((WIDTH, HEIGHT), Image.BOX)
        return g.point(lambda v: 255 if v >= 128 else 0).convert("1", dither=Image.Dither.NONE), dither
    g = ImageOps.autocontrast(g.resize((WIDTH, HEIGHT), Image.LANCZOS), cutoff=1)
    if dither == "floyd":
        return g.convert("1", dither=Image.Dither.FLOYDSTEINBERG), dither
    if dither == "ordered":
        return ordered(g), dither
    raise ValueError(f"no such dither: {dither}")


def preview(image):
    """The picture as the screen shows it, each row doubled, to look at."""
    return image.resize((WIDTH, HEIGHT * 2), Image.NEAREST)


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


def title_file(image):
    """The file CambZ loads, title-dat or STORY-pic, from a screen image.

    Returns the file and the lengths of the codes and of them compressed.
    """
    stream = vdu_stream(image)
    packed = lzss(stream)
    assert unlzss(packed) == stream
    assert len(packed) < 65536 and len(stream) < 65536
    header = len(packed).to_bytes(2, "little") + len(stream).to_bytes(2, "little")
    return header + packed, len(stream), len(packed)
