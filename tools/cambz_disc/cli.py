"""cambz-disc: make a game's disc for CambZ from a Z-machine story and a picture.

    cambz-disc STORY [--art PICTURE] [options]     (cambz-disc make)
    cambz-disc --options game.toml [options]
    cambz-disc template STORY|URL [--art PICTURE|URL]   write game.toml

Anything not given as an option is asked for, with a default from the story,
unless --no-input is given or the input is not a terminal: then the defaults
are taken. A Blorb gives the story, its cover and its details. --options
reads options from a file, as the build does for each game in games/, and
template writes one to start from.
"""
import pathlib
import sys
import tomllib

import click
from PIL import Image, UnidentifiedImageError

from cambz_disc import disc, fetch as fetching, picture, story as stories, template as templates


def terminal():
    """Whether there is someone at the keyboard to ask."""
    return sys.stdin.isatty()


def asker(interactive):
    def ask(value, text, default, check=None, optional=False):
        """The option's value if given, else the answer, else the default."""
        if value is not None:
            if check and check(value):
                raise click.BadParameter(check(value), param_hint=text.lower())
            return value
        if not interactive:
            return default
        def proc(answer):
            answer = answer.strip()
            if check and check(answer):
                raise click.UsageError(check(answer))
            return answer
        return click.prompt(text, default=default or ("" if optional else None),
                            show_default=bool(default), value_proc=proc)
    return ask


# What --preview given without a file name means: STORY-preview.png
PREVIEW_DEFAULT = "STORY-preview.png"

# The keys of an options file that are not the options' own names: the story,
# and the options that name files, which are found from the file's folder
OPTIONS_PARAMETERS = {"story": "story_filepath", "art": "art_filepath",
                      "preview": "preview_filepath", "output": "output_filepath"}
OPTIONS_PATHS = set(OPTIONS_PARAMETERS)
# Tables an options file may have for other tools, which cambz-disc ignores
OPTIONS_IGNORED = {"catalogue"}


def read_options(options_filepath, parameter_names):
    """An options file's options, as the parameters' defaults: {name: value}.

    Its keys are the long options without --, such as art and save-note (or
    save_note), and story for STORY. A file it names is found from the options
    file's folder, unless its path is absolute. A flag is true or false; for
    --saves/--no-saves, saves = true or false.
    """
    try:
        with options_filepath.open("rb") as options_file:
            data = tomllib.load(options_file)
    except (OSError, tomllib.TOMLDecodeError) as error:
        raise click.BadParameter(f"cannot read {options_filepath}: {error}", param_hint="--options")
    defaults = {}
    for key, value in data.items():
        if key in OPTIONS_IGNORED:
            continue
        option = key.replace("_", "-")
        name = OPTIONS_PARAMETERS.get(option, option.replace("-", "_"))
        if name not in parameter_names or name in ("options", "no_input", "force"):
            raise click.BadParameter(f"{options_filepath} has {key}, which is not one of the options",
                                     param_hint="--options")
        if option in OPTIONS_PATHS and isinstance(value, str):
            value = str(options_filepath.parent / value)
        defaults[name] = value
    return defaults


def load_options(ctx, param, options_filepath):
    """--options: the file's options become the defaults, under the command line's."""
    if options_filepath is not None:
        names = {parameter.name for parameter in ctx.command.params}
        ctx.default_map = {**(ctx.default_map or {}), **read_options(options_filepath, names)}


class DefaultGroup(click.Group):
    """A group whose first command is the one run when no command is named:
    cambz-disc STORY is cambz-disc make STORY."""

    def parse_args(self, ctx, args):
        if args and args[0] not in self.commands and args[0] not in ctx.help_option_names:
            args = [next(iter(self.commands)), *args]
        return super().parse_args(ctx, args)


CONTEXT_SETTINGS = {"help_option_names": ["-h", "--help"]}


@click.group(cls=DefaultGroup, context_settings=CONTEXT_SETTINGS)
def main():
    """Make Acorn DFS disc images of Z-machine stories for CambZ on Panos.

    cambz-disc STORY [options] is cambz-disc make STORY [options]: see
    cambz-disc make --help.
    """


@main.command(context_settings=CONTEXT_SETTINGS)
@click.argument("story_filepath", metavar="STORY",
                type=click.Path(exists=True, dir_okay=False, path_type=pathlib.Path))
@click.option("--options", "options_filepath", metavar="FILE", is_eager=True, expose_value=False,
              type=click.Path(exists=True, dir_okay=False, path_type=pathlib.Path), callback=load_options,
              help="Read options from FILE, a TOML file such as games/adventure/game.toml: each key a "
                   "long option without --, such as author or save-note, and story for STORY. Files "
                   "it names are found from its folder. Options given here too win.")
