# Roadmap

Ideas where help is welcome. Comment on an issue (or open one) before you
start on something big, so we can agree on the approach.

## 🟢 Good first issues

- **More languages for fliprr's own phrases.** Add a table to
  `fliprr/i18n.py` and voice-command phrases to `fliprr/intents.py`
  (German, Spanish, Ukrainian, …). Tests: `tests/test_intents.py`.
- **More voice commands**, e.g. "Claude Code, switch to Sonnet"
  (`ClaudeSDKClient.set_model`), "Claude, slower / faster" (speech rate),
  "Claude, louder". See `fliprr/intents.py` and `Assistant.handle_intent`.
- **Rename the assistant.** Let people use another wake name than "Claude"
  (`[wake] names = [...]`); generalize the phonetic matching in `fliprr/wake.py`.
- **Push-to-talk hotkey** as an optional alternative for noisy rooms.
- **`fliprr say --voice`** to preview voices; a `voices` command listing them.

## 🟡 Bigger features

- **Low-CPU wake word.** Today every phrase is transcribed by Whisper. A
  small keyword spotter (openWakeWord, Porcupine, Vosk grammar) in front
  of Whisper would cut CPU use with a TV on.
- **Tray / menu-bar icon** with status (listening, working, sleeping) and
  pause/quit, instead of a console window.
- **Better far-field audio:** automatic gain, noise suppression
  (RNNoise), per-room calibration in `fliprr setup`.
- **Packaging:** `pipx install fliprr`, PyPI releases, a Windows installer,
  a Homebrew formula.
- **Spoken summaries of long work:** a short spoken digest when Claude Code
  finishes a long multi-step task, and a "what did you do?" command.
- **Home Assistant / MQTT bridge** to show fliprr's state and trigger it.

## 🔴 Research

- **Acoustic echo cancellation** (WebRTC AEC / SpeexDSP) so barge-in works
  with loud speakers and no headset.
- **Speaker verification:** answer only to the owner's voice.
- **Wake-word accuracy benchmark** on real recordings from different
  rooms, microphones and accents.
