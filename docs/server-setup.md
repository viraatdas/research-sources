# Setting up rsrc on a server shared by several agents

This is how `rsrc` runs on a headless Linux machine where Claude Code, Codex, Antigravity and opencode agents all work, as on a Rudder cloud home. Every agent gets the same command and the same skill, and the install survives a machine reset when `/workspace` does.

## Install the programs on a persistent path

Put uv's tool environments and their commands on a disk that persists and a folder that is already on every agent's `PATH`. Here that is `/workspace/tools`:

```sh
export UV_TOOL_DIR=/workspace/tools/uv-tools UV_TOOL_BIN_DIR=/workspace/tools/bin
uv tool install --python /usr/bin/python3 git+https://github.com/viraatdas/research-sources
uv tool install --python /usr/bin/python3 yt-dlp
uv tool install --python /usr/bin/python3 rdt-cli    # optional: live Reddit without Ego Lite
```

`youtube read` also needs `deno`. Without root, unpack the release binary:

```sh
mkdir -p /workspace/tools/deno && cd /workspace/tools/deno
curl -fsSL -o deno.zip https://github.com/denoland/deno/releases/latest/download/deno-x86_64-unknown-linux-gnu.zip
python3 -c 'import zipfile; zipfile.ZipFile("deno.zip").extractall(".")' && chmod +x deno && rm deno.zip
ln -sf /workspace/tools/deno/deno /workspace/tools/bin/deno
```

To update later, run `uv tool upgrade research-sources` with the same two variables set.

## Give every agent the skill

Keep one copy of the skill, this checkout's `skills/research-sources`, and link it into each agent's skills folder:

```sh
SKILL=/workspace/code/research-sources/skills/research-sources
ln -sfn "$SKILL" ~/.claude/skills/research-sources          # Claude Code
ln -sfn "$SKILL" ~/.codex/skills/research-sources           # Codex
mkdir -p ~/.gemini/config/skills ~/.config/opencode/skills
ln -sfn "$SKILL" ~/.gemini/config/skills/research-sources   # Antigravity
ln -sfn "$SKILL" ~/.config/opencode/skills/research-sources # opencode
```

A skill loads when its description matches the task. To make agents use it without being asked, also add a line to the instructions every agent reads (for example `~/.claude/CLAUDE.md`, which Codex can share as `~/.codex/AGENTS.md`): "When research needs what people say on X, Reddit, Hacker News, YouTube, LinkedIn or the App Store, use `rsrc` alongside web search."

## Sign in

X search and timelines and live Reddit need your session cookies. [cookies.md](cookies.md) covers exporting them from your browser and importing them with `scripts/import_cookies.py`.

## What works from a cloud server

Sites treat traffic from datacenter addresses (AWS, GCP and similar) differently from home connections. Measured from an AWS machine on 2026-11-27:

| Source | From a cloud address |
|---|---|
| Hacker News, App Store, LinkedIn post reads | Works |
| X post, thread and reply reads | Works (public FxTwitter route) |
| YouTube search | Works |
| YouTube video details and transcripts | Refused: YouTube asks the server to sign in to prove it is not a bot. `rsrc` passes no cookies by design, and reports say cookies do not get past this check from a datacenter address anyway |
| Reddit thread reads | Works through the Arctic Shift archive (a snapshot, not live) |
| Reddit search and live threads | Refused: Reddit answers 403 to this address for logged-out pages, for signed-in pages, and for its OAuth API with a valid session token. Ego Lite needs a desktop |
| X search and timelines | Refused with HTTP 401 for a session exported from a signed-in browser |

The refusals are about the network, not the tools. Measured the same day, other clients for the same site (YouTube.js, youtube-transcript-api, yt-dlp with six different YouTube clients) met the same block.

## Sending YouTube and X through a home connection

A Tailscale exit node on a home connection gives these requests a residential address without routing anything else. With Tailscale in userspace networking, only traffic sent to tailscaled's own proxy uses the exit node:

```sh
tailscaled --tun=userspace-networking --statedir=STATE --socket=SOCKET --port=41641 \
  --socks5-server=localhost:1055 --outbound-http-proxy-listen=localhost:1056
tailscale --socket SOCKET set --exit-node=HOME-NODE
curl --proxy http://localhost:1056 https://checkip.amazonaws.com   # prints the home address
```

`rsrc` honours `HTTPS_PROXY`, and its YouTube channel passes the proxy variables on to yt-dlp. A small wrapper earlier on `PATH` sets them only for the channels that need them:

```sh
#!/bin/sh
case "$1" in youtube|x|reddit) export HTTPS_PROXY=http://localhost:1056 HTTP_PROXY=http://localhost:1056 ;; esac
exec /path/to/the/real/rsrc "$@"
```

Results through a home exit node on 2026-11-27:

| Source | Through home |
|---|---|
| YouTube video details and transcripts | Works |
| X search and timelines | Depends on the session. A session first used from the cloud address was refused with 401 from home too, so import fresh cookies after the route is in place |
| Reddit | Refused: from a home address Reddit answers non-browser requests with a "Prove your humanity" page. Only a real browser (Ego Lite, or a browser driven on the machine) gets through |

Keep sites where your own account matters, such as LinkedIn, off a shared home address unless you mean to put them there.

A hosted service that fetches for you is the other way past the blocks: Supadata for YouTube transcripts, or Filmot for searching what was said inside videos.
