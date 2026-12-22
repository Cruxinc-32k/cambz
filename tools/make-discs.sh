#!/bin/sh
# Make the discs in dist/ with oaknut's disc tool, which uv installs.
#
#   tools/make-discs.sh source    cambz-source.dsd: the source, on both sides,
#                                 and the title screen
#   tools/make-discs.sh test      cambz-test.dsd: build/panos/cambz-rif, the title
#                                 screen, and the test stories and their commands
#   tools/make-discs.sh program   cambz-program.ssd: the program, its title,
#                                 "install", which copies them to a hard disc
#                                 or file server, and readme-txt
#   tools/make-discs.sh games     GAME.ssd for each game, single-sided, made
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

case $1 in
source)
    image_filepath=dist/cambz-source.dsd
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
    image_filepath=dist/cambz-program.ssd
    rm -f "$image_filepath"
    disc create "$image_filepath" --title "CAMBZ"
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
    version=$(sed -n 's/^#define[[:space:]]*CAMBZ_VERSION[[:space:]]*"\(.*\)"/\1/p' src/version.h)
    [ -n "$version" ] || { echo "make-discs: no version in src/version.h" >&2; exit 1; }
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
    # cambz-program.ssd. With CAMBZ in drive 0, after *Panos:
    #     set dir dfs::1
    #     dfs::0.cambz advent-dat
    # A story too big for one side goes on a double-sided disc, GAME.dsd,
    # in two parts, to be installed (cambz-disc); the rest are GAME.ssd. A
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
    # The years are those of the releases here, from their serial numbers
    play adventure.ssd external/stories/advent.z3 advent ADVENTURE \
        --author "Jesse McGrew" --year 2015 \
        --about "Adapted from Adventure by Willie Crowther and Don Woods (1977)."
    play catseye.ssd external/stories/catseye.z3 catseye "CATS EYE" \
        --author "Dave Bernazzani" --year 2004 \
        --save-note "Cat's Eye is a short game, with no save or restore."
    play dejavu.ssd external/stories/dejavu.z3 dejavu "DEJA VU" \
        --author "Graham Nelson" --year 1993
    play moonglow.ssd external/stories/moonglow.z3 moonglo MOONGLOW \
        --author "Dave Bernazzani" --year 2004
    # Version 5
    play 905.ssd external/stories/905.z5 game905 9:05 \
        --author "Adam Cadre" --year 2012
    play balances.ssd external/stories/Balances.z5 balance BALANCES \
        --author "Graham Nelson" --year 1996
    play photopia.dsd external/stories/photopia.z5 photopi PHOTOPIA \
        --author "Adam Cadre" --year 2012
    play shade.ssd external/stories/shade.z5 shade SHADE \
        --author "Andrew Plotkin" --year 2000 \
        --about "It may be given away, but not sold or put in a collection for profit."
    play minster.dsd external/stories/minster.z5 minster CHRISTMINSTER \
        --disc-title MINSTER --author "Gareth Rees" --year 1996 \
        --about "Type help licence in the game for the terms on which it may be copied."
    play curses.dsd external/stories/curses.z5 curses CURSES \
        --author "Graham Nelson" --year 1995 \
        --about "It may be given away, as long as no one makes a profit on it."
    play zokoban.ssd external/stories/Zokoban.z5 zokoban ZOKOBAN \
        --author "Jake Wildstrom" --year 1999 \
        --save-note "Zokoban is played with single keys, listed at the top of the screen. It has no save or restore."
    play zsnake.ssd external/stories/zsnake.z5 zsnake ZSNAKE \
        --author "Zach Matley" --year 2001 \
        --save-note "ZSnake is played with single keys. S saves its settings and scores to a file you name, such as zsnake1-dat; R restores them."
    play samegame.ssd external/stories/SameGame.z5 samegam SAMEGAME \
        --author "Kevin Bracey" --year 1998 \
        --save-note "SameGame is played with the cursor keys and RETURN. It keeps its high scores in samegam-txt, in the current directory."
    exit 0
    ;;
*)
    echo "make-discs: unknown disc $1" >&2; exit 1 ;;
esac
disc ls "$image_filepath::0" >/dev/null
echo "made $image_filepath"
