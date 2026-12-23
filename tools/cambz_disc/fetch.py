"""Fetching a story or a picture named by a URL, for cambz-disc template."""
import pathlib
import urllib.error
import urllib.parse
import urllib.request

SCHEMES = ("http", "https", "file")
TIMEOUT_SECONDS = 60


class FetchError(Exception):
    pass


def is_url(text):
    return urllib.parse.urlsplit(text).scheme.lower() in SCHEMES


def url_filename(url):
    """The file's name, from the URL's path: .../games/zcode/advent.z3 is advent.z3."""
    filename = pathlib.PurePosixPath(urllib.parse.unquote(urllib.parse.urlsplit(url).path)).name
    if not filename:
        raise FetchError(f"{url} does not end in a file's name")
    return filename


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