@click.option("--art", "art_filepath", type=click.Path(exists=True, dir_okay=False, path_type=pathlib.Path),
              help="The picture to show while the story loads: in any common format, such as JPEG or PNG. "
                   "Without it, if STORY is a Blorb (.zblorb) with a cover picture, the cover is used.")
@click.option("--no-art", is_flag=True, help="No picture: CambZ shows its own.")
@click.option("--name", help="The story's name on the disc, NAME-dat: at most 7 lower-case letters and digits.")
@click.option("--title", help="The game's title, for the readme and the installer.")
@click.option("--disc-title", help="The disc's title: at most 12 characters.")
@click.option("--author", help="Who wrote the game, for the readme.")
@click.option("--year", help="When it was first published, for the readme.")
@click.option("--about", help="A sentence or two about the game, for the readme.")
@click.option("--saves/--no-saves", default=None, help="Whether the game can be saved and restored.")
@click.option("--save-note", help="What the readme says about saving, in place of the usual words.")
@click.option("--dither", type=click.Choice(picture.DITHERS), default="auto", show_default=True,
              help="How the picture is made black and white: threshold for black and white art, "
                   "floyd for photographs and paintings, ordered for a regular pattern.")
@click.option("--fit", type=click.Choice(picture.FITS), default="pad", show_default=True,
              help="How a picture not the screen's shape (5 by 4) is fitted: with black either side, "
                   "cut down, or stretched.")
@click.option("--align", type=click.Choice(picture.ALIGNS), default="centre", show_default=True,
              help="Which part of the picture --fit crop keeps, or where --fit pad puts it.")
@click.option("--crop", metavar="LEFT,TOP,RIGHT,BOTTOM",
              help="Show only this part of the picture, before fitting it: each edge in the "
                   "picture's pixels or a percentage, such as 0,10%,100%,90%.")
@click.option("--invert", is_flag=True, help="Swap black and white in the picture.")
@click.option("--preview", "preview_filepath", type=click.Path(dir_okay=False, path_type=pathlib.Path),
              is_flag=False, flag_value=PREVIEW_DEFAULT,
              help="Also write the picture as the screen shows it, as a PNG, to look at: "
                   "to FILE, or without one to STORY-preview.png.")
@click.option("-o", "--output", "output_filepath", type=click.Path(dir_okay=False, path_type=pathlib.Path),
              help="The disc image to write. [default: NAME.ssd]")
