# CraftMods (Telegram bot @kero6767bot)

Builds a Minecraft modpack from Modrinth and sends the **real `.jar` files** to the
chat as documents, then explains how to put the same mods on an Aternos server.

The user picks a Minecraft version, a loader (Forge / Fabric / NeoForge) and a pack
style (tech, building, horror, cars, magic, adventure, optimization). The bot:

1. searches Modrinth for mods that support that exact version and loader and can run
   on a server (`server_side` required or optional),
2. takes the newest release (or beta) build of each project for that version,
3. pulls in every **required** dependency (Fabric API, Cloth Config, Zeta, ...),
4. downloads each jar, checks it against the sha1 Modrinth publishes, and confirms the
   jar carries loader metadata (`fabric.mod.json` or `META-INF/mods.toml`),
5. uploads the files with `sendDocument` (one message per jar, ~1.2 s apart), then sends
   the Aternos walkthrough.

Only free, Modrinth-hosted files are used. No Aternos automation: Aternos has no API
and forbids it, so the bot only prints the manual steps.

## Files

- `bot.py` - Telegram webhook server, conversation, uploads, Aternos text.
- `mcpack.py` - Modrinth search, version/dependency resolution, download and verification.
- `Dockerfile` - python:3.11-slim, no third-party packages.
- `test_local.py` - offline end-to-end test: real Modrinth calls, mock Telegram API.

## Running

Env: `BOT_TOKEN`, `WEBHOOK_SECRET` (also used as the webhook path), optional `WEBHOOK_URL`
(falls back to `RENDER_EXTERNAL_URL`), `PORT`, `DATA_DIR`. With no `WEBHOOK_URL` the bot
long-polls instead of serving a webhook.

    python3 bot.py

## The old video-edit bot

The working video-edit bot is preserved on the `video-edit-bot` branch
(commit 1928efa3e6967ffdeec7590920e29625e362335c). `edit.py` and `fetch_link.py` on
`main` are leftovers from it and are not used or copied into the image.
