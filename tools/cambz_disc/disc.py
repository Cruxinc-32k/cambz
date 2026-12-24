"""A game's disc: an Acorn DFS disc, 80 tracks, single-sided, for CambZ on Panos.

It holds, as Panos names them on DFS, where a file's type is its directory:

  d.NAME      the story, NAME-dat
  d.title     its picture, title-dat, which CambZ looks for beside the story;
              without one CambZ shows its own
  e.install   a command file, install-cmd, which copies the game from the
              current directory to a hard disc or a file server, beside CAMBZ.
              There the picture goes beside the story as NAME-pic, so that
              games can share a directory; ADFS and NFS need no mapping for
              the type -pic, which DFS has no letter for.
  t.readme    readme-txt, which says how to play, install and save, short
              enough to read on one screen with: copy readme-txt

There is no command file of the game's name to play it: after a game run from
a command file with the story's name (e.advent and d.advent), Panos fails each
command file with "Channel" (PORTING.md).

A story too big for one side, with the rest, is split in two on a double-sided
disc (.dsd), where Panos sees the sides of drive 1 as dfs::1 and dfs::3:

  side 0      d.part1, the first part, and the picture, install and readme
  side 2      d.part2, the rest

Such a game is played only once installed: "install" joins the parts, as
copy does, which appends each file after the first to the one it makes:
copy part1-dat,dfs::3.part2-dat -to DIR.NAME-dat. A version 5 story is at
most 256 KB, so the two sides, 400 KB, are always enough.

Beside the disc go a zip and an ADFS L floppy (.adl, 640 KB, which a BBC
Micro's ADFS and RISC OS both read), for a hard disc or a file server: each
holds the game as the installer leaves it there, the story whole, in a
directory CambZ to put where CAMBZ is (make_tree). Panos keeps name-type on
ADFS and a file server as the file name in the directory _type, so the tree
is laid out that way. They are made with oaknut's filesystems, as oaknut's
disc command makes CambZ's release zips.
"""
import datetime
import re
import textwrap
import unicodedata

from oaknut.dfs import ACORN_DFS_80T_DOUBLE_SIDED_INTERLEAVED, ACORN_DFS_80T_SINGLE_SIDED, DFS
from oaknut.dfs.exceptions import DFSError
from oaknut.disc.mount import resolve_mount
from oaknut.file import AcornMeta
from oaknut.filesystem import FilesystemError, create_filesystem, creating_filesystem
from oaknut.filesystem.host import import_host_file

NAME_LENGTH = 7                     # DFS names
DISC_TITLE_LENGTH = 12
SCREEN_LINES = 21                   # what copy readme-txt shows of MODE 3 with the prompt
LINE_WIDTH = 79                     # one fewer than the screen, which would wrap
WRAP_WIDTH = 72
PARTS = ("part1", "part2")          # a split story's parts
RESERVED_NAMES = ("title",) + PARTS # d.title is the picture
DISC_SECTORS = 80 * 10 - 2          # on a side, less the catalogue
SECTOR = 256
STACK_WORDS = 0x400                 # STACK_SIZE_N, in src/infocom.h

# The zip and the ADFS floppy, as CambZ's release zips (tools/make-discs.sh):
# each file of RISC OS type Text, which Panos gives every file, read and write
# for its owner and read for others, and dated in 1986, as Panos 1.40 shows no
# date in 2026
TREE_DIRNAME = "CambZ"
TREE_FILETYPE = 0xFFF
TREE_ACCESS = 0x13                  # WR/R
TREE_DATESTAMP = datetime.datetime(1986, 12, 20, 12, 0)
ZIP_SUFFIX = ".zip"
ADFS_SUFFIX = ".adl"                # ADFS L, oaknut's name for it

SAVE_NOTE = ("To save, type save and a name ending in -dat, such as game1-dat;\n"
             "restore asks for it again. Games are saved in the current directory.")

# On a file server, where a player may not write to the current directory
SERVER_SAVE_NOTE = ("To save, type save and a name ending in -dat, such as game1-dat;\n"
                 "restore asks for it again. Games are saved in the current directory;\n"
                 "if you may not write there, save to your own, such as nfs:&.game1-dat.")


def save_note_elsewhere(name, sectors):
    """The save note for a disc with too little room for a saved game."""
    return (f"A saved game takes {sectors} sectors, more than this disc has free: save "
            f"on another disc, such as dfs::0.{name}1-dat, or install the game.")


