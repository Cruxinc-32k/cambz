"""Stories and pictures named by a URL, which cambz-disc fetches into a cache.

The cache is $CAMBZ_DISC_CACHE, or the user's cache folder: ~/Library/Caches/
cambz-disc on a Mac, %LOCALAPPDATA%/cambz-disc on Windows, and elsewhere
$XDG_CACHE_HOME/cambz-disc or ~/.cache/cambz-disc. CambZ's build uses
build/downloads/ in its repository. Each file is kept under a folder named for
its URL, with the name the URL gives it, so that a story's name is its own:
.../games/zcode/advent.z3 is cached as CACHE/0123456789abcdef/advent.z3.
"""
import hashlib
import os
import pathlib
import sys
import urllib.error
import urllib.parse
import urllib.request

SCHEMES = ("http", "https", "file")
TIMEOUT_SECONDS = 60
CACHE_VARIABLE = "CAMBZ_DISC_CACHE"


class FetchError(Exception):
    pass


def is_url(text):
    return isinstance(text, str) and urllib.parse.urlsplit(text).scheme.lower() in SCHEMES


def url_filename(url):
    """The file's name, from the URL's path: .../games/zcode/advent.z3 is advent.z3."""
    filename = pathlib.PurePosixPath(urllib.parse.unquote(urllib.parse.urlsplit(url).path)).name
    if not filename:
        raise FetchError(f"{url} does not end in a file's name")
    return filename


def cache_dirpath():
    if os.environ.get(CACHE_VARIABLE):
        return pathlib.Path(os.environ[CACHE_VARIABLE])
    home_dirpath = pathlib.Path.home()
    if sys.platform == "darwin":
        return home_dirpath / "Library" / "Caches" / "cambz-disc"
    if sys.platform == "win32" and os.environ.get("LOCALAPPDATA"):
        return pathlib.Path(os.environ["LOCALAPPDATA"]) / "cambz-disc"
    return pathlib.Path(os.environ.get("XDG_CACHE_HOME") or home_dirpath / ".cache") / "cambz-disc"


def cached_filepath(url, dirpath=None):
    """Where the URL's file is, or will be, in the cache."""
    key = hashlib.sha256(url.encode("utf-8")).hexdigest()[:16]
    return (dirpath or cache_dirpath()) / key / url_filename(url)


def cached(url, dirpath=None, echo=None):
    """The URL's file in the cache, fetched first if it is not there."""
    filepath = cached_filepath(url, dirpath)
    if not filepath.is_file():
        fetch(url, filepath)
        if echo:
            echo(f"fetched {url}")
    return filepath


def fetch(url, filepath):
    """Write what the URL gives to filepath, by way of a .partial beside it."""
    filepath.parent.mkdir(parents=True, exist_ok=True)
    partial_filepath = filepath.with_name(filepath.name + ".partial")
    request = urllib.request.Request(url, headers={"User-Agent": "cambz-disc"})
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            partial_filepath.write_bytes(response.read())
        partial_filepath.replace(filepath)
    except (OSError, urllib.error.URLError, ValueError) as error:
        partial_filepath.unlink(missing_ok=True)
        raise FetchError(f"cannot fetch {url}: {error}") from error
