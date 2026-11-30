"""`fliprr doctor`: check every piece, listen and speak once, say what to fix.

Its output is what to paste into a bug report.
"""

from __future__ import annotations

import os
import sys
import time
from collections.abc import Callable
from pathlib import Path

import numpy as np

from fliprr import __version__, claude_cli
from fliprr.config import Config
from fliprr.ui import Console


def run_doctor(
    cfg: Config,
    ui: Console,
    config_path: Path | None,
    *,
    live: bool | None = None,
    ask: Callable[[str], str] = input,
) -> int:
    ru = cfg.language == "ru"

    def L(ru_text: str, en_text: str) -> str:  # noqa: N802
        return ru_text if ru else en_text

    if live is None:
        live = bool(sys.stdin and sys.stdin.isatty())
    problems = 0

    def ok(msg: str) -> None:
        ui.info(f"✔ {msg}")

    def bad(msg: str, fix: str = "") -> None:
        nonlocal problems
        problems += 1
        ui.error(msg + (f"\n    → {fix}" if fix else ""))

    ui.state(f"fliprr {__version__} · Python {sys.version.split()[0]} · {sys.platform}")
    ui.info(f"  {L('настройки', 'config')}: {config_path or L('по умолчанию (fliprr setup создаст файл)', 'defaults (fliprr setup creates a file)')}")
    ui.info(f"  {L('данные', 'data')}:     {cfg.data_path}")

    # Is it running? Will it start by itself?
    from fliprr import autostart, instance
    from fliprr.setup_wizard import lock_path

    running = instance.is_running(lock_path(cfg.data_path))
    ui.info(("  " + L("сейчас запущен", "running now") + ": ") + (L("да", "yes") if running else L("нет", "no")))
    try:
        enabled = autostart.is_enabled()
        ui.info(("  " + L("автозапуск", "autostart") + ": ") + (L("включён", "on") if enabled else L("выключен (fliprr autostart on)", "off (fliprr autostart on)")))
    except Exception as e:  # noqa: BLE001
        ui.info(f"  autostart: ? ({e})")

    project = cfg.project_dir()
    if project.is_dir():
        ok(L(f"Папка проекта: {project}", f"Project folder: {project}"))
    else:
        bad(L(f"Нет папки проекта: {project}", f"Project folder does not exist: {project}"),
            L("fliprr setup", "fliprr setup"))

    # Audio devices
    have_mic = have_speakers = False
    try:
        from fliprr.audio.devices import import_sounddevice

        sd = import_sounddevice()
        try:
            ok(L("Микрофон: ", "Microphone: ") + sd.query_devices(kind="input")["name"])
            have_mic = True
        except Exception as e:  # noqa: BLE001
            bad(L(f"Микрофон не найден ({e})", f"No microphone found ({e})"), "fliprr devices")
        try:
            ok(L("Колонки: ", "Speakers: ") + sd.query_devices(kind="output")["name"])
            have_speakers = True
        except Exception as e:  # noqa: BLE001
            bad(L(f"Колонки не найдены ({e})", f"No speakers found ({e})"), "fliprr devices")
    except Exception as e:  # noqa: BLE001
        bad(str(e))

    # Speech detector and recognition
    try:
        from fliprr.audio.vad import SileroVAD

        SileroVAD()
        ok(L("Детектор речи (Silero VAD)", "Speech detector (Silero VAD)"))
    except Exception as e:  # noqa: BLE001
        bad(f"Silero VAD: {e}", "pip install faster-whisper onnxruntime")
    if cfg.stt.engine == "whisper":
        try:
            from faster_whisper.utils import download_model

            try:
                download_model(cfg.stt.model, local_files_only=True, cache_dir=cfg.stt.download_root or None)
                ok(L(f"Распознавание речи: faster-whisper «{cfg.stt.model}»",
                     f"Speech recognition: faster-whisper “{cfg.stt.model}”"))
            except Exception:  # noqa: BLE001
                ui.warn(L(f"Модель «{cfg.stt.model}» ещё не скачана (скачается при запуске)",
                          f"Model “{cfg.stt.model}” not downloaded yet (downloads on first start)"))
        except ImportError:
            bad("faster-whisper is not installed", "pip install faster-whisper")
    elif os.environ.get(cfg.stt.api_key_env):
        ok(f"Speech recognition via {cfg.stt.api_base}")
    else:
        bad(f"{cfg.stt.api_key_env} is not set", f"set the {cfg.stt.api_key_env} environment variable")

    from fliprr.tts import make_engines

    engines = make_engines(cfg.tts, cfg.data_path, lambda m: bad(m))
    if engines:
        ok(L("Голос: ", "Voice: ") + ", ".join(e.name for e in engines))

    # Claude Code and login
    cli = claude_cli.find_cli(cfg)
    if not cli:
        bad("Claude Code CLI not found", "pip install claude-agent-sdk")
    else:
        try:
            ok(f"Claude Code {claude_cli.version(cli)}")
        except Exception as e:  # noqa: BLE001
            bad(f"Claude Code CLI failed to run: {e}")
        status = claude_cli.auth_status(cli)
        if status is None:
            ui.warn(L("Не удалось проверить вход в Claude", "Couldn't check the Claude login"))
        elif status.get("loggedIn"):
            ok(L("Вход в Claude выполнен", "Logged in to Claude"))
        else:
            bad(L("Не выполнен вход в Claude", "Not logged in to Claude"), "fliprr login")

    # Live checks: actually listen and actually speak
    if live and have_mic:
        problems += _mic_test(cfg, ui, ok, bad, L)
    if live and have_speakers and engines:
        try:
            from fliprr.setup_wizard import speak_once

            speak_once(cfg, ui, L("Проверка голоса. Раз, два, три.", "Voice check. One, two, three."))
            answer = ask(L("Ты услышал фразу из колонок? [Д/н] ", "Did you hear a phrase from the speakers? [Y/n] "))
            if answer.strip().lower()[:1] in ("н", "n"):
                bad(L("Голос не слышно", "The voice can't be heard"),
                    L("проверь громкость и колонки по умолчанию; или [tts] engine = \"system\"",
                      "check the volume and the default output device; or [tts] engine = \"system\""))
            else:
                ok(L("Голос слышно", "The voice works"))
        except Exception as e:  # noqa: BLE001
            bad(L(f"Голос: {e}", f"Voice: {e}"))

    # The end of the log: what happened last time it ran
    log = cfg.data_path / "fliprr.log"
    if log.is_file():
        lines = log.read_text(encoding="utf-8", errors="replace").splitlines()[-12:]
        ui.info(L(f"Последние строки журнала ({log}):", f"Last lines of the log ({log}):"))
        for line in lines:
            ui.info("  │ " + line[:200])

    if problems:
        ui.warn(L(f"Найдено проблем: {problems}", f"{problems} problem(s) found"))
        return 1
    ok(L("Всё в порядке", "All good"))
    return 0


