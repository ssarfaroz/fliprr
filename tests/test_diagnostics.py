"""Settings editing, language choice, the log file, silent-mic warning and doctor."""

import types

import numpy as np
import pytest

from fliprr import setup_wizard
from fliprr.audio.listener import Listener
from fliprr.audio.segmenter import Segmenter
from fliprr.audio.vad import FRAME, EnergyVAD
from fliprr.config import Config, load_config, tomllib
from fliprr.config_template import render
from fliprr.ui import Console

# -- editing settings ----------------------------------------------------------------------

BASE = """\
language = "ru"            # язык фраз

[claude_code]
cwd = "/old"   # папка
speak = "all"
# [claude_code.projects]
# блог = "~/blog"

[claude_code.projects]
blog = "~/blog"

[stt]
model = "small"
"""


def test_set_value_keeps_comments_and_structure():
    text = setup_wizard.set_value(BASE, "claude_code", "cwd", '"/new"')
    assert 'cwd = "/new"   # папка' in text
    text = setup_wizard.set_value(text, None, "language", '"en"')
    assert text.startswith('language = "en"            # язык фраз')
    text = setup_wizard.set_value(text, "stt", "language", '"en"')  # missing key → added to its section
    text = setup_wizard.set_value(text, "tts", "voice", '"x"')  # missing section → appended
    data = tomllib.loads(text)
    assert data["claude_code"]["cwd"] == "/new" and data["claude_code"]["speak"] == "all"
    assert data["claude_code"]["projects"] == {"blog": "~/blog"}  # subsection untouched
    assert data["stt"] == {"model": "small", "language": "en"}
    assert data["tts"] == {"voice": "x"}


def test_write_settings_language_change(tmp_path):
    path = tmp_path / "config.toml"
    setup_wizard.write_settings(path, tmp_path, "ru")
    cfg = load_config(path)[0]
    assert cfg.language == "ru" and cfg.stt.language == "ru" and cfg.tts.voice.startswith("ru-RU")
    # user picks their own voice; re-running setup with the same language keeps it
    path.write_text(path.read_text(encoding="utf-8").replace("ru-RU-SvetlanaNeural", "ru-RU-DmitryNeural"),
                    encoding="utf-8")
    setup_wizard.write_settings(path, tmp_path, "ru", language_changed=False)
    assert load_config(path)[0].tts.voice == "ru-RU-DmitryNeural"
    # switching to English switches recognition and voice too
    setup_wizard.write_settings(path, tmp_path, "en", language_changed=True)
    cfg = load_config(path)[0]
    assert cfg.language == "en" and cfg.stt.language == "en" and cfg.tts.voice == "en-US-AvaNeural"


@pytest.mark.parametrize("lang", ["en", "ru", "de"])
def test_templates_are_valid_and_complete(tmp_path, lang):
    path = tmp_path / "c.toml"
    path.write_text(render(lang, "/proj"), encoding="utf-8")
    cfg, _, warnings = load_config(path)
    assert warnings == []
    assert cfg.language == lang and cfg.stt.language == lang
    assert cfg.claude_code.cwd == "/proj"
    defaults = Config()
    assert cfg.stt.model == defaults.stt.model and cfg.wake.followup_s == defaults.wake.followup_s
    assert ("# Настройки" in path.read_text(encoding="utf-8")) == (lang == "ru")


def test_parse_and_default_language(monkeypatch):
    assert setup_wizard.parse_language("", "ru") == "ru"
    assert setup_wizard.parse_language("English", "ru") == "en"
    assert setup_wizard.parse_language("русский", "en") == "ru"
    assert setup_wizard.parse_language("de", "en") == "de"
    assert setup_wizard.parse_language("klingon please", "en") is None
    for var in ("LC_ALL", "LC_MESSAGES"):  # these override LANG (set on some CI machines)
        monkeypatch.delenv(var, raising=False)
    monkeypatch.setenv("LANG", "ru_RU.UTF-8")
    assert setup_wizard.default_language() == "ru"
    monkeypatch.setenv("LANG", "en_US.UTF-8")
    assert setup_wizard.default_language() == "en"


# -- log file ------------------------------------------------------------------------------


