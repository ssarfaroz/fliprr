# Architecture

A map for contributors: what runs where, and why it's built that way.

```mermaid
flowchart TB
    subgraph listener["listener thread"]
        src["MicrophoneSource<br/>(or FileSource)"] --> res["Resampler → 16 kHz,<br/>512-sample frames"]
        res --> vad["Silero VAD<br/>(streamed, state carried)"]
        vad --> seg["Segmenter<br/>pre-roll · hysteresis · end silence"]
    end
    seg -- "Utterance (thread-safe hand-off)" --> stt
    subgraph loop["asyncio event loop"]
        stt["Assistant._stt_loop<br/>transcribe in a worker thread"] --> conv["Assistant.on_transcript<br/>echo · wake · intents · windows"]
        conv --> code["ClaudeSession 'code'<br/>(one task owns its SDK client)"]
        conv --> chat["ClaudeSession 'chat'"]
        code -- "can_use_tool" --> conv
        code -- "text deltas" --> sp
        chat -- "text deltas" --> sp
        conv --> sp["Speaker<br/>synthesis task + playback task"]
    end
    sp --> player["AudioPlayer<br/>(blocking, in a worker thread)"]
```

## Input: from sound to a phrase

- **`audio/sources.py`** opens the microphone at 16 kHz if the device can,
  otherwise at its native rate, and resamples (`audio/resample.py`:
  windowed-sinc low-pass + linear interpolation, streaming). `FileSource`
  feeds WAV files instead, for tests and `fliprr simulate`.
- **`audio/vad.py`** runs the Silero VAD model that ships with
  faster-whisper, one 32 ms frame at a time with its LSTM state carried
  over (≈0.4 % CPU). `EnergyVAD` is a dependency-free fallback.
- **`audio/segmenter.py`** turns per-frame speech probabilities into
  utterances: a speech start needs a couple of frames above the threshold,
  the end needs ~0.9 s below a lower threshold (hysteresis), a pre-roll
  keeps the first syllable, and a maximum length bounds latency.
- **`audio/listener.py`** is the thread that ties these together. It also
  keeps the last seconds of audio (for barge-in probes) and reports
  "pure digital silence" — what a blocked microphone delivers.

## Recognition and "is this for me?"

- **`stt/whisper_local.py`** runs faster-whisper. An `initial_prompt` that
  names "Клод (Claude)" and "Клод Код (Claude Code)" makes Whisper spell the
  names right far more often than `hotwords` did (measured).
  `stt/base.py` drops Whisper's classic hallucinations on noise and the
  prompt leaking back as a transcript.
- **`wake.py`** decides whether a transcript is addressed to the assistant.
  Matching is phonetic: Cyrillic and Latin spellings map to sound classes,
  so "Клод", "Клот", "Claude", "Cloud", "Клауд" all become `KLAT`, and
  "код/кот/code" become `KAT`. It also accepts the misrecognitions seen in
  practice ("Код-код", "Клод, Клод", "Claudecode"). Filler words ("hey",
  "слушай") don't count towards the "first N words" rule.
- **`intents.py`** recognizes fliprr's own short commands (stop, repeat,
  new session, project, chats, sleep…) and yes/no answers. Only short,
  unambiguous phrases count: "cancel the last commit" is a task for Claude
  Code, while "cancel" alone stops the current one.

## The conversation (`assistant.py`)

`Assistant.on_transcript` is the heart. Per utterance it decides:

1. **Noise or echo?** Hallucinations are dropped. If the utterance *began*
   while we were speaking (or within the 0.35 s echo tail), it only counts
   when it starts with the wake word and doesn't sound like our own words,
   or when it contains "…Claude, stop…" (barge-in). A quick "yes"/"no" to a
   pending question is accepted too — unless that word was just spoken by us.
2. **Paused?** Only "wake up" works.
3. **A permission question pending?** The utterance is parsed as yes / no /
   always; Claude Code is waiting inside `can_use_tool`.
