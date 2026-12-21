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
"""
import re
import textwrap
import unicodedata

from oaknut.dfs import ACORN_DFS_80T_SINGLE_SIDED, DFS
from oaknut.dfs.exceptions import DFSError

NAME_LENGTH = 7                     # DFS names
DISC_TITLE_LENGTH = 12
SCREEN_LINES = 21                   # what copy readme-txt shows of MODE 3 with the prompt
LINE_WIDTH = 79                     # one fewer than the screen, which would wrap
WRAP_WIDTH = 72
RESERVED_NAMES = ("title",)         # d.title is the picture
DISC_SECTORS = 80 * 10 - 2          # less the catalogue

SAVE_NOTE = ("To save, type save and a name ending in -dat, such as game1-dat;\n"
             "restore asks for it again. Games are saved in the current directory.")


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


def readme(name, title, save_note, author=None, year=None, about=None):
    """readme-txt, as lines, which must fit one screen."""
    lines = [f"{title}. Play on a Z-machine interpreter, such as CAMBZ."]
    if byline(author, year):
        lines += textwrap.wrap(byline(author, year), WRAP_WIDTH)
    if about:
        lines += textwrap.wrap(about, WRAP_WIDTH)
    lines += [
        "",
        "To play with CAMBZ, with its disc in drive 0 and this disc in",
        "drive 1, type at the Panos prompt:",
        "   set dir dfs::1",
        f"   dfs::0.cambz {name}-dat",
        "Type commands at the > prompt and press RETURN. Type quit to leave.",
        "",
        "To install on a hard disc or a file server, beside CAMBZ, with this",
        "disc in drive 1:",
        "   set dir dfs::1",
        "   install                     to adfs::0.$.games, or",
        "   install -dir nfs::$.games   to another directory",
        "and play it there:",
        "   set dir adfs::0.$.games",
        f"   cambz {name}-dat",
        "",
    ]
    lines += save_note.splitlines()
    return [ascii_text(line) for line in lines]


def readme_problems(lines):
    problems = []
    if len(lines) > SCREEN_LINES:
        problems.append(f"the readme is {len(lines)} lines, and one screen shows {SCREEN_LINES}: "
                        f"shorten the description or the save note by {len(lines) - SCREEN_LINES}")
    for line in lines:
        if len(line) > LINE_WIDTH:
            problems.append(f"this line of the readme is over {LINE_WIDTH} characters: {line}")
    return problems


def installer(name, title, picture):
    """install-cmd, as lines."""
    lines = [
        "$ .key Dir[adfs::0.$.games]",
        f"$ . Install {title} from this disc, in the current directory, to a",
        "$ . hard disc or a file server, where CAMBZ is:",
        "$ .    install                         to adfs::0.$.games",
        "$ .    install -dir nfs::$.games      or to another directory",
        # Without -force: with it, create replaces a directory that is there
        # already, and refuses one with files in it ("Dir not empty").
        # Without it, a directory that is there gives "Already exists", and
        # the command file goes on.
        "$ create -dir <Dir>",
        f"$ copy {name}-dat -to <Dir> -force",
    ]
    if picture:
        lines.append(f"$ copy title-dat -to <Dir>.{name}-pic -force")
    lines += [
        f"$ copy readme-txt -to <Dir>.{name}-txt -force",
        f"$ .echo {title} is in <Dir>. To play it: set dir <Dir>, then: cambz {name}-dat",
    ]
    return [ascii_text(line) for line in lines]


def text_file(lines):
    return "".join(line + "\n" for line in lines).encode("ascii")


def make_disc(output_filepath, name, disc_title, code, picture, readme_lines, installer_lines):
    """Write the disc. Returns the sectors left free on it.

    It is written beside output_filepath and then renamed, so that a disc that
    cannot be made leaves nothing behind.
    """
    files = [(f"d.{name}", code), ("e.install", text_file(installer_lines)),
             ("t.readme", text_file(readme_lines))]
    if picture:
        files.append(("d.title", picture))
    for path, data in files:
        # oaknut catalogues an empty file in an order that leads Acorn DFS to
        # put the next file saved on top of others (PORTING.md)
        if not data:
            raise DiscError(f"{path} would be empty")
    needed = sum((len(data) + 255) // 256 for _, data in files)
    if needed > DISC_SECTORS:
        sizes = ", ".join(f"{path} {len(data):,}" for path, data in files)
        raise DiscError(f"the files need {needed} sectors of 256 bytes ({sizes}), "
                        f"and the disc holds {DISC_SECTORS}")
    partial_filepath = output_filepath.with_name(output_filepath.name + ".partial")
    try:
        with DFS.create_file(partial_filepath, ACORN_DFS_80T_SINGLE_SIDED, title=disc_title) as disc:
            for path, data in files:
                disc.path(path).write_bytes(data)
            free = disc.free_sectors
        partial_filepath.replace(output_filepath)
    except DFSError as error:
        raise DiscError(str(error)) from error
    finally:
        partial_filepath.unlink(missing_ok=True)
    return free
