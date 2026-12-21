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
#   tools/make-discs.sh games     GAME.ssd for each game, single-sided: the
#                                 story, its picture as title-dat, "install",
#                                 which copies it to a hard disc or file server
#                                 beside CAMBZ, and readme-txt (see "play")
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
    stories_dirpath=external/stories
    add 2.d.advent "$stories_dirpath/advent.z3"
    add 2.d.catseye "$stories_dirpath/catseye.z3"
    add 2.d.dejavu "$stories_dirpath/dejavu.z3"
    add 2.d.czech "$stories_dirpath/czech/czech.z5"
    add 2.d.praxix "$stories_dirpath/praxix/praxix.z5"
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
    printf '%s\n' \
        "CAMBZ, a Z-machine interpreter for Panos on the Acorn 32016 Second" \
        "Processor, to play Infocom's games and others like them." \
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
    # A disc for each game, as disc name, story, Panos name (at most 7
    # characters on DFS) and disc title, without the program, which is on
    # cambz-program.ssd. The game's picture is title-dat beside the story,
    # which CambZ looks for there, so needs no type of its own on DFS; a game
    # with no picture has CambZ's. With CAMBZ in drive 0, after *Panos:
    #     set dir dfs::1
    #     dfs::0.cambz advent-dat
    # There is no command file of the game's name to play it: after a game
    # run from a command file with the story's name (e.advent and d.advent),
    # Panos fails each command file with "Channel" (PORTING.md).
    play() {
        disc_name=$1 story_filepath=$2 name=$3 title=$4 save_note=$5
        image_filepath=dist/$disc_name.ssd
        picture_filepath=build/title/$(basename "$story_filepath" .z3)-pic
        rm -f "$image_filepath"
        disc create "$image_filepath" --title "$title"
        # The installer copies the game from the current directory to a hard
        # disc or a file server, beside CAMBZ. There the picture goes beside
        # the story as $name-pic, so that games can share a directory; ADFS
        # and NFS need no mapping for the type -pic.
        install_filepath=build/title/$name-install-cmd
        picture_copy=
        [ -e "$picture_filepath" ] &&
            picture_copy="$ copy title-dat -to <Dir>.$name-pic -force"
        printf '%s\n' \
            "$ .key Dir[adfs::0.\$.games]" \
            "$ . Install $title from this disc, in the current directory, to a" \
            "$ . hard disc or a file server, where CAMBZ is:" \
            "$ .    install                         to adfs::0.\$.games" \
            "$ .    install -dir nfs::\$.games      or to another directory" \
            "$ create -dir <Dir>" \
            "$ copy $name-dat -to <Dir> -force" \
            ${picture_copy:+"$picture_copy"} \
            "$ copy readme-txt -to <Dir>.$name-txt -force" \
            "$ .echo $title is in <Dir>. To play it: set dir <Dir>, then: cambz $name-dat" \
            > "$install_filepath"
        # The readme, readme-txt, says how to play, install and save
        readme_filepath=build/title/$name-readme-txt
        {
            printf '%s\n' \
                "$title. Play on a Z-machine interpreter, such as CAMBZ." \
                "" \
                "To play with CAMBZ, with its disc in drive 0 and this disc in" \
                "drive 1, type at the Panos prompt:" \
                "   set dir dfs::1" \
                "   dfs::0.cambz $name-dat" \
                "Type commands at the > prompt and press RETURN. Type quit to leave." \
                "" \
                "To install on a hard disc or a file server, beside CAMBZ, with this" \
                "disc in drive 1:" \
                "   set dir dfs::1" \
                "   install                     to adfs::0.\$.games, or" \
                "   install -dir nfs::\$.games   to another directory" \
                "and play it there:" \
                "   set dir adfs::0.\$.games" \
                "   cambz $name-dat" \
                ""
            printf '%s\n' "$save_note"
        } > "$readme_filepath"
        entries="d.$name $story_filepath|e.install $install_filepath|t.readme $readme_filepath"
        [ -e "$picture_filepath" ] && entries="$entries|d.title $picture_filepath"
        old_ifs=$IFS; IFS='|'; set -- $entries; IFS=$old_ifs
        for entry in "$@"; do
            set -- $entry
            [ -s "$2" ] || { echo "make-discs: $2 is missing or empty" >&2; exit 1; }
            disc put --meta-format none "$image_filepath::0.$1" "$2"
        done
        disc ls "$image_filepath::0" >/dev/null
        echo "made $image_filepath"
    }
    saves="To save, type save and a name ending in -dat, such as game1-dat;
restore asks for it again. Games are saved in the current directory."
    play adventure external/stories/advent.z3 advent ADVENTURE "$saves"
    play catseye external/stories/catseye.z3 catseye "CATS EYE" \
        "Cat's Eye is a short game, with no save or restore."
    play dejavu external/stories/dejavu.z3 dejavu "DEJA VU" "$saves"
    play moonglow external/stories/moonglow.z3 moonglo MOONGLOW "$saves"
    exit 0
    ;;
*)
    echo "make-discs: unknown disc $1" >&2; exit 1 ;;
esac
disc ls "$image_filepath::0" >/dev/null
echo "made $image_filepath"
