#!/usr/bin/env python3
"""Save the cookies a signed-in source needs from a browser cookie export.

Usage:
    python3 scripts/import_cookies.py x [EXPORT.json]
    python3 scripts/import_cookies.py reddit [EXPORT.json]

EXPORT.json is the JSON a cookie extension such as Cookie-Editor exports for
the site: a list of objects with at least `name`, `value` and `domain`. With no
file, the export is read from stdin (paste it, then Ctrl-D).

- `x` writes AUTH_TOKEN and CT0 to the rsrc X env file ($RSRC_X_ENV, or
  ~/.config/rsrc/x.env), keeping every other line in it.
- `reddit` writes the reddit.com cookies to rdt-cli's credential file
  (~/.config/rdt-cli/credential.json), for live Reddit through `rdt`.

Both files are written with mode 600. Cookie values are never printed.
"""

from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

X_DOMAINS = ("x.com", "twitter.com")
X_COOKIES = {"auth_token": "AUTH_TOKEN", "ct0": "CT0"}
REDDIT_DOMAINS = ("reddit.com",)
REDDIT_REQUIRED = ("reddit_session",)
REDDIT_KEPT = ("reddit_session", "token_v2", "loid", "csrf_token", "edgebucket", "session_tracker", "csv")


class CookieImportError(Exception):
    """A bad export or a missing cookie. The message never holds a value."""


def site_cookies(export: object, domains: tuple[str, ...]) -> dict[str, str]:
    if not isinstance(export, list):
        raise CookieImportError("the export must be a JSON list of cookies, as Cookie-Editor's Export > JSON gives")
    found: dict[str, str] = {}
    for cookie in export:
        if not isinstance(cookie, dict) or not isinstance(cookie.get("name"), str) or not isinstance(cookie.get("value"), str):
            raise CookieImportError("every cookie in the export needs a string `name` and `value`")
        domain = str(cookie.get("domain", "")).lstrip(".").lower()
        if any(domain == d or domain.endswith("." + d) for d in domains):
            found[cookie["name"]] = cookie["value"]
    return found


def write_private(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as handle:
        handle.write(text)
    os.chmod(tmp, 0o600)
    os.replace(tmp, path)


def import_x(export: object, env_file: Path) -> list[str]:
    cookies = site_cookies(export, X_DOMAINS)
    missing = [name for name in X_COOKIES if not cookies.get(name)]
    if missing:
        raise CookieImportError(f"the export has no {', '.join(missing)} cookie for x.com; export again from a signed-in x.com tab")
    keys = set(X_COOKIES.values())
    kept = []
    if env_file.exists():
        kept = [line for line in env_file.read_text().splitlines() if line.split("=", 1)[0].strip() not in keys]
    lines = kept + [f"{key}={cookies[name]}" for name, key in X_COOKIES.items()]
    write_private(env_file, "\n".join(lines) + "\n")
    return list(X_COOKIES.values())


def import_reddit(export: object, credential_file: Path) -> list[str]:
    cookies = site_cookies(export, REDDIT_DOMAINS)
    missing = [name for name in REDDIT_REQUIRED if not cookies.get(name)]
    if missing:
        raise CookieImportError(f"the export has no {', '.join(missing)} cookie for reddit.com; export again from a signed-in reddit.com tab")
    kept = {name: cookies[name] for name in REDDIT_KEPT if cookies.get(name)}
    record = {"cookies": kept, "source": "import_cookies", "username": None, "modhash": None,
              "saved_at": time.time(), "last_verified_at": None}
    write_private(credential_file, json.dumps(record, indent=2) + "\n")
    return list(kept)


def main(argv: list[str]) -> int:
    if len(argv) not in (1, 2) or argv[0] not in ("x", "reddit"):
        print(__doc__.strip(), file=sys.stderr)
        return 2
    raw = Path(argv[1]).read_text() if len(argv) == 2 else sys.stdin.read()
    try:
        export = json.loads(raw)
    except json.JSONDecodeError as error:
        print(f"import_cookies: the export is not JSON ({error.msg}, line {error.lineno})", file=sys.stderr)
        return 2
    home = Path.home()
    try:
        if argv[0] == "x":
            target = Path(os.environ.get("RSRC_X_ENV") or home / ".config" / "rsrc" / "x.env")
            saved = import_x(export, target)
        else:
            target = home / ".config" / "rdt-cli" / "credential.json"
            saved = import_reddit(export, target)
    except CookieImportError as error:
        print(f"import_cookies: {error}", file=sys.stderr)
        return 2
    print(f"saved {', '.join(saved)} to {target} (mode 600)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
