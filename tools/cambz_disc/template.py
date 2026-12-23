"""cambz-disc template: a game.toml to start from, for cambz-disc --options and
CambZ's build, with what the story gives filled in and the other options
commented out."""
import json
import os
import pathlib
import textwrap

from cambz_disc import disc

# Pictures cambz-disc can read, for a picture beside the story
PICTURE_SUFFIXES = {".png", ".jpg", ".jpeg", ".gif", ".bmp", ".webp", ".tif", ".tiff"}

STORY_HELP = "The story file: Z-code, versions 1 to 5 (.z3, .z5, .dat), or a Blorb (.zblorb)."

HEADER = """\
# The game's disc, for CambZ on Panos: cambz-disc --options {filename} makes it.
# Each key is one of cambz-disc's long options without its --; cambz-disc make
# --help lists them. Files are named from this file's folder. A key commented
# out (#) is left to cambz-disc, which asks for it, or takes its default with
# --no-input."""

CATALOGUE = """\
# For CambZ's build, when this file is games/GAME/game.toml (GAME being the
# disc's name): cambz-disc ignores it. games/README.md says more."""


def quote(value):
    """A TOML value."""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int):
        return str(value)
    return json.dumps(value, ensure_ascii=False)


def comment(text):
    return textwrap.fill(text, 78, initial_indent="# ", subsequent_indent="# ")


def find_pictures(story_filepath):
    """The pictures in the story's folder, but not cambz-disc's previews."""
    return sorted(path for path in story_filepath.parent.iterdir()
                  if path.suffix.lower() in PICTURE_SUFFIXES and path.is_file()
                  and not path.stem.endswith("-preview"))


def template(story_filepath, story, output_filepath, parameters, art_filepath=None,
             story_url=None, art_url=None, pictures_beside=True):
    """game.toml's text. parameters are cambz-disc make's, for their help and defaults.

    art_filepath is the picture, if one was given; otherwise, with
    pictures_beside, the one picture beside the story is. story_url and
    art_url are where they were fetched from.
    """
    base_dirpath = (output_filepath.parent if output_filepath else pathlib.Path.cwd()).resolve()

    def relative(path):
        return pathlib.Path(os.path.relpath(path.resolve(), base_dirpath)).as_posix()

    stem = story_filepath.stem
    title = story.title or disc.default_title(stem)
    year = int(story.year) if story.year and story.year.isdigit() else story.year
    pictures = [art_filepath] if art_filepath else (
        find_pictures(story_filepath) if pictures_beside else [])
    art = relative(pictures[0]) if len(pictures) == 1 else None
    art_note = None
    if len(pictures) > 1:
        art_note = "Pictures beside the story: " + ", ".join(path.name for path in pictures) + "."
    elif not pictures and story.cover:
        art_note = "Without art, the Blorb's cover is used."

    help_texts = {}
    for parameter in parameters:
        text = parameter.help or ""
        if choices := getattr(parameter.type, "choices", None):
            text += f" One of {', '.join(choices)}."
        help_texts[parameter.name] = text
    defaults = {parameter.name: parameter.default for parameter in parameters}

    # (key, value, whether it is given, a note before it)
    entries = [
        ("story", relative(story_filepath), True, STORY_HELP),
        ("name", disc.default_name(stem), True, help_texts["name"]),
        ("title", title, True, help_texts["title"]),
        ("disc-title", disc.default_disc_title(title), False, help_texts["disc_title"]),
        ("author", story.author or "", bool(story.author), help_texts["author"]),
        ("year", year or "", bool(year), help_texts["year"]),
        ("about", story.headline or "", bool(story.headline), help_texts["about"]),
        ("saves", True, True, help_texts["saves"]),
        ("save-note", "", False, help_texts["save_note"]),
        ("art", art or "picture.png", bool(art), " ".join(filter(None, [help_texts["art_filepath"], art_note]))),
        ("dither", defaults["dither"], False, help_texts["dither"]),
        ("fit", defaults["fit"], False, help_texts["fit"]),
        ("align", defaults["align"], False, help_texts["align"]),
        ("crop", "0,0,100%,100%", False, help_texts["crop"]),
        ("invert", False, False, help_texts["invert"]),
    ]
    filename = output_filepath.name if output_filepath else "game.toml"
    lines = [HEADER.format(filename=filename)]
    for key, value, given, note in entries:
        lines += ["", comment(note), f"{'' if given else '# '}{key} = {quote(value)}"]

    split = disc.needs_split(story.code, None, disc.readme("story", title, disc.SAVE_NOTE),
                             disc.installer("story", title, False))
    lines += ["", "[catalogue]", CATALOGUE, "",
              "# The game's name in CambZ's README.",
              f"name = {quote(title)}", "",
              comment("Whether the story is too big for one side of a floppy, so that its disc is a "
                      ".dsd. cambz-disc says if it is."),
              f"{'' if split else '# '}double-sided = true", "",
              comment("Where the story and the picture came from: tools/fetch-stories.sh fetches "
                      "either from there if it is missing. To be fetched rather than kept, a file "
                      "goes in downloads/, which git ignores."),
              f"{'' if story_url else '# '}story-url = {quote(story_url or 'https://')}",
              f"{'' if art_url else '# '}art-url = {quote(art_url or 'https://')}"]
    return "\n".join(lines) + "\n"
