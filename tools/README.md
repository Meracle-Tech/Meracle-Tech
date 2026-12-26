# Profile Link Check

Run this from the root of a public profile repository with Python 3.10 or newer. No packages or credentials are required.

```sh
python tools/check_links.py README.md
python -m unittest discover -s tools
```

Each line of output includes the source line number, a result and the target. An unavailable link may point to private content. Check the URL and visibility before changing it.

| Result | Meaning |
|---|---|
| OK | The target is accessible. |
| UNAVAILABLE | A local file is missing or GitHub replied with 404 or 410. |
| INVALID | The target contains an invalid path. |
| UNKNOWN | A timeout, rate limit or unexpected HTTP response prevented verification. |
| SKIP | The target is outside the supported formats. |

Exit code 1 indicates an invalid or unavailable target. Code 2 means a check was inconclusive or no supported link was found. Code 0 means at least one link passed and no supported check failed.

## Scope

This is a small checker for simple inline Markdown links. It checks local paths under the document directory and public GitHub repository, blob and tree URLs. It ignores fragments and assumes a branch name without slashes. It skips external sites, issues and pull requests. Reference links, HTML, nested parentheses and full Markdown parsing are outside its scope.

Public GitHub links cause read-only requests to the GitHub API, which receives the repository and file paths. Use it on public documentation. The tests use simulated API responses and work offline.