def save_sectors(code):
    """The sectors a saved game takes: as CambZ saves on Panos (src/czfile.c),
    the dynamic memory in whole 512-byte blocks, then the stack."""
    dynamic = int.from_bytes(code[14:16], "big")
    length = -(-dynamic // 512) * 512 + (STACK_WORDS + 4) * 2
    return -(-length // SECTOR)


class DiscError(Exception):
    pass


def ascii_text(text):
    """Text as Panos can show it: accents dropped, quotes made plain."""
    text = (text.replace("\u2018", "'").replace("\u2019", "'")
            .replace("\u201c", '"').replace("\u201d", '"')
            .replace("\u2013", "-").replace("\u2014", "--").replace("\u2026", "..."))
    return unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")


def name_problem(name):
    """Why a name will not do for the story on DFS and Panos, or None."""
    if not re.fullmatch(r"[a-z][a-z0-9]*", name):
        return "a name is a lower-case letter then letters and digits"
    if len(name) > NAME_LENGTH:
        return f"a name is at most {NAME_LENGTH} characters on DFS"
    if name in RESERVED_NAMES:
        return f"{name} is the picture's name"
    return None


def default_name(stem):
    """A name from a story's file name: advent.z3 is advent, Moonglow.z5 moonglo."""
    name = re.sub(r"[^a-z0-9]", "", ascii_text(stem).lower())
    name = name.lstrip("0123456789")[:NAME_LENGTH] or "story"
    return "story" if name in RESERVED_NAMES else name


def default_title(stem):
    """A title from a story's file name, if a Blorb gives none."""
    words = re.split(r"[\s_\-]+", stem)
    return " ".join(word[:1].upper() + word[1:] for word in words if word) or "Story"


def default_disc_title(title):
    """The disc's title: Cat's Eye is CATS EYE, at most 12 characters."""
    disc_title = re.sub(r"[^A-Z0-9 ]", "", ascii_text(title).upper())
    return " ".join(disc_title.split())[:DISC_TITLE_LENGTH].rstrip()


def disc_title_problem(disc_title):
    if len(disc_title) > DISC_TITLE_LENGTH:
        return f"a disc's title is at most {DISC_TITLE_LENGTH} characters"
    if not re.fullmatch(r"[\x20-\x7e]*", disc_title):
        return "a disc's title is in plain ASCII"
    return None


def byline(author, year):
    if author and year:
        return f"By {author}, {year}."
    if author:
        return f"By {author}."
    if year:
        return f"First published in {year}."
    return None


def readme(name, title, save_note, author=None, year=None, about=None, split=False):
    """readme-txt, as lines, which must fit one screen."""
    lines = textwrap.wrap(f"{title}. Play on a Z-machine interpreter, such as CAMBZ.", WRAP_WIDTH)
    if byline(author, year):
        lines += textwrap.wrap(byline(author, year), WRAP_WIDTH)
    if about:
        lines += textwrap.wrap(about, WRAP_WIDTH)
    if split:
        lines += [
            "",
            "The game is too big for one side of a disc: it is in two parts, on",
            "the two sides of this one, which install joins on a hard disc or a",
            "file server, beside CAMBZ. With this disc in drive 1:",
            "   set dir dfs::1",
            "   install                     to adfs::0.$.games, or",
            "   install -dir nfs:$.games    to another directory",
            "(with it in drive 0, set dir dfs::0 and add: -other dfs::2)",
            "Then play it there:",
            "   set dir adfs::0.$.games",
            f"   cambz {name}-dat",
            "Type commands at the > prompt and press RETURN. Type quit to leave.",
            "",
        ]
    else:
        lines += [
            "",
            "To play, with CAMBZ's disc in drive 0 and this in drive 1, type:",
            "   set dir dfs::1",
            f"   dfs::0.cambz {name}-dat",
            "Type commands at the > prompt and press RETURN. Type quit to leave.",
            "",
            "To install on a hard disc or a file server, beside CAMBZ, from drive 1:",
            "   set dir dfs::1",
            "   install                     to adfs::0.$.games, or",
            "   install -dir nfs:$.games    to another directory",
            "and play it there:",
            "   set dir adfs::0.$.games",
            f"   cambz {name}-dat",
            "",
        ]
    for line in save_note.splitlines():                # a blank line kept
        lines += textwrap.wrap(line, WRAP_WIDTH) or [""]
    return [ascii_text(line) for line in lines]


def readme_too_long(lines):
    """A warning if the readme is more than a screen, or None. Panos has no
    page mode: VDU 14 does not stop "copy readme-txt" at a full screen, as it
    stops "*TYPE", so the first lines scroll off the top."""
    if len(lines) <= SCREEN_LINES:
        return None
    return (f"the readme is {len(lines)} lines, and one screen shows {SCREEN_LINES}: its first "
            f"{len(lines) - SCREEN_LINES} will scroll off the top when it is shown")


def readme_problems(lines):
    """What stops the readme being made: a line too wide for the screen."""
    problems = []
    for line in lines:
        if len(line) > LINE_WIDTH:
            problems.append(f"this line of the readme is over {LINE_WIDTH} characters: {line}")
    return problems


def tree_readme(name, title, save_note, author=None, year=None, about=None, suffix=ZIP_SUFFIX):
    """NAME-txt in the zip, or on the ADFS floppy (suffix .adl), as lines,
    which must fit one screen, as the disc's readme."""
    lines = textwrap.wrap(f"{title}. Play on a Z-machine interpreter, such as CAMBZ.", WRAP_WIDTH)
    if byline(author, year):
        lines += textwrap.wrap(byline(author, year), WRAP_WIDTH)
    if about:
        lines += textwrap.wrap(about, WRAP_WIDTH)
    lines.append("")
    if suffix == ADFS_SUFFIX:
        lines += [
            f"Copy the directory {TREE_DIRNAME} from this disc to where CAMBZ is on a",
            "hard disc or a file server, so that its files join CAMBZ's. Then, in",
            f"Panos, if {TREE_DIRNAME} is at the root of the file server:",
        ]
    else:
        lines += [
            "Unpack the zip where CAMBZ is on the file server, with an archiver",
            "that keeps the files' types, such as SparkFS. Then, in Panos, if",
            f"{TREE_DIRNAME} is at the root of the server:",
        ]
    lines += [
        f"   set dir nfs:$.{TREE_DIRNAME}",
        f"   cambz {name}-dat",
        "Type commands at the > prompt and press RETURN. Type quit to leave.",
        "",
    ]
    if save_note == SAVE_NOTE:
        save_note = SERVER_SAVE_NOTE
    for line in save_note.splitlines():                # a blank line kept
        lines += textwrap.wrap(line, WRAP_WIDTH) or [""]
    return [ascii_text(line) for line in lines]


def make_tree(output_filepath, name, code, picture, readme_lines, disc_title=""):
    """Write a zip, or an ADFS L floppy, by output_filepath's suffix, for a
    hard disc or a file server: in CambZ, the story whole as NAME-dat, the
    picture, if there is one, as NAME-pic, and the readme as NAME-txt, each
    in the directory of its type, as Panos keeps them there. The floppy has
    the disc's title; a zip has none.

    It is made as oaknut's disc create makes an image of that suffix, and,
    like the disc, written beside output_filepath and then renamed.
    """
    files = [("dat", code), ("pic", picture), ("txt", text_file(readme_lines))]
    suffix = output_filepath.suffix.lower()
    partial_filepath = output_filepath.with_name(f"{output_filepath.stem}.partial{suffix}")
    try:
        filesystem = create_filesystem(creating_filesystem(suffix))
        filesystem.create(partial_filepath, filesystem.default_geometry(suffix),
                          title="" if suffix == ZIP_SUFFIX else disc_title)
        with resolve_mount(f"{partial_filepath}:", writable=True) as resolved:
            mount = resolved.mount
            directory = mount.join(mount.default_directory(), TREE_DIRNAME)
            mount.make_directory(directory, datestamp=TREE_DATESTAMP)
            for file_type, data in files:
                if data is None:
                    continue
                type_directory = mount.join(directory, f"_{file_type}")
                mount.make_directory(type_directory, datestamp=TREE_DATESTAMP)
                import_host_file(mount, mount.join(type_directory, name), data,
                                 AcornMeta(access=TREE_ACCESS), filetype=TREE_FILETYPE,
                                 datestamp=TREE_DATESTAMP)
        partial_filepath.replace(output_filepath)
    except (FilesystemError, OSError) as error:
        raise DiscError(f"cannot make {output_filepath}: {error}") from error
    finally:
        partial_filepath.unlink(missing_ok=True)


def installer(name, title, picture, split=False):
    """install-cmd, as lines."""
    if split:
        lines = [
            "$ .key Dir[adfs::0.$.games],Other[dfs::3]",
            f"$ . Install {title} from this disc, in the current directory, to a",
            "$ . hard disc or a file server, where CAMBZ is, joining its two parts,",
            "$ . part1-dat on this side and part2-dat on the other:",
            "$ .    install                         to adfs::0.$.games",
            "$ .    install -dir nfs:$.games       or to another directory",
            "$ .    install -other dfs::2          the other side in drive 0",
        ]
    else:
        lines = [
            "$ .key Dir[adfs::0.$.games]",
            f"$ . Install {title} from this disc, in the current directory, to a",
            "$ . hard disc or a file server, where CAMBZ is:",
            "$ .    install                         to adfs::0.$.games",
            "$ .    install -dir nfs:$.games       or to another directory",
        ]
    # Without -force: with it, create replaces a directory that is there
    # already, and refuses one with files in it ("Dir not empty").
    # Without it, a directory that is there gives "Already exists", and
    # the command file goes on.
    lines.append("$ create -dir <Dir>")
    if split:
        # copy appends each file after the first to the one it makes
        lines.append(f"$ copy {PARTS[0]}-dat,<Other>.{PARTS[1]}-dat -to <Dir>.{name}-dat -force")
    else:
        lines.append(f"$ copy {name}-dat -to <Dir> -force")
    if picture:
        lines.append(f"$ copy title-dat -to <Dir>.{name}-pic -force")
    lines += [
        f"$ copy readme-txt -to <Dir>.{name}-txt -force",
        f"$ .echo {title} is in <Dir>. To play it: set dir <Dir>, then: cambz {name}-dat",
    ]
    return [ascii_text(line) for line in lines]


def text_file(lines):
    return "".join(line + "\n" for line in lines).encode("ascii")


def sectors(data):
    return (len(data) + SECTOR - 1) // SECTOR


def needs_split(code, picture, readme_lines, installer_lines):
    """Whether the story and the rest are too big for one side."""
    rest = [text_file(readme_lines), text_file(installer_lines)] + ([picture] if picture else [])
    return sectors(code) + sum(sectors(data) for data in rest) > DISC_SECTORS


def sides(name, code, picture, readme_lines, installer_lines, split):
    """The files on each side, as (path, data): one side, or two for a split story."""
    rest = [("e.install", text_file(installer_lines)), ("t.readme", text_file(readme_lines))]
    if picture:
        rest.append(("d.title", picture))
    if not split:
        return [[(f"d.{name}", code)] + rest]
    room = (DISC_SECTORS - sum(sectors(data) for _, data in rest)) * SECTOR
    return [[(f"d.{PARTS[0]}", code[:room])] + rest, [(f"d.{PARTS[1]}", code[room:])]]


def make_disc(output_filepath, name, disc_title, code, picture, readme_lines, installer_lines,
              split=False):
    """Write the disc, .ssd, or .dsd for a split story. Returns the sectors left free.

    It is written beside output_filepath and then renamed, so that a disc that
    cannot be made leaves nothing behind.
    """
    disc_sides = sides(name, code, picture, readme_lines, installer_lines, split)
    for files in disc_sides:
        for path, data in files:
            # oaknut catalogues an empty file in an order that leads Acorn DFS to
            # put the next file saved on top of others (PORTING.md)
            if not data:
                raise DiscError(f"{path} would be empty")
        needed = sum(sectors(data) for _, data in files)
        if needed > DISC_SECTORS:
            sizes = ", ".join(f"{path} {len(data):,}" for path, data in files)
            where = "the two sides hold" if split else "a side holds"
            raise DiscError(f"the files need {needed} sectors of {SECTOR} bytes ({sizes}), "
                            f"and {where} {DISC_SECTORS}")
    disc_format = ACORN_DFS_80T_DOUBLE_SIDED_INTERLEAVED if split else ACORN_DFS_80T_SINGLE_SIDED
    partial_filepath = output_filepath.with_name(output_filepath.name + ".partial")
    free = 0
    try:
        with DFS.create_file(partial_filepath, disc_format, title=disc_title):
            pass
        for side, files in enumerate(disc_sides):
            with DFS.from_file(partial_filepath, disc_format, side=side) as disc:
                if side > 0:
                    disc.title = disc_title
                for path, data in files:
                    disc.path(path).write_bytes(data)
                free += disc.free_sectors
        partial_filepath.replace(output_filepath)
    except DFSError as error:
        raise DiscError(str(error)) from error
    finally:
        partial_filepath.unlink(missing_ok=True)
    return free


def read_disc(filepath, name):
    """A game's disc read back: (its story's Z-code, its picture or None).

    The disc is .ssd, or .dsd for a story in two parts, as make_disc writes
    them. The layout is given, not guessed: a single-sided 80-track image is
    the size of a double-sided 40-track one, and oaknut's disc command, which
    guesses, can read a nearly empty .ssd as the other (2026-12, oaknut-disc
    16.1.2).
    """
    split = filepath.suffix.lower() == ".dsd"
    disc_format = ACORN_DFS_80T_DOUBLE_SIDED_INTERLEAVED if split else ACORN_DFS_80T_SINGLE_SIDED
    try:
        with DFS.from_file(filepath, disc_format, side=0) as disc:
            code = disc.path(f"d.{PARTS[0] if split else name}").read_bytes()
            title_path = disc.path("d.title")
            picture = title_path.read_bytes() if title_path.exists() else None
        if split:
            with DFS.from_file(filepath, disc_format, side=1) as disc:
                code += disc.path(f"d.{PARTS[1]}").read_bytes()
    except (DFSError, OSError) as error:
        raise DiscError(f"cannot read {filepath}: {error}") from error
    return code, picture
