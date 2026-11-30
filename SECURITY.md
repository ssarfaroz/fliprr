# Security

## Reporting a vulnerability

Please **don't** open a public issue for security problems. Report them
privately through GitHub: the repository's **Security** tab → **Report a
vulnerability**. You'll get an answer as soon as possible, and credit in the
release notes if you want it.

## What fliprr can do — and what that means

fliprr gives voice access to Claude Code, which can read and change files
and run commands in your project folder. Please understand the model:

- **Anyone the microphone can hear can talk to it.** The wake word is a
  convenience, not authentication. People in the room, a video, or a TV
  saying "Claude Code, …" can issue requests.
- **Permission prompts are the safety net.** By default Claude Code asks
  before running commands and editing files, and fliprr reads the question
  aloud and waits for "yes". A spoken "yes" from someone else counts too,
  so keep an ear on what is being asked.
- **Don't use `permission_mode = "bypassPermissions"`** with a microphone
  that others can reach. `acceptEdits` ("Claude Code, accept edits") skips
  the questions for file edits only; commands are still confirmed.
- **Say "Claude, sleep"** to make fliprr ignore everything except
  "Claude, wake up" — e.g. during calls or when guests are around.
- Claude Code's own settings still apply: permission rules in
  `.claude/settings.json`, sandboxing, hooks.

## Where your data goes

- **Audio** is recognized on your computer by default (faster-whisper) and
  is not stored. With `[stt] engine = "openai"` every phrase the
  microphone picks up is sent to that API (Groq by default).
- **Requests addressed to Claude** are sent to Anthropic through Claude
  Code, exactly like typing them into Claude Code.
- **Answers** are converted to speech by Microsoft's online voices with the
  default `edge` engine; use `piper` or `system` to keep that local.
- **The log** (`fliprr.log` in the data folder) contains what was heard and
  said; it stays on your computer. Remove private details before attaching
  it to an issue.
