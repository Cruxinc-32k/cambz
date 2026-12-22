#!/bin/sh
# Make the discs in dist/ with oaknut's disc tool, which uv installs.
#
# Each disc's name has the version, from src/version.h, such as 2026_1:
#
#   tools/make-discs.sh source    cambz-source-VERSION.dsd: the source, on both sides,
#                                 and the title screen
#   tools/make-discs.sh test      cambz-test.dsd: build/panos/cambz-rif, the title
#                                 screen, and the test stories and their commands
#   tools/make-discs.sh program   cambz-VERSION.ssd: the program, its title,
#                                 "install", which copies them to a hard disc
#                                 or file server, and readme-txt
#   tools/make-discs.sh archives  cambz-VERSION.zip, cambz-games-VERSION.zip and
#                                 cambz-source-VERSION.zip, for an Econet file
#                                 server: the program, the games and the source
#   tools/make-discs.sh games     GAME-VERSION.ssd for each game, single-sided, made
#                                 by cambz-disc: the story, its picture as
#                                 title-dat, "install", which copies it to a
#                                 hard disc or file server beside CAMBZ, and
#                                 readme-txt
#
# The title screen, build/title/title-dat, is made by tools/make-title.py, and so
# is each story's own picture, build/title/STORY-pic, from
# docs/images/stories/STORY.png if there is one. Panos's type -pic is the
# directory k on DFS, which Panos must be told: set var file$dfs:-pic "k.-".
#
# The discs are Acorn DFS, 80 tracks. The source does not fit on one side, so its
# disc is double-sided: Panos reads the sides as dfs::0 and dfs::2.
set -eu
project_dirpath=$(cd "$(dirname "$0")/.." && pwd)
cd "$project_dirpath"
mkdir -p dist
disc() { tools/disc.sh "$@"; }
version=$(tools/version.sh)
disc_version=$(tools/version.sh --file)
uv run --quiet --locked python -I tools/make-title.py >/dev/null
for picture_filepath in docs/images/stories/*.png; do
    [ -e "$picture_filepath" ] || continue
    story_name=$(basename "$picture_filepath" .png)
    uv run --quiet --locked python -I tools/make-title.py "$picture_filepath" \
        --out "build/title/$story_name-pic" >/dev/null
done

# Modules on each side of the source disc, about half the source on each
side0_modules="cambz plusfns czio input czfile options"
side2_modules="message object globals init jump prop interp page print enhance vars support fns status"

# Each game: its disc's name, the story, its name on the disc, its title, and
# cambz-disc's options for the readme. "each_game FUNCTION" calls the function
# with each, for the discs ("play") and the games' archive ("archive_game").
each_game() {
    # The years are those of the releases here, from their serial numbers
    "$1" adventure-$disc_version.ssd external/stories/advent.z3 advent ADVENTURE \
        --author "Jesse McGrew" --year 2015 \
        --about "Adapted from Adventure by Willie Crowther and Don Woods (1977)."
    "$1" catseye-$disc_version.ssd external/stories/catseye.z3 catseye "CATS EYE" \
        --author "Dave Bernazzani" --year 2004 \
        --save-note "Cat's Eye is a short game, with no save or restore."
    "$1" dejavu-$disc_version.ssd external/stories/dejavu.z3 dejavu "DEJA VU" \
        --author "Graham Nelson" --year 1993
    "$1" moonglow-$disc_version.ssd external/stories/moonglow.z3 moonglo MOONGLOW \
        --author "Dave Bernazzani" --year 2004
    # Version 5
    "$1" 905-$disc_version.ssd external/stories/905.z5 game905 9:05 \
        --author "Adam Cadre" --year 2012
    "$1" balances-$disc_version.ssd external/stories/Balances.z5 balance BALANCES \
        --author "Graham Nelson" --year 1996
    "$1" photopia-$disc_version.dsd external/stories/photopia.z5 photopi PHOTOPIA \
        --author "Adam Cadre" --year 2012
    "$1" shade-$disc_version.ssd external/stories/shade.z5 shade SHADE \
        --author "Andrew Plotkin" --year 2000 \
        --about "It may be given away, but not sold or put in a collection for profit."
    "$1" minster-$disc_version.dsd external/stories/minster.z5 minster CHRISTMINSTER \
        --disc-title MINSTER --author "Gareth Rees" --year 1996 \
        --about "Type help licence in the game for the terms on which it may be copied."
    "$1" curses-$disc_version.dsd external/stories/curses.z5 curses CURSES \
        --author "Graham Nelson" --year 1995 \
        --about "It may be given away, as long as no one makes a profit on it."
    "$1" zokoban-$disc_version.ssd external/stories/Zokoban.z5 zokoban ZOKOBAN \
        --author "Jake Wildstrom" --year 1999 \
        --save-note "Zokoban is played with single keys, listed at the top of the screen. It has no save or restore."
    "$1" zsnake-$disc_version.ssd external/stories/zsnake.z5 zsnake ZSNAKE \
        --author "Zach Matley" --year 2001 \
        --save-note "ZSnake is played with single keys. S saves its settings and scores to a file you name, such as zsnake1-dat; R restores them."
    "$1" samegame-$disc_version.ssd external/stories/SameGame.z5 samegam SAMEGAME \
        --author "Kevin Bracey" --year 1998 \
        --save-note "SameGame is played with the cursor keys and RETURN. It keeps its high scores in samegam-txt, in the current directory."
}

case $1 in
source)
    image_filepath=dist/cambz-source-$disc_version.dsd
    rm -f "$image_filepath"
    disc create "$image_filepath" --title "CAMBZ SRC"
    # The Panos file name-type is t.name on a DFS disc, t standing for the type.
    add() { disc put --meta-format none "$image_filepath::$1" "$2"; }
    for module in $side0_modules; do add "0.c.$module" "src/$module.c"; done
    for module in $side2_modules; do add "2.c.$module" "src/$module.c"; done
    add 0.h.infocom src/infocom.h
    add 0.h.machine src/machine.h
    add 0.h.version src/version.h
    add 0.e.install panos/install.cmd
    add 0.e.build panos/build.cmd
    add 2.d.title build/title/title-dat
    ;;
test)
    # The program and the commands on side 0, the stories on side 2
    image_filepath=dist/cambz-test.dsd
    rm -f "$image_filepath"
    disc create "$image_filepath" --title "CAMBZ TEST"
    # No empty files: oaknut catalogues one in an order that leads Acorn DFS
    # to put the next file saved on top of others (PORTING.md)
    add() {
        [ -s "$2" ] || { echo "make-discs: $2 is empty" >&2; exit 1; }
        disc put --meta-format none "$image_filepath::$1" "$2"; }
    add 0.r.cambz build/panos/cambz-rif
    add 0.d.title build/title/title-dat
    add 0.d.ext tests/ext.z5            # side 2 is full
    stories_dirpath=external/stories
    add 2.d.advent "$stories_dirpath/advent.z3"
    add 2.d.catseye "$stories_dirpath/catseye.z3"
    add 2.d.dejavu "$stories_dirpath/dejavu.z3"
    add 2.d.czech "$stories_dirpath/czech/czech.z5"
    add 2.d.praxix "$stories_dirpath/praxix/praxix.z5"
    add 2.d.zsnake "$stories_dirpath/zsnake.z5"
    for name in advent catseye dejavu; do
        [ -e "build/title/$name-pic" ] && add "2.k.$name" "build/title/$name-pic"
    done
    for cmds_filepath in tests/*.cmds; do
        add "0.t.$(basename "$cmds_filepath" .cmds)" "$cmds_filepath"
    done
    ;;
program)
    # The program on a disc of its own, with CambZ's title and "install",
    # which copies both to a hard disc or a file server, where the games go
    # beside them. The readme says how to play a game from its own disc.
    image_filepath=dist/cambz-$disc_version.ssd
    rm -f "$image_filepath"
    disc_title="CAMBZ $version"                 # 12 characters at most
    [ ${#disc_title} -le 12 ] || disc_title="CAMBZ$version"
    disc create "$image_filepath" --title "$disc_title"
    # create without -force: with it, create replaces a directory that is
    # there already, and refuses one with files in it ("Dir not empty").
    # Without it, a directory that is there gives "Already exists", and the
    # command file goes on.
    install_filepath=build/title/cambz-install-cmd
    printf '%s\n' \
        "$ .key Dir[adfs::0.\$.games]" \
        "$ . Install CAMBZ from this disc, in the current directory, to a hard" \
        "$ . disc or a file server, where its games go too:" \
        "$ .    install                         to adfs::0.\$.games" \
        "$ .    install -dir nfs::\$.games      or to another directory" \
        "$ create -dir <Dir>" \
        "$ copy cambz-rif,title-dat -to <Dir> -force" \
        "$ copy readme-txt -to <Dir>.cambz-txt -force" \
        "$ .echo CAMBZ is in <Dir>. Install games there from their discs." \
        > "$install_filepath"
    readme_filepath=build/title/cambz-readme-txt
    printf '%s\n' \
        "CAMBZ $version, a Z-machine interpreter for Panos on the Acorn 32016" \
        "Second Processor, to play Infocom's games and others like them." \
        "" \
        "To play a game from its own disc, with this disc in drive 0 and the" \
        "game's in drive 1, type at the Panos prompt:" \
        "   set dir dfs::1" \
        "   dfs::0.cambz GAME-dat" \
        "where GAME-dat is the game on its disc, such as advent-dat." \
        "Type commands at the > prompt and press RETURN. Type quit to leave." \
        "" \
        "To install on a hard disc or a file server, with this disc in drive 0:" \
        "   set dir dfs::0" \
        "   install                     to adfs::0.\$.games, or" \
        "   install -dir nfs::\$.games   to another directory" \
        "then install the games there from their discs, and play them there:" \
        "   set dir adfs::0.\$.games" \
        "   cambz GAME-dat" \
        "" \
        "CAMBZ is ITF 4.02, the InfoTaskForce Z-machine interpreter, ported to" \
        "Panos by Dr Robert Smallshire and Claude Opus, 2026." \
        > "$readme_filepath"
    add() {
        [ -s "$2" ] || { echo "make-discs: $2 is missing or empty" >&2; exit 1; }
        disc put --meta-format none "$image_filepath::0.$1" "$2"; }
    add r.cambz build/panos/cambz-rif
    add d.title build/title/title-dat
    add e.install "$install_filepath"
    add t.readme "$readme_filepath"
    ;;
games)
    # A disc for each game, made by cambz-disc (tools/cambz_disc): the story,
    # its picture as title-dat, "install", which copies them to a hard disc
    # or a file server beside CAMBZ, and readme-txt. The program is on
    # cambz-VERSION.ssd. With CAMBZ in drive 0, after *Panos:
    #     set dir dfs::1
    #     dfs::0.cambz advent-dat
    # A story too big for one side goes on a double-sided disc,
    # GAME-VERSION.dsd, in two parts, to be installed (cambz-disc); the rest
    # are GAME-VERSION.ssd. A
    # game with no picture in docs/images/stories/ shows CambZ's own.
    play() {
        disc_filename=$1 story_filepath=$2 name=$3 title=$4; shift 4
        story_filename=$(basename "$story_filepath")
        picture_filepath="docs/images/stories/${story_filename%.*}.png"
        if [ -e "$picture_filepath" ]; then
            set -- --art "$picture_filepath" --dither threshold "$@"
        else
            set -- --no-art "$@"
        fi
        uv run --quiet --locked cambz-disc --no-input --force \
            -o "dist/$disc_filename" "$story_filepath" \
            --name "$name" --title "$title" "$@"
    }
    each_game play
    exit 0
    ;;
archives)
    # Three zips for an Econet file server, made with oaknut's disc tool, which
    # keeps Acorn's file information: unpack them there with SparkFS, SparkPlug
    # or another archiver that keeps it.
    #
    #   cambz-VERSION.zip         CambZ: the program, its title and a readme
    #   cambz-games-VERSION.zip   CambZ: every game, whole, with its picture if
    #                             it has one, and a readme of them all
    #   cambz-source-VERSION.zip  CambZSrc: the source, to build in place
    #
    # The program and the games unpack into the same directory, CambZ, where
    # "cambz GAME-dat" plays. Panos keeps name-type on a file server as the
    # file name in the directory _type, as on ADFS, so the zips are laid out
    # that way. Each file has the RISC OS type Text, which Panos gives every
    # file, and a date in 1986, as Panos 1.40 shows no date in 2026.
    stamp=1986-12-20T12:00:00
    zip_create() {
        rm -f "$1"
        disc create "$1"
    }
    zip_mkdir() {
        disc mkdir "$1:$2"
        disc set-datestamp "$1:$2" "$stamp"
    }
    zip_put() {
        disc put --meta-format none --filetype 0xfff --datestamp "$stamp" \
            --access WR/R "$1:$2" "$3"
    }
    wrap() { fold -s -w 72 | sed 's/ *$//'; }

    # The program
    zip_filepath=dist/cambz-$disc_version.zip
    zip_create "$zip_filepath"
    for directory in CambZ CambZ._rif CambZ._dat CambZ._txt; do
        zip_mkdir "$zip_filepath" "$directory"
    done
    readme_filepath=build/title/cambz-econet-txt
    printf '%s\n' \
        "CAMBZ $version, a Z-machine interpreter for Panos on the Acorn 32016" \
        "Second Processor, to play Infocom's games and others like them, from" \
        "an Econet file server." \
        "" \
        "This directory has the program. Unpack cambz-games-$disc_version.zip in the" \
        "same place, and the games join it here. Log on, start Panos, and make" \
        "this directory the current one; if it is at the root of the server:" \
        "   set dir nfs:\$.CambZ" \
        "   cambz GAME-dat" \
        "where GAME-dat is a game, such as advent-dat; games-txt lists them." \
        "Type commands at the > prompt and press RETURN. Type quit to leave." \
        "" \
        "To save, type save and a name ending in -dat, such as game1-dat;" \
        "restore asks for it again. Games are saved in the current directory;" \
        "if you may not write there, save to your own, such as nfs:&.game1-dat." \
        "" \
        "On the file server Panos's cambz-rif is the file cambz in directory" \
        "_rif, and so for the other types: title-dat is the picture shown while" \
        "a game loads, if it has none of its own (GAME-pic), and cambz-txt is" \
        "this readme." \
        "" \
        "CAMBZ is ITF 4.02, the InfoTaskForce Z-machine interpreter, ported to" \
        "Panos by Dr Robert Smallshire and Claude Opus, 2026." \
        > "$readme_filepath"
    zip_put "$zip_filepath" CambZ._rif.cambz build/panos/cambz-rif
    zip_put "$zip_filepath" CambZ._dat.title build/title/title-dat
    zip_put "$zip_filepath" CambZ._txt.cambz "$readme_filepath"
    echo "made $zip_filepath"

    # The games, whole, with the readme of them all
    zip_filepath=dist/cambz-games-$disc_version.zip
    zip_create "$zip_filepath"
    for directory in CambZ CambZ._dat CambZ._pic CambZ._txt; do
        zip_mkdir "$zip_filepath" "$directory"
    done
    games_readme_filepath=build/title/games-econet-txt
    {
        printf '%s\n' \
            "GAMES for CAMBZ $version, the Z-machine interpreter for Panos." \
            "" \
            "With CAMBZ's directory the current one, type cambz and the game's" \
            "name, such as: cambz advent-dat" \
            "" \
            "To save, type save and a name ending in -dat, such as game1-dat;" \
            "restore asks for it again. Games are saved in the current directory." \
            "The games are their authors', who allow them to be given away."
    } > "$games_readme_filepath"
    archive_game() {
        story_filepath=$2 name=$3 title=$4; shift 4
        author="" year="" about="" save_note=""
        while [ $# -gt 0 ]; do
            case $1 in
            --author) author=$2; shift 2 ;;
            --year) year=$2; shift 2 ;;
            --about) about=$2; shift 2 ;;
            --save-note) save_note=$2; shift 2 ;;
            *) shift 2 ;;
            esac
        done
        zip_put "$zip_filepath" "CambZ._dat.$name" "$story_filepath"
        story_filename=$(basename "$story_filepath")
        picture_filepath="build/title/${story_filename%.*}-pic"
        [ -e "$picture_filepath" ] && zip_put "$zip_filepath" "CambZ._pic.$name" "$picture_filepath"
        {
            echo
            echo "$name-dat   $title, by $author, $year."
            [ -z "$about" ] || echo "$about" | wrap
            [ -z "$save_note" ] || echo "$save_note" | wrap
        } >> "$games_readme_filepath"
    }
    each_game archive_game
    zip_put "$zip_filepath" CambZ._txt.games "$games_readme_filepath"
    echo "made $zip_filepath"

    # The source, to build in place
    zip_filepath=dist/cambz-source-$disc_version.zip
    zip_create "$zip_filepath"
    for directory in CambZSrc CambZSrc._c CambZSrc._h CambZSrc._cmd CambZSrc._dat CambZSrc._txt; do
        zip_mkdir "$zip_filepath" "$directory"
    done
    for module in $side0_modules $side2_modules; do
        zip_put "$zip_filepath" "CambZSrc._c.$module" "src/$module.c"
    done
    for header in infocom machine version; do
        zip_put "$zip_filepath" "CambZSrc._h.$header" "src/$header.h"
    done
    zip_put "$zip_filepath" CambZSrc._cmd.build panos/build.cmd
    zip_put "$zip_filepath" CambZSrc._dat.title build/title/title-dat
    source_readme_filepath=build/title/source-econet-txt
    printf '%s\n' \
        "The source of CAMBZ $version, the Z-machine interpreter for Panos, from" \
        "an Econet file server. To build it you need Acorn's 32000 C compiler" \
        "and write access to this directory. Log on, start Panos, and:" \
        "   set dir nfs:\$.CambZSrc" \
        "   build" \
        "which compiles each module with cc and links them into cambz-rif. It" \
        "takes a while, and stops at the first error. Then:" \
        "   cambz GAME-dat" \
        "for a game in the same directory, or nfs:\$.CambZ.advent-dat and the like." \
        "" \
        "On the file server Panos's cambz-c is the file cambz in directory _c," \
        "and so for the other types. The full source, the tests and the tools" \
        "are at https://github.com/rob-smallshire/cambz" \
        > "$source_readme_filepath"
    zip_put "$zip_filepath" CambZSrc._txt.readme "$source_readme_filepath"
    echo "made $zip_filepath"
    exit 0
    ;;
*)
    echo "make-discs: unknown disc $1" >&2; exit 1 ;;
esac
disc ls "$image_filepath::0" >/dev/null
echo "made $image_filepath"