@click.option("--force", is_flag=True, help="Replace the disc image if it is there already.")
@click.option("--no-input", is_flag=True, help="Ask nothing: take the defaults.")
def make(story_filepath, art_filepath, no_art, name, title, disc_title, author, year, about, saves,
         save_note, dither, fit, align, crop, invert, preview_filepath, output_filepath, force, no_input):
    """Make an Acorn DFS disc image of a Z-machine STORY for CambZ on Panos.

    The disc holds the story, its picture, an installer for a hard disc or a
    file server, and a readme. STORY is Z-code, versions 1 to 5 (.z3, .z5,
    .dat), or a Blorb (.zblorb), which can bring its cover and details.
    """
    try:
        story = stories.read_story(story_filepath)
    except (OSError, stories.StoryError) as error:
        raise click.ClickException(str(error))
    report_story(story, story_filepath)
    if preview_filepath == pathlib.Path(PREVIEW_DEFAULT):
        preview_filepath = story_filepath.with_name(f"{story_filepath.stem}-preview.png")
    picture_file = make_picture(story, art_filepath, no_art, dither, fit, align, crop, invert,
                                preview_filepath)
    interactive = not no_input and terminal()
    ask = asker(interactive)
    stem = story_filepath.stem

    name = ask(name, "Name on the disc", disc.default_name(stem), disc.name_problem)
    title = ask(title, "Title", story.title or disc.default_title(stem))
    disc_title = ask(disc_title, "Disc title", disc.default_disc_title(title), disc.disc_title_problem)
    author = ask(author, "Author", story.author or "", optional=True) or None
    year = ask(year, "Year", story.year or "", optional=True) or None
    about_given = about is not None
    about = ask(about, "About the game", story.headline or "", optional=True) or None
    if save_note is None:
        if saves is None:
            saves = click.confirm("Can the game be saved?", default=True) if interactive else True
        save_note = disc.SAVE_NOTE if saves else f"{title} has no save or restore."

    # Too big for one side with the rest: in two parts on a double-sided disc
    split = disc.needs_split(story.code, picture_file, disc.readme(name, title, save_note),
                             disc.installer(name, title, picture_file is not None))
    if split:
        click.echo(f"{story_filepath.name} is too big for one side of a disc: it goes in two parts "
                   f"on a double-sided disc, to be installed")
    readme_lines = disc.readme(name, title, save_note, author, year, about, split)
    if disc.readme_too_long(readme_lines) and about and not about_given and not interactive:
        click.secho(f"the readme leaves out the Blorb's headline, which does not fit: {about}",
                    fg="yellow", err=True)
        about = None
        readme_lines = disc.readme(name, title, save_note, author, year, about, split)
    if problems := disc.readme_problems(readme_lines):
        for problem in problems:
            click.secho(problem, fg="red", err=True)
        raise click.ClickException("the readme does not fit")
    if (warning := disc.readme_too_long(readme_lines)) and interactive and about:
        click.secho(warning, fg="yellow", err=True)
        shorter = click.prompt("About the game, shorter (RETURN keeps it)", default="",
                               show_default=False)
        if shorter:
            about = shorter
            readme_lines = disc.readme(name, title, save_note, author, year, about, split)
    if warning := disc.readme_too_long(readme_lines):
        click.secho(warning, fg="yellow", err=True)


    extension = ".dsd" if split else ".ssd"
    if output_filepath is None:
        output_filepath = pathlib.Path(f"{name}{extension}")
    elif output_filepath.suffix.lower() != extension:
        kind = "a double-sided disc" if split else "a single-sided disc"
        raise click.ClickException(f"the game goes on {kind}, so its image ends {extension}, "
                                   f"not {output_filepath.suffix or 'without one'}")
    if output_filepath.exists() and not force:
        if not (interactive and click.confirm(f"{output_filepath} is there already. Replace it?")):
            raise click.ClickException(f"{output_filepath} is there already: --force replaces it")
    try:
        free = disc.make_disc(output_filepath, name, disc_title, story.code, picture_file, readme_lines,
                              disc.installer(name, title, picture_file is not None, split), split)
    except disc.DiscError as error:
        raise click.ClickException(str(error))
    needed = disc.save_sectors(story.code)
    if not split and save_note == disc.SAVE_NOTE and needed > free:
        # Say in the readme where to save instead, if it still fits
        elsewhere_lines = disc.readme(name, title, disc.save_note_elsewhere(name, needed),
                                      author, year, about, split)
        if disc.readme_problems(elsewhere_lines) or (disc.readme_too_long(elsewhere_lines)
                                                     and not disc.readme_too_long(readme_lines)):
            told = "the readme has no room to say so"
        else:
            readme_lines = elsewhere_lines
            free = disc.make_disc(output_filepath, name, disc_title, story.code, picture_file,
                                  readme_lines, disc.installer(name, title, picture_file is not None),
                                  split)
            told = "the readme says to save on another disc, or to install the game"
        click.secho(f"a saved game takes {needed} sectors, and this disc has {free} free: {told}",
                    fg="yellow", err=True)
    if split:
        click.echo(f"made {output_filepath}: {disc_title}, with {name}-dat in two parts, "
                   f"{disc.PARTS[0]}-dat and {disc.PARTS[1]}-dat, on its two sides"
                   f"{', its picture' if picture_file else ''}, install and readme; "
                   f"{free} sectors free")
        click.echo(f"to install, with this in drive 1: set dir dfs::1, then install")
    else:
        click.echo(f"made {output_filepath}: {disc_title}, with {name}-dat"
                   f"{', its picture' if picture_file else ''}, install and readme; "
                   f"{free} sectors free")
        click.echo(f"to play, with CAMBZ in drive 0 and this in drive 1: "
                   f"set dir dfs::1, then dfs::0.cambz {name}-dat")


def fetched(url, dirpath, what):
    """The file a URL names, fetched into dirpath unless it is there already."""
    try:
        filepath = dirpath / fetching.url_filename(url)
        if filepath.is_file():
            click.echo(f"{what}: {filepath}, there already")
        else:
            fetching.fetch(url, filepath)
            click.echo(f"{what}: fetched {filepath}")
    except fetching.FetchError as error:
        raise click.ClickException(str(error))
    return filepath


@main.command(context_settings=CONTEXT_SETTINGS)
@click.argument("story_source", metavar="STORY")
@click.option("--art", "art_source", metavar="PICTURE",
              help="The picture, a file or a URL. [default: the one picture beside a story file]")
@click.option("-o", "--output", "output_filepath", type=click.Path(dir_okay=False, allow_dash=True,
              path_type=pathlib.Path),
              help="The file to write, or - for the screen. [default: game.toml beside a story "
                   "file, or in the current folder for a URL]")
@click.option("--keep", is_flag=True,
              help="Fetch a URL's file beside game.toml, to be kept with it, not into downloads/.")