4. **Wake word?** "Claude!" alone opens a short listening window; otherwise
   the request is dispatched: a local intent, or a message to an agent.
5. **No wake word**, but inside the listening window or the follow-up window
   (a few seconds after an answer finished) → it goes to the same agent.

While audio plays, `_stt_loop` also probes the last 3.5 s every 2 s for
"Claude, stop", because a continuous answer keeps the segmenter busy.

The assistant is also the **sink** for agent events: it prints text as it
streams, cuts it into sentences for speech (`speakable.SpeechChunker`),
enforces a per-answer speech budget, and opens the follow-up window once the
answer has been spoken.

## Claude (`agents/`)

- **`agents/session.py` · `ClaudeSession`** wraps one `ClaudeSDKClient`
  (the Agent SDK runs the bundled Claude Code CLI). The SDK requires the
  client to be connected and used from a single task, so each session has a
  worker task with a queue: prompts, restarts (new session, other folder,
  resume) and warm-up are processed in order; `interrupt()` and permission
  mode changes are control messages that are safe from other tasks.
- Text arrives as streamed deltas (`include_partial_messages`); a full
  `TextBlock` is only used if no deltas came, so nothing is spoken twice.
  Sub-agent output is not spoken.
- **Claude Code mode** uses the `claude_code` system-prompt preset plus a
  voice appendix (`agents/prompts.py`): expect recognition errors, short
  spoken updates, a 1–3 sentence summary, ask with a question, write Bash
  descriptions in the user's language (they are read aloud).
  `AskUserQuestion` is disabled so Claude asks in plain text instead.
- **Permissions by voice:** `can_use_tool` → `agents/permissions.py` turns
  the request into a short question ("Edit notes.txt?") → `Assistant.confirm`
  speaks it and waits. "Don't ask again" applies Claude Code's own suggested
  permission update, scoped to the session.
- **Chat mode** has its own system prompt, only `WebSearch`/`WebFetch`, and
  `dontAsk`. Named chats map to resumable session ids (`agents/chats.py`).
  A conversation that can't be resumed any more is replaced by a fresh one.

## Output (`tts/`)

- **`tts/engines.py`**: edge-tts (MP3 decoded with PyAV), Piper (offline,
  voices downloaded on first use), and the OS voice (`say`, SAPI via
  PowerShell, espeak-ng) — all return `(audio, sample_rate)`.
- **`tts/speaker.py`**: a queue with a synthesis task (one sentence ahead)
  and a playback task. `stop()` bumps a generation counter, so everything
  queued is dropped and the current clip stops within ~25 ms. A failing
  engine is skipped for 60 s. The speaker remembers what it said and when,
  which is what echo detection uses.

## Around it

- **`setup_wizard.py`** — `fliprr setup`: language, project folder, model
  download, login, audio check, test phrase, autostart. It edits an existing
  settings file in place (`set_value`) instead of overwriting it.
- **`autostart.py`** — HKCU `Run` key on Windows, a systemd user service on
  Linux, a login item on macOS; **`fliprr service`** restarts `fliprr run`
  when it exits with an error (e.g. no microphone yet).
- **`instance.py`** — a lock file, so autostart plus a manual start don't
  produce two voices.
- **`doctor.py`** — static checks plus a live microphone and voice test.
- **`ui.py`** — console output, also written to `fliprr.log`.

## Testing

No test needs a microphone, speakers, network or a Claude account:

- `tests/conftest.py` — `Harness` builds a real `Assistant` and `Speaker`
  with a fake TTS engine, a `NullPlayer`, echo agents and an injectable clock.
- `tests/test_session.py` — `ClaudeSession` against a fake SDK client and
  real SDK message types.
- `tests/test_devices.py` — microphone and player code against a fake
  `sounddevice`.
- `fliprr simulate` — the whole thing end to end on WAV files, optionally
  with real Claude Code (`--agents claude`) and real speech synthesis (`--tts`).
