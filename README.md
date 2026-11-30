<div align="center">

<img src="docs/social-preview.png" alt="fliprr — talk to Claude Code from across the room" width="820">

Hands-free voice control for [Claude Code](https://www.claude.com/product/claude-code) and Claude.<br>
Say *“Claude Code, run the tests and fix what fails”* — no button, no keyboard — and hear what it did.

[![CI](https://github.com/ssarfaroz/fliprr/actions/workflows/ci.yml/badge.svg)](https://github.com/ssarfaroz/fliprr/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
![Python 3.10–3.13](https://img.shields.io/badge/python-3.10%E2%80%933.13-blue)
![Windows · macOS · Linux](https://img.shields.io/badge/platforms-Windows%20%C2%B7%20macOS%20%C2%B7%20Linux-lightgrey)
[![PRs welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](CONTRIBUTING.md)

[Русский](README.ru.md) · [Quick start](#quick-start) · [What you can say](#what-you-can-say) · [How it works](#how-it-works) · [Contributing](CONTRIBUTING.md)

</div>

---

## A real session

Everything below actually happened: speech went through fliprr's microphone
pipeline (recorded phrases instead of a live mic) to the real Claude Code.
Timestamps and paths are removed and the last answer is trimmed; 🔊 marks
what fliprr said out loud.

```text
🎙  I think we should order pizza tonight.                      (not addressed — ignored)
🎙  Claude Code, create a file called notes.txt with a shopping list, milk, red and coffee.
▶  Claude Code: create a file called notes.txt with a shopping list, milk, red and coffee.
     ⚙ Write notes.txt
🔊 Create notes.txt?
🎙  Yes, go ahead.
🔊 I created notes.txt with a shopping list of milk, bread and coffee. I heard "red" and
   assumed you meant bread, so tell me if it should be something else.
🎙  Now add eggs to the list.                                   (follow-up, no wake word)
     ⚙ Edit notes.txt
🔊 Edit notes.txt?
🎙  Yes, and don't ask again.
🔊 I added eggs, so the list now has milk, bread, coffee and eggs.
🎙  Claude, how far is the Moon from the Earth?
🔊 The Moon is about 384,400 kilometers from Earth on average, which is roughly 239,000 miles.
```

## Why

Claude Code is great at long tasks — so you walk away. Then you want to know
how it's going, approve a command, or ask for one more change, and you have
to go back to the keyboard. fliprr lets you just say it, from the kitchen,
the couch or the other side of the room.

## Features

- 🎙 **No buttons.** The computer listens; a phrase that starts with
  “Claude” or “Claude Code” (also «Клод», «Клод Код») is for it, everything
  else is ignored.
- 🛠 **The real Claude Code**, driven through the
  [Claude Agent SDK](https://code.claude.com/docs/en/agent-sdk/overview): the same tools,
  settings, `CLAUDE.md` and login as in your terminal.
- ✅ **Approve by voice.** Before commands and file edits Claude Code asks —
  fliprr reads the question aloud and waits for “yes”, “no” or “yes, and don't ask again”.
- 💬 **Plain Claude** for everything else, with web search: “Claude, …”.
- 🔁 **Follow-ups** without the wake word for a few seconds after an answer.
- ✋ **Interrupt** any time: “Claude, stop”, “Claude, be quiet”, “Claude, stop, do it differently”.
- 🔒 **Local speech recognition** ([faster-whisper](https://github.com/SYSTRAN/faster-whisper) +
  [Silero VAD](https://github.com/snakers4/silero-vad)): audio never leaves your computer.
- 🗣 **Natural voices**, streamed sentence by sentence while Claude is still writing; code
  blocks and tables are summarized (“the code is on the screen”), never read out.
- 🌍 **English and Russian** out of the box; more languages are easy to add.
- 🚀 **One command to install**, starts at login, restarts itself, and `fliprr doctor`
  tells you what's wrong when something is.

## Quick start

You need **Python 3.10+**, a microphone and speakers, and a Claude account.
Claude Code itself comes bundled with the SDK — if you already use Claude
Code on this computer, you're logged in.

**Windows** (PowerShell):

```powershell
git clone https://github.com/ssarfaroz/fliprr; cd fliprr; powershell -ExecutionPolicy Bypass -File scripts\install.ps1
```

**macOS / Linux** (on Linux first `sudo apt install libportaudio2`):

```bash
git clone https://github.com/ssarfaroz/fliprr && cd fliprr && ./scripts/install.sh
```

The installer sets everything up and asks a couple of questions: your language,
the project folder for Claude Code, whether to log in to Claude if you aren't
yet, and whether to start fliprr at login. It downloads the speech model
(~500 MB, once), checks your microphone and speakers, and says a test phrase.

**That's it — nothing to start afterwards.** fliprr starts by itself when you
log in. On Windows it lives in a minimized “fliprr” console window that shows
what it heard and what Claude answered; you can also type requests there.

No Python on Windows? `winget install -e --id Python.Python.3.12`, then reopen PowerShell.

**Updating:** close the fliprr window (Linux: `systemctl --user stop fliprr`),
then in the `fliprr` folder run `git pull` and the installer again. Your
settings are kept (press Enter to keep each answer), and setup offers to start
the new version.

## What you can say

| Say | What happens |
|---|---|
| “Claude Code, run the tests and fix what fails” | a task for Claude Code in your project |
| “Claude, what's 17 percent of 2300?” | an answer from Claude, read aloud |
| “Hey, Claude Code, …” | the name doesn't have to be the first word |
| “Claude Code!” … *beep* … “show the git status” | call first, then say the task |
| *(right after an answer)* “now commit it” | a follow-up, no wake word needed |
| “yes” · “no” · “yes, and don't ask again” | answer a permission question |
| “Claude, stop” · “Claude, stop, use pytest instead” | interrupt — and redirect whoever was working |
| “Claude, be quiet” | stop talking, keep working |
| “Claude, repeat” | repeat the last answer |
| “Claude Code, new session” · “continue last session” | start over / resume in this folder |
| “Claude Code, project blog” | switch between projects from your settings |
| “Claude, open chat recipes, how do I make borscht?” | named chats you can come back to |
| “Claude Code, accept edits” · “ask permission” | edit files without asking / ask again |
| “Claude, sleep” … “Claude, wake up” | ignore everything until woken up |
| “Claude, status” · “Claude, help” | what it's doing / what it can do |

**Beeps:** two rising tones — listening; a short one — got it; two falling —
done, you can follow up; three short — waiting for “yes” or “no”.

## How it works

```mermaid
flowchart LR
    mic["🎤 microphone"] --> vad["Silero VAD<br/>cuts speech into phrases"]
    vad --> stt["faster-whisper<br/>local speech-to-text"]
    stt --> wake{"starts with<br/>Claude …?"}
    wake -- "Claude Code, …" --> code["Claude Code<br/>(Claude Agent SDK)"]
    wake -- "Claude, …" --> chat["Claude chat"]
    wake -- "no" --> ignore["ignored"]
    code -- "permission?" --> ask["🔊 asks by voice"]
    ask --> mic
    code --> tts["🔊 speech, sentence by sentence"]
    chat --> tts
```

A few details that make it pleasant in a real room:

- **Phonetic wake word.** Whisper writes “Claude Code” as “Cloud Code”,
  “Клод-код”, “Код-код”… fliprr matches the *sound*, and a prompt hint makes
  Whisper spell the names right most of the time.
- **It doesn't talk to itself.** The microphone hears the speakers, so while
  fliprr speaks only a phrase *starting* with “Claude” counts; echoes of its
  own words are recognized and dropped, and so are Whisper's classic
  hallucinations on silence.
- **Built for listening.** Claude is told its words are spoken: short
  updates between steps, a 1–3 sentence summary at the end, and a question
  when it needs a decision. Recognition errors are expected and handled.
- **Fails loudly.** No microphone signal, no login, no voice — fliprr says
  so, writes it to the log, and `fliprr doctor` shows how to fix it.

More in [docs/architecture.md](docs/architecture.md).

## Configuration

`fliprr setup` writes a commented settings file (Windows:
`%APPDATA%\fliprr\config.toml`, macOS: `~/Library/Application Support/fliprr/config.toml`,
Linux: `~/.config/fliprr/config.toml`). The most useful knobs:

```toml
[claude_code]
cwd = "~/code/myapp"               # where Claude Code works
permission_mode = "default"        # ask by voice; "acceptEdits" = edits without asking
[claude_code.projects]             # "Claude Code, project blog"
blog = "~/code/blog"

[stt]
model = "small"                    # base (fast) · small · medium · large-v3-turbo (GPU)

[tts]
engine = "edge"                    # edge (natural, online) · piper (offline) · system
voice = "en-US-AvaNeural"

[wake]
followup_s = 8                     # 0 turns follow-ups off
```

| Speech model | Quality | Speed on a typical laptop CPU |
|---|---|---|
| `base` | OK for English | very fast |
| `small` *(default)* | good | ~0.5–1 s per phrase |
| `medium` | very good | ~2–3 s per phrase |
| `large-v3-turbo` | best | for NVIDIA GPUs (`device = "cuda"`) |

On a slow computer, recognition can run on Groq's API instead
(`[stt] engine = "openai"` + `GROQ_API_KEY`) — but then every phrase the
microphone picks up is sent there.

## Commands

| Command | What it does |
|---|---|
| `fliprr` | start listening (the installer sets this up to run at login) |
| `fliprr setup` | change the language, project folder, autostart |
| `fliprr doctor` | check everything, including a live microphone and voice test |
| `fliprr test-mic` | watch levels and transcripts live, to tune from across the room |
| `fliprr autostart on` · `off` | start at login or not |
| `fliprr login` | log in to Claude |
| `fliprr simulate a.wav b.wav` | run the whole assistant on audio files (for development) |

On Windows run them from the fliprr folder as `.\fliprr.bat <command>`.

## Privacy and safety

- Audio is recognized locally and never stored. Only requests addressed to
  Claude are sent to Anthropic, exactly like typing them into Claude Code.
- The default `edge` voice sends answer text to Microsoft's speech service;
  `piper` keeps it on your computer.
- **Anyone the microphone hears can talk to it** — the wake word isn't a
  password. Keep Claude Code's permission prompts on (the default), don't
  use `bypassPermissions`, and say “Claude, sleep” when others are around.
  Details: [SECURITY.md](SECURITY.md).

## Troubleshooting

Run **`fliprr doctor`** first — it checks the microphone (and records a
few seconds), recognition, voices, Claude login and autostart, and prints
the end of the log.

- **It hears nothing** → the doctor says “the microphone sends pure silence”: on
  Windows allow desktop apps to use the microphone (Settings → Privacy &
  security → Microphone); on macOS allow Terminal.
- **It doesn't react to “Claude”** → `fliprr test-mic` shows what Whisper
  hears; add your spelling to `[wake] extra_claude_words`.
- **It hears you only up close** → raise the microphone level or set
  `[audio] input_gain = 2.0`. A USB conference speakerphone with echo
  cancellation (Jabra Speak, Anker PowerConf…) works best for a whole room.
- **Too much CPU** → `[stt] model = "base"`.

## Status

fliprr is **alpha**. The whole pipeline has been tested end to end with
recorded speech and the real Claude Code. The unit tests and both installers
run in CI on Linux and Windows for every change, and on macOS before releases.
What it needs most now is
real-world mileage: different rooms, microphones, accents and languages. [Tell us how it went](https://github.com/ssarfaroz/fliprr/issues/new/choose)!

## Contributing

Contributions are very welcome — see [CONTRIBUTING.md](CONTRIBUTING.md) and
the [roadmap](ROADMAP.md) (good first issues: new languages, new voice
commands, renaming the assistant, a tray icon…). You can develop without a
microphone: `fliprr simulate` runs the whole assistant on audio files.

## Acknowledgments

[Claude Agent SDK](https://github.com/anthropics/claude-agent-sdk-python) ·
[faster-whisper](https://github.com/SYSTRAN/faster-whisper) ·
[Silero VAD](https://github.com/snakers4/silero-vad) ·
[edge-tts](https://github.com/rany2/edge-tts) ·
[Piper](https://github.com/OHF-Voice/piper1-gpl) ·
[sounddevice](https://github.com/spatialaudio/python-sounddevice)

## License

[MIT](LICENSE). fliprr is an independent open-source project, not affiliated
with or endorsed by Anthropic. Claude and Claude Code are trademarks of Anthropic.