def _mic_test(cfg: Config, ui: Console, ok, bad, L, seconds: float = 5.0) -> int:  # noqa: ANN001, N803
    """Record a few seconds, then show level, transcript and whether «Claude» was heard."""
    from fliprr.audio.segmenter import Segmenter
    from fliprr.audio.sources import MicrophoneSource
    from fliprr.audio.vad import FRAME, make_vad
    from fliprr.stt import make_transcriber
    from fliprr.wake import WakeMatcher

    try:
        transcriber = make_transcriber(cfg.stt, ui.warn)
        source = MicrophoneSource(cfg.audio.input_device, cfg.audio.input_gain)
    except Exception as e:  # noqa: BLE001
        bad(L(f"Тест микрофона не запустился: {e}", f"Microphone test failed to start: {e}"))
        return 0
    ui.state(L(f"Тест микрофона: скажи «Клод, привет» — слушаю {seconds:.0f} секунд…",
               f"Microphone test: say “Claude, hello” — listening for {seconds:.0f} seconds…"))
    frames: list[np.ndarray] = []
    end = time.monotonic() + seconds
    for frame in source.frames():
        frames.append(frame)
        if time.monotonic() >= end:
            source.close()
    audio = np.concatenate(frames) if frames else np.zeros(0, np.float32)
    if not np.any(audio):
        bad(L("Микрофон передаёт полную тишину", "The microphone sends pure silence"),
            L("Windows: Параметры → Конфиденциальность и защита → Микрофон → разрешить классическим приложениям; "
              "macOS: Конфиденциальность → Микрофон → Терминал; проверь кнопку отключения микрофона",
              "Windows: Settings → Privacy & security → Microphone → let desktop apps access it; "
              "macOS: Privacy & Security → Microphone → Terminal; check the mute switch"))
        return 0
    peak = float(np.max(np.abs(audio)))
    peak_db = 20 * np.log10(peak + 1e-9)
    if peak < 0.02:
        bad(L(f"Очень тихо (пик {peak_db:.0f} dBFS)", f"Very quiet (peak {peak_db:.0f} dBFS)"),
            L("подними громкость микрофона в системе или [audio] input_gain = 3.0",
              "raise the microphone level in the OS or set [audio] input_gain = 3.0"))
    else:
        ok(L(f"Уровень микрофона в норме (пик {peak_db:.0f} dBFS)", f"Microphone level OK (peak {peak_db:.0f} dBFS)"))

    vad = make_vad(cfg.audio.vad)
    seg = Segmenter(threshold=cfg.audio.vad_threshold, end_silence_ms=cfg.audio.end_silence_ms)
    utterances = []
    for i in range(0, len(audio) - FRAME + 1, FRAME):
        u = seg.push(audio[i:i + FRAME], vad(audio[i:i + FRAME]), i / 16000)
        if u is not None:
            utterances.append(u)
    if (u := seg.flush(len(audio) / 16000)) is not None:
        utterances.append(u)
    if not utterances:
        bad(L("Речь не обнаружена", "No speech detected"),
            L("говори громче или ближе; или уменьши [audio] vad_threshold до 0.35",
              "speak louder or closer; or lower [audio] vad_threshold to 0.35"))
        return 0
    wake = WakeMatcher(cfg.wake.max_prefix_words, cfg.wake.default_target,
                       cfg.wake.extra_claude_words, cfg.wake.extra_code_words)
    heard_name = False
    for u in utterances:
        text = transcriber.transcribe(u.audio).text
        match = wake.match(text)
        heard_name = heard_name or match is not None
        ui.info(L(f"  услышано: «{text}»", f"  heard: “{text}”") + (f"  → {match.target}" if match else ""))
    if heard_name:
        ok(L("Имя «Клод» распознаётся", "The name “Claude” is recognized"))
    else:
        bad(L("Имя «Клод» не распознано", "The name “Claude” was not recognized"),
            L("скажи чётче; если распознаётся иначе — добавь это слово в [wake] extra_claude_words",
              "say it clearly; if it is transcribed differently, add that word to [wake] extra_claude_words"))
    return 0
