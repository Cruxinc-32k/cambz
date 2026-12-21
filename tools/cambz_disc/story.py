"""A Z-machine story, from its own file or from a Blorb, with its cover and details.

A Blorb (.zblorb, .blb) is an IFF file, FORM of type IFRS: a resource index
(RIdx) naming the story (usage Exec, chunk ZCOD) and pictures (usage Pict,
chunks PNG or JPEG), the frontispiece (Fspc), the number of the cover picture,
and the bibliographic details (IFmd), in iFiction XML.
"""
import dataclasses
import io
import re
import xml.etree.ElementTree as ElementTree

# The versions CambZ runs: ITF 4.02 has 1 to 5, not 6 (pictures), 7 or 8
VERSIONS = (1, 2, 3, 4, 5)
IFICTION = "{http://babel.ifarchive.org/protocol/iFiction/}"


class StoryError(Exception):
    pass


@dataclasses.dataclass
class Story:
    code: bytes                     # the Z-code, as CambZ loads it
    cover: bytes | None = None      # a PNG or JPEG, from a Blorb
    title: str | None = None
    author: str | None = None
    year: str | None = None
    headline: str | None = None
    description: str | None = None

    @property
    def version(self):
        return self.code[0]

    @property
    def release(self):
        return int.from_bytes(self.code[2:4], "big")

    @property
    def serial(self):
        return self.code[0x12:0x18].decode("ascii", "replace")

    @property
    def length(self):
        """The length of the story the header gives, without any padding."""
        scale = 2 if self.version <= 3 else 4
        return int.from_bytes(self.code[0x1A:0x1C], "big") * scale

    @property
    def checksum(self):
        return int.from_bytes(self.code[0x1C:0x1E], "big")

    def checksum_ok(self):
        """Whether the bytes after the header add up to the header's checksum.

        Very early stories, and some made by other compilers, give no length
        or no checksum (0).
        """
        if self.length == 0 or self.checksum == 0:
            return True
        return sum(self.code[0x40:self.length]) & 0xFFFF == self.checksum


def check_code(code, source):
    if len(code) < 64:
        raise StoryError(f"{source} is too short to be a Z-machine story")
    version = code[0]
    if version not in VERSIONS:
        if 6 <= version <= 8:
            raise StoryError(f"{source} is a version {version} story; CambZ plays versions 1 to 5")
        raise StoryError(f"{source} is not a Z-machine story (its first byte is {version})")


def chunks(data, start, end):
    """Each IFF chunk from start to end as (type, offset of its data, length)."""
    at = start
    while at + 8 <= end:
        kind = data[at:at + 4].decode("latin-1")
        length = int.from_bytes(data[at + 4:at + 8], "big")
        yield kind, at + 8, length
        at += 8 + length + (length & 1)


def text(element, name):
    found = element.find(f"{IFICTION}{name}") if element is not None else None
    if found is None or not (found.text or "").strip():
        return None
    return " ".join(found.text.split())


def ifiction(xml_bytes):
    """The title, author, year, headline and description from iFiction XML."""
    try:
        root = ElementTree.fromstring(xml_bytes)
    except ElementTree.ParseError:
        return {}
    bibliographic = root.find(f"{IFICTION}story/{IFICTION}bibliographic")
    if bibliographic is None:
        return {}
    description = None
    found = bibliographic.find(f"{IFICTION}description")
    if found is not None:
        # Its paragraphs are separated by <br/>: join the text around them
        description = " ".join(" ".join(found.itertext()).split()) or None
    year = text(bibliographic, "firstpublished")
    if year:
        match = re.match(r"\d{4}", year)
        year = match.group(0) if match else year
    return {"title": text(bibliographic, "title"), "author": text(bibliographic, "author"),
            "year": year, "headline": text(bibliographic, "headline"), "description": description}


def blorb(data, source):
    if data[8:12] != b"IFRS":
        raise StoryError(f"{source} is an IFF file but not a Blorb")
    end = min(len(data), 8 + int.from_bytes(data[4:8], "big"))
    index, frontispiece, metadata = {}, None, {}
    by_offset = {}
    for kind, offset, length in chunks(data, 12, end):
        by_offset[offset - 8] = (kind, offset, length)
        if kind == "RIdx":
            count = int.from_bytes(data[offset:offset + 4], "big")
            for n in range(count):
                entry = offset + 4 + 12 * n
                usage = data[entry:entry + 4].decode("latin-1")
                number = int.from_bytes(data[entry + 4:entry + 8], "big")
                start = int.from_bytes(data[entry + 8:entry + 12], "big")
                index[usage, number] = start
        elif kind == "Fspc":
            frontispiece = int.from_bytes(data[offset:offset + 4], "big")
        elif kind == "IFmd":
            metadata = ifiction(data[offset:offset + length])
    executables = [start for (usage, _), start in sorted(index.items()) if usage == "Exec"]
    if not executables or executables[0] not in by_offset:
        raise StoryError(f"{source} is a Blorb with no story in it")
    kind, offset, length = by_offset[executables[0]]
    if kind != "ZCOD":
        name = {"GLUL": "a Glulx"}.get(kind, f"a {kind.strip()}")
        raise StoryError(f"{source} holds {name} story; CambZ plays Z-machine stories")
    code = data[offset:offset + length]
    check_code(code, source)
    cover = None
    if frontispiece is not None and ("Pict", frontispiece) in index:
        kind, offset, length = by_offset.get(index["Pict", frontispiece], (None, 0, 0))
        if kind in ("PNG ", "JPEG"):
            cover = data[offset:offset + length]
    return Story(code=code, cover=cover, **metadata)


def read_story(filepath):
    """The story in a file: Z-code (.z1 to .z5, .dat) or a Blorb."""
    data = filepath.read_bytes()
    if data[:4] == b"FORM":
        return blorb(data, filepath.name)
    check_code(data, filepath.name)
    return Story(code=data)


def open_cover(cover):
    """A cover from a Blorb as a Pillow image."""
    from PIL import Image
    return Image.open(io.BytesIO(cover))