@click.option("--force", is_flag=True, help="Replace game.toml if it is there already.")
def template(story_source, art_source, output_filepath, keep, force):
    """Write a game.toml for STORY, to edit and give to cambz-disc --options.

    STORY is a story file, or a URL, such as one on the IF Archive. A URL's
    story is fetched into downloads/ beside game.toml, which git ignores in
    CambZ's games/, and game.toml gives the URL as story-url, from which the
    build fetches it again when it is missing; with --keep it is fetched
    beside game.toml, to be kept with it. --art may be a URL too (art-url).

    What the story gives is filled in: the name on the disc and the title from
    its file name, or from a Blorb, with its author, year and headline; and a
    picture beside a story file, if there is just one, as art. The other
    options are there commented out, each with what it does. In CambZ's
    repository, put game.toml, with the story and the picture if they are
    kept, in a folder of games/, and the build makes the disc.
    """
    to_screen = output_filepath == pathlib.Path("-")
    story_url = story_source if fetching.is_url(story_source) else None
    if story_url:
        base_dirpath = output_filepath.parent if output_filepath and not to_screen else pathlib.Path()
    else:
        story_filepath = pathlib.Path(story_source)
        if not story_filepath.is_file():
            raise click.BadParameter(f"{story_source} is not a file or a URL", param_hint="STORY")
        base_dirpath = output_filepath.parent if output_filepath and not to_screen else story_filepath.parent
    if output_filepath is None:
        output_filepath = base_dirpath / "game.toml"
    if not to_screen and output_filepath.exists() and not force:
        raise click.ClickException(f"{output_filepath} is there already: --force replaces it")
    fetch_dirpath = base_dirpath if keep else base_dirpath / "downloads"
    if story_url:
        story_filepath = fetched(story_url, fetch_dirpath, "story")
    try:
        story = stories.read_story(story_filepath)
    except (OSError, stories.StoryError) as error:
        raise click.ClickException(str(error))

    art_url = art_source if art_source and fetching.is_url(art_source) else None
    art_filepath = None
    if art_url:
        art_filepath = fetched(art_url, fetch_dirpath, "picture")
    elif art_source:
        art_filepath = pathlib.Path(art_source)
        if not art_filepath.is_file():
            raise click.BadParameter(f"{art_source} is not a file or a URL", param_hint="--art")
    if art_filepath:
        try:
            with Image.open(art_filepath) as image:
                image.verify()
        except (OSError, UnidentifiedImageError) as error:
            raise click.ClickException(f"cannot read the picture {art_filepath}: {error}")

    text = templates.template(story_filepath, story, None if to_screen else output_filepath, make.params,
                              art_filepath=art_filepath, story_url=story_url, art_url=art_url,
                              pictures_beside=not story_url)
    if to_screen:
        click.echo(text, nl=False)
        return
    if output_filepath.exists() and not force:
        raise click.ClickException(f"{output_filepath} is there already: --force replaces it")
    try:
        output_filepath.write_text(text, encoding="utf-8")
    except OSError as error:
        raise click.ClickException(f"cannot write {output_filepath}: {error}")
    click.echo(f"made {output_filepath}: edit it, then cambz-disc --options {output_filepath}")


def report_story(story, story_filepath):
    click.echo(f"{story_filepath.name}: version {story.version}, release {story.release}, "
               f"serial {story.serial}, {len(story.code):,} bytes")
    if story.title or story.author:
        click.echo(f"  from its Blorb: {story.title or '?'}"
                   f"{', by ' + story.author if story.author else ''}"
                   f"{', ' + story.year if story.year else ''}"
                   f"{', with a cover' if story.cover else ''}")
    if not story.checksum_ok():
        click.secho("  its checksum is wrong: the story may be damaged", fg="yellow", err=True)


def make_picture(story, art_filepath, no_art, dither, fit, align, crop, invert, preview_filepath):
    """title-dat, from --art or the Blorb's cover, or None."""
    if no_art:
        return None
    try:
        if art_filepath:
            image, source = Image.open(art_filepath), art_filepath.name
        elif story.cover:
            image, source = stories.open_cover(story.cover), "the Blorb's cover"
        else:
            return None
        image.load()
    except (OSError, UnidentifiedImageError) as error:
        raise click.ClickException(f"cannot read the picture: {error}")
    box = None
    if crop:
        try:
            box = picture.crop_box(crop, image.width, image.height)
        except ValueError as error:
            raise click.BadParameter(str(error), param_hint="--crop")
    screen, used = picture.screen_image(image, dither, fit, invert, box, align)
    data, codes, packed = picture.title_file(screen)
    click.echo(f"picture: {source}, {image.width} by {image.height}, made 1-bit by {used}: "
               f"{codes:,} bytes of VDU codes in {packed:,}")
    if preview_filepath:
        try:
            picture.preview(screen).save(preview_filepath)
        except (OSError, ValueError) as error:
            raise click.ClickException(f"cannot write the preview {preview_filepath}: {error}")
        click.echo(f"preview: {preview_filepath}")
    return data
