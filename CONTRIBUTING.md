# Contributing to fliprr

Thanks for looking! fliprr is young, and there is a lot of fun work at the
intersection of audio, speech recognition and agent UX. Every contribution
counts — a bug report from your room and your accent is as valuable as code.

## Ways to help

- **Try it and tell us how it went.** Which microphone, how far away, which
  language and accent, what was misheard. Open an issue with the output of
  `fliprr doctor`.
- **Pick an issue** labelled
  [`good first issue`](https://github.com/ssarfaroz/fliprr/labels/good%20first%20issue)
  or something from the [roadmap](ROADMAP.md).
- **Add a language** for fliprr's own phrases (`fliprr/i18n.py`) and its
  voice commands (`fliprr/intents.py`).
- **Teach the wake word your accent**: if Whisper spells "Claude" in a way
  fliprr misses, add it to `tests/test_wake.py` and make it pass.

## Development setup

```bash
git clone https://github.com/ssarfaroz/fliprr
cd fliprr
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
pytest                           # ~160 tests, a few seconds, no microphone needed
ruff check .
```

On Linux install PortAudio first: `sudo apt install libportaudio2`.

## Working without a microphone

You don't need to talk to your computer all day to work on fliprr:

| Command | What it's for |
|---|---|
| `fliprr transcribe phrase.wav` | what Whisper hears, and whether it's addressed to the assistant |
| `fliprr simulate a.wav b.wav` | the whole assistant on audio files; Claude is replaced by an echo |
| `fliprr simulate --agents claude --project DIR a.wav yes.wav` | the same with real Claude Code (uses your Claude account) |
| `fliprr simulate --tts …` | also synthesize speech, so timing (echo, follow-ups) is realistic |
| `fliprr --keyboard` | the real assistant, plus typed requests |

`simulate` feeds the next file only when the assistant is idle or waiting
for a "yes/no", like a patient human. Test phrases are easy to make with
Piper (`pip install -e ".[piper]"`):

```python
import wave, numpy as np
from piper import PiperVoice
from piper.download_voices import download_voice
from pathlib import Path

download_voice("en_US-lessac-medium", Path("."))
voice = PiperVoice.load("en_US-lessac-medium.onnx")
chunks = list(voice.synthesize("Claude Code, show me the git status."))
audio = np.concatenate([c.audio_float_array for c in chunks])
with wave.open("status.wav", "wb") as f:
    f.setnchannels(1); f.setsampwidth(2); f.setframerate(chunks[0].sample_rate)
    f.writeframes((audio * 32767).astype("<i2").tobytes())
```

## How the code is organized

See [docs/architecture.md](docs/architecture.md) for the full picture. In short:

| Module | Responsibility |
|---|---|
| `fliprr/audio/` | microphone, resampling, voice activity detection, cutting speech into phrases, playback, beeps |
| `fliprr/stt/` | speech-to-text: local faster-whisper or an OpenAI-compatible API |
| `fliprr/wake.py` | is a phrase addressed to "Claude" / "Claude Code"? (phonetic matching) |
| `fliprr/intents.py` | local voice commands: stop, repeat, new session, project, chats, yes/no |
| `fliprr/agents/` | Claude Code and Claude chat sessions on the Claude Agent SDK; permission prompts by voice |
| `fliprr/tts/` | voices (edge-tts, Piper, OS) and the interruptible speech queue |
| `fliprr/assistant.py` | the conversation: who is addressed, follow-ups, confirmations, barge-in, echo |
| `fliprr/setup_wizard.py`, `autostart.py`, `doctor.py` | one-time setup, start at login, diagnostics |

## Principles

- **Hands-free first.** Everything must work by voice; the screen is optional.
- **Safe by default.** Claude Code asks before running commands or editing
  files, and the user answers by voice. Don't add anything that silently
  widens permissions.
- **Local first.** Speech is recognized on the user's computer unless they
  choose an API.
- **Fail loudly.** If something doesn't work, say so by voice, on screen, in
  the log and in `fliprr doctor`. A silent assistant is the worst bug.
- **Real Claude Code.** We drive the actual Claude Code through the Agent
  SDK instead of reimplementing an agent.

## Tests

- Tests must not need a microphone, speakers, network or a Claude account.
  Use the fakes in `tests/conftest.py` (`Harness`, `FakeEngine`, echo agents)
  and the fake sound devices in `tests/test_devices.py`.
- Use the injected clock (`Harness.clock`) instead of sleeping.
- Every bug fix gets a test that fails without the fix.
- CI runs the tests and both installers on Linux and Windows for every push
  and pull request. macOS has its own workflow, started by hand
  (Actions → macOS → Run workflow), because GitHub's Mac runners are often
  busy and a job that never gets a machine would fail the whole check.

## Pull requests

- One topic per PR. Describe what you changed and how you tested it
  (OS, microphone, language) — the PR template asks for it.
- Keep CI green (`pytest` and `ruff check .`).
- Small, focused commits with messages in the imperative mood
  ("Add German phrases", not "Added German phrases").

By contributing you agree that your contributions are licensed under the
[MIT License](LICENSE), and to follow our [Code of Conduct](CODE_OF_CONDUCT.md).
