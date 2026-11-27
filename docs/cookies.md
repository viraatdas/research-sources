# Signing in with browser cookies

X search and timelines, and live Reddit through [`rdt`](https://github.com/jackwener/rdt-cli), act as your own account. On a machine without a desktop browser, such as a server your agents run on, you give them that account by copying its cookies from a browser where you are signed in.

`scripts/import_cookies.py` takes a cookie export, keeps only the cookies the source needs, writes them to a file only your user can read (mode 600), and never prints a value.

## 1. Export the cookies

1. Install a cookie extension in the browser you use, for example [Cookie-Editor](https://cookie-editor.com/) for Chrome, Firefox or Safari.
2. Open a signed-in tab on the site (`x.com` or `reddit.com`) and reload it, so the cookies are fresh.
3. Open the extension and choose **Export**, then **JSON**. The export is now on your clipboard.

Use an account you are willing to have limited. X and Reddit can rate-limit or lock an account that reads automatically, so a secondary account is safer.

## 2. Import them on the machine

From this checkout, run the command for the site and paste the export, then press Ctrl-D:

```sh
python3 scripts/import_cookies.py x        # writes AUTH_TOKEN and CT0 to ~/.config/rsrc/x.env
python3 scripts/import_cookies.py reddit   # writes ~/.config/rdt-cli/credential.json for rdt
```

The export can also be a file: `python3 scripts/import_cookies.py x export.json`. Delete that file afterwards.

| Site | Cookies kept | Written to |
|---|---|---|
| X | `auth_token`, `ct0` | `$RSRC_X_ENV`, or `~/.config/rsrc/x.env`, as `AUTH_TOKEN=` and `CT0=`. Other lines in the file, such as `RSRC_X_SEARCH`, stay |
| Reddit | `reddit_session` (required), plus `token_v2`, `loid`, `csrf_token`, `edgebucket`, `session_tracker`, `csv` when present | `~/.config/rdt-cli/credential.json` |

To make every X search start from your account, add `RSRC_X_SEARCH=x-graphql` to the env file. [x-session.md](x-session.md) explains the search order.

## 3. Check it

```sh
rsrc check x                                  # local setup only
rsrc x search "claude code" --limit 3         # a real signed-in search
rdt status && rdt search "claude code" -n 3   # Reddit through rdt
```

`auth_failed` from X, or `rdt status` reporting `Access forbidden`, means the site refused the session. Export again from a freshly reloaded tab. If a fresh export is refused too, the site is probably refusing the machine's network rather than the cookies. See [server-setup.md](server-setup.md#what-works-from-a-cloud-server).

## Keep them safe

- **Never paste cookies into a chat with an agent.** The chat keeps a copy. Paste them only into the import command in a terminal.
- **They are a login.** Anyone with `auth_token` or `reddit_session` is signed in as you until the session ends.
- **To revoke them,** log that session out: X's Settings > Security and account access > Apps and sessions > Sessions, or Reddit's Settings > Account > log out of all sessions. Then export and import again.
- **They expire.** Reddit's `token_v2` lasts a day and is renewed from `reddit_session`. X rotates `ct0`. A source that worked and then returns `auth_failed` needs a fresh export.