def test_log_file_gets_plain_text_and_debug_lines(tmp_path):
    out = open(tmp_path / "out.txt", "w", encoding="utf-8")  # noqa: SIM115
    ui = Console(color=True, stream=out)
    ui.attach_log(tmp_path / "logs" / "fliprr.log")
    ui.error("всё сломалось")
    ui.debug("stt 0.5s")  # not on screen without -v, but in the log
    text = (tmp_path / "logs" / "fliprr.log").read_text(encoding="utf-8")
    assert "✖ всё сломалось" in text and "stt 0.5s" in text
    assert "\x1b[" not in text  # no colour codes in the file
    ui._log.close()
    out.close()


def test_log_rotation(tmp_path):
    log = tmp_path / "fliprr.log"
    log.write_text("x" * 100, encoding="utf-8")
    with open(tmp_path / "o", "w", encoding="utf-8") as out:
        Console(color=False, stream=out).attach_log(log, max_bytes=50)
    assert (tmp_path / "fliprr.log.1").read_text(encoding="utf-8") == "x" * 100


# -- silent microphone ---------------------------------------------------------------------


class Frames:
    def __init__(self, frames, live):
        self._frames, self.live = frames, live

    def frames(self):
        yield from self._frames

    def close(self):
        pass


@pytest.mark.parametrize("live", [True, False])
def test_listener_warns_once_about_pure_silence(live):
    calls = []
    zeros = [np.zeros(FRAME, np.float32)] * 400  # ~13 s of digital silence
    source = Frames(zeros, live)
    listener = Listener(source, EnergyVAD(), Segmenter(), lambda u: None,
                        on_silence=(lambda: calls.append(1)) if source.live else None)
    listener.run()
    assert calls == ([1] if live else [])


def test_listener_does_not_warn_about_real_quiet_noise():
    calls = []
    rng = np.random.default_rng(0)
    noise = [rng.standard_normal(FRAME).astype(np.float32) * 1e-4 for _ in range(400)]
    Listener(Frames(noise, True), EnergyVAD(), Segmenter(), lambda u: None, on_silence=lambda: calls.append(1)).run()
    assert calls == []


# -- doctor's live test --------------------------------------------------------------------


def make_fake_mic(monkeypatch, signal):
    from fliprr.audio import sources

    class FakeMic:
        live = True
        name = "Fake mic"
        rate = 16000

        def __init__(self, *a, **k):
            self._closed = False

        def frames(self):
            for i in range(0, len(signal) - FRAME + 1, FRAME):
                if self._closed:
                    return
                yield signal[i:i + FRAME]

        def close(self):
            self._closed = True

    monkeypatch.setattr(sources, "MicrophoneSource", FakeMic)


def run_mic_test(monkeypatch, signal, heard="Клод, привет"):
    from fliprr import doctor

    make_fake_mic(monkeypatch, signal)
    fake_stt = types.SimpleNamespace(transcribe=lambda audio, fast=False: types.SimpleNamespace(text=heard))
    monkeypatch.setattr("fliprr.stt.make_transcriber", lambda cfg, log=None: fake_stt)
    cfg = Config()
    cfg.audio.vad = "energy"
    problems, oks = [], []
    doctor._mic_test(cfg, Console(color=False), oks.append, lambda m, fix="": problems.append(m),
                     lambda ru, en: ru, seconds=60.0)  # the fake mic simply runs out
    return problems, oks


def test_doctor_mic_test_pure_silence(monkeypatch):
    problems, _ = run_mic_test(monkeypatch, np.zeros(16000 * 3, np.float32))
    assert problems == ["Микрофон передаёт полную тишину"]


def test_doctor_mic_test_hears_the_name(monkeypatch):
    t = np.arange(16000) / 16000
    speech = (0.3 * np.sin(2 * np.pi * 220 * t)).astype(np.float32)
    signal = np.concatenate([np.full(16000, 1e-4, np.float32), speech, np.full(32000, 1e-4, np.float32)])
    problems, oks = run_mic_test(monkeypatch, signal)
    assert problems == []
    assert any("Имя «Клод» распознаётся" in m for m in oks)


def test_doctor_mic_test_name_not_heard(monkeypatch):
    t = np.arange(16000) / 16000
    speech = (0.3 * np.sin(2 * np.pi * 220 * t)).astype(np.float32)
    signal = np.concatenate([np.full(16000, 1e-4, np.float32), speech, np.full(32000, 1e-4, np.float32)])
    problems, _ = run_mic_test(monkeypatch, signal, heard="какая погода")
    assert problems == ["Имя «Клод» не распознано"]
