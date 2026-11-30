# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project uses
[Semantic Versioning](https://semver.org/).

## [Unreleased]

## [0.1.0] — 2026-11-30

First public release.

### Added

- Always-listening voice front end for **Claude Code** ("Claude Code, …")
  and **Claude** chat ("Claude, …"), in English and Russian.
- English by default; Russian is one answer away in `fliprr setup`.
  Answers that mix languages switch voices sentence by sentence.
- Local speech recognition with faster-whisper and Silero VAD; optional
  OpenAI-compatible API (Groq) for slow computers.
- Phonetic wake-word matching that survives Whisper's misspellings of
  "Claude" / «Клод Код».
- Real Claude Code through the Claude Agent SDK: same tools, settings,
  `CLAUDE.md` and login; permission prompts answered by voice ("yes",
  "no", "yes, and don't ask again").
- Streaming, interruptible speech (edge-tts, Piper, OS voices) with
  Markdown/code cleanup; earcons; follow-ups without the wake word;
  barge-in ("Claude, stop"); echo suppression.
- Voice commands: stop, be quiet, repeat, new session, continue last
  session, switch project, named chats, accept edits, sleep / wake up,
  status, help.
- One-command installers, `fliprr setup` wizard, start at login
  (Windows, macOS, Linux) with automatic restarts, `fliprr doctor` with a
  live microphone and voice test, log file.
- `fliprr simulate` / `transcribe` for developing without a microphone.
