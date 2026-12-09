# Deploy on Render (free web service, webhook mode)

Files that go in the repo: `Dockerfile`, `render.yaml`, `edit.py`, `bot.py`, `fonts/`.

## What Render needs
- Account: sign up with Google (the kaiclips87 account) or email. No card for the Free plan.
- Source: a **public Git repository URL**. Render clones it, builds the Dockerfile, and gives
  the service an `https://<name>.onrender.com` address. No Git account has to be linked for a
  public repo.
- Env vars: `BOT_TOKEN` (from the vault), `WEBHOOK_URL` (`https://<name>.onrender.com`),
  `WEBHOOK_SECRET` (generated), `OUT_H=1280`, `MAX_IN_MB=19`.

## First boot
`bot.py` sees `WEBHOOK_URL` and calls `setWebhook` with `https://<name>.onrender.com/<WEBHOOK_SECRET>`.
It answers Telegram with 200 immediately and renders in a worker thread, so Telegram never waits
on ffmpeg.

## Free plan, honestly
- 0.1 CPU / 512 MB RAM. A 30 s clip at 720x1280 takes about 14 s on 1 core here, so expect
  roughly 2-3 minutes on this instance. Longer clips risk running out of memory.
- Sleeps after 15 minutes with no inbound traffic, wakes in about a minute. The first message
  after a quiet spell waits for that wake-up.
- 750 instance hours per calendar month. A keep-alive ping every 10 minutes keeps it up
  (about 730 h/month) but leaves almost no headroom and Render says free instances are not for
  production.
- Ephemeral disk: a restart loses files for a job still rendering. State and queued jobs are
  written to disk, so a clean restart resumes queued work, but not a half-rendered file.
