"""Check direct public GitHub repository and file links in a Markdown profile."""
import argparse
from functools import lru_cache
from pathlib import Path
import re
import sys
from urllib.error import HTTPError, URLError
from urllib.parse import quote, unquote, urlsplit
from urllib.request import Request, urlopen

INLINE = re.compile(r'\]\(([^\s)]+)\)')
NAME = re.compile(r'[A-Za-z0-9_.-]+')
API = 'https://api.github.com/repos/'


def links(text):
    """Read simple inline links, ignoring common fenced code examples."""
    fence = None
    for number, line in enumerate(text.splitlines(), 1):
        marker = re.match(r'^\s*(`{3,}|~{3,})', line)
        if marker:
            if fence is None:
                fence = marker[1]
            elif marker[1][0] == fence[0] and len(marker[1]) >= len(fence):
                fence = None
            continue
        if fence is None:
            for match in INLINE.finditer(line):
                yield number, match[1]


def endpoint(url):
    """Build a GitHub API path from supported links. Never fetch an arbitrary host."""
    parsed = urlsplit(url)
    if parsed.netloc.lower() != 'github.com':
        return None
    parts = unquote(parsed.path.strip('/')).split('/')
    if len(parts) < 2:
        return None
    if any(piece in {'', '.', '..'} for piece in parts):
        raise ValueError('invalid path')
    owner, repo, *rest = parts
    if not NAME.fullmatch(owner) or not NAME.fullmatch(repo):
        raise ValueError('invalid repository name')
    base = API + owner + '/' + repo
    if not rest:
        return base
    if rest[0] not in ('blob', 'tree') or len(rest) < 3:
        return None
    path = quote('/'.join(rest[2:]), safe='/')
    return base + '/contents/' + path + '?ref=' + quote(rest[1], safe='')


@lru_cache(maxsize=256)
def status(api):
    req = Request(api, headers={'User-Agent': 'meracle-profile-check',
                                'Accept': 'application/vnd.github+json'})
    try:
        with urlopen(req, timeout=15) as response:
            return response.status
    except HTTPError as exc:
        return exc.code
    except (URLError, OSError):
        return 0


def check(text, lookup=status, root=None):
    for line, url in links(text):
        try:
            parsed = urlsplit(url)
            if root and not parsed.scheme and not parsed.netloc and parsed.path:
                target = (root / unquote(parsed.path)).resolve()
                if not target.is_relative_to(root):
                    raise ValueError('path outside document directory')
                yield line, 'OK' if target.exists() else 'UNAVAILABLE', url
                continue
            api = endpoint(url)
        except ValueError:
            yield line, 'INVALID', url
            continue
        if not api:
            yield line, 'SKIP', url
            continue
        code = lookup(api)
        result = {200: 'OK', 404: 'UNAVAILABLE', 410: 'UNAVAILABLE'}.get(code, 'UNKNOWN')
        yield line, result, url


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('path', type=Path, nargs='?', default=Path('README.md'))
    args = parser.parse_args()
    try:
        text = args.path.read_text(encoding='utf-8')
    except (OSError, UnicodeError) as exc:
        parser.error(str(exc))
    outcomes = set()
    for line, result, url in check(text, root=args.path.resolve().parent):
        print(f'{line:4}  {result:11} {url!r}')
        outcomes.add(result)
    if outcomes & {'INVALID', 'UNAVAILABLE'}:
        return 1
    if 'UNKNOWN' in outcomes or 'OK' not in outcomes:
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())
