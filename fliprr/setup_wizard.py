"""`fliprr setup`: everything that has to be done once, in one go.

Language → project folder → speech model download → Claude login →
microphone and speakers → a test phrase → autostart → start now.
"""

from __future__ import annotations

import asyncio
import os
import re
import sys
from collections.abc import Callable
from pathlib import Path

from fliprr import autostart, claude_cli, instance
from fliprr.config import ConfigError, app_dir, load_config
from fliprr.config_template import VOICES, render
from fliprr.ui import Console


def config_path() -> Path:
    return Path(os.environ["FLIPRR_CONFIG"]) if os.environ.get("FLIPRR_CONFIG") else app_dir() / "config.toml"


def lock_path(data_dir: Path) -> Path:
    return data_dir / "fliprr.lock"


def toml_path(folder: Path | str) -> str:
    """A folder as a TOML string body (forward slashes work on Windows too)."""
    return str(folder).replace("\\", "/").replace('"', '\\"')


def default_language() -> str:
    """"ru" on a Russian system, otherwise "en"."""
    for var in ("LC_ALL", "LC_MESSAGES", "LANG"):
        value = os.environ.get(var, "")
        if value and value not in ("C", "POSIX", "C.UTF-8"):
            return "ru" if value.lower().startswith("ru") else "en"
    if sys.platform == "win32":
        try:
            import ctypes

            if ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF == 0x19:  # LANG_RUSSIAN
                return "ru"
        except Exception:  # noqa: BLE001
            pass
    try:
        import locale

        name = (locale.getlocale()[0] or "").lower()
    except Exception:  # noqa: BLE001
        name = ""
    return "ru" if name.startswith(("ru", "russian")) else "en"


def parse_language(answer: str, default: str) -> str | None:
    a = answer.strip().lower()
    if not a:
        return default
    if a in ("ru", "rus", "russian", "р", "ру", "рус", "русский", "r"):
        return "ru"
    if a in ("en", "eng", "english", "e", "англ", "английский", "анг"):
        return "en"
    return a if re.fullmatch(r"[a-z]{2}", a) else None


# -- editing an existing config without losing the user's own changes ----------------------

_VALUE = r'("(?:[^"\\]|\\.)*"|\'[^\']*\'|[^\s#]+)'


def set_value(text: str, section: str | None, key: str, literal: str) -> str:
    """Set ``key = literal`` in ``[section]`` (None = top level), keeping comments."""
    lines = text.splitlines(keepends=True)
    start, end = 0, len(lines)
    if section is not None:
        header = next((i for i, line in enumerate(lines) if line.strip() == f"[{section}]"), None)
        if header is None:
            return text.rstrip("\n") + f"\n\n[{section}]\n{key} = {literal}\n"
        start = header + 1
    for i in range(start, len(lines)):
        if lines[i].lstrip().startswith("["):
            end = i
            break
    pattern = re.compile(rf"^(\s*{re.escape(key)}\s*=\s*){_VALUE}(.*)$", re.DOTALL)
    for i in range(start, end):
        m = pattern.match(lines[i])
        if m:
            lines[i] = f"{m.group(1)}{literal}{m.group(3)}"
            if not lines[i].endswith("\n"):
                lines[i] += "\n"
            return "".join(lines)
    insert = end
    while insert > start and not lines[insert - 1].strip():
        insert -= 1
    if insert > 0 and not lines[insert - 1].endswith("\n"):
        lines[insert - 1] += "\n"
    lines.insert(insert, f"{key} = {literal}\n")
    return "".join(lines)


def write_settings(path: Path, folder: Path, lang: str | None = None, *, language_changed: bool = False) -> None:
    """Create the config, or change only the project folder (and language) in it."""
    cwd = toml_path(folder)
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(render(lang or "en", cwd), encoding="utf-8")
        return
    text = path.read_text(encoding="utf-8")
    text = set_value(text, "claude_code", "cwd", f'"{cwd}"')
    if lang and language_changed:
        text = set_value(text, None, "language", f'"{lang}"')
        text = set_value(text, "stt", "language", f'"{lang}"')
        text = set_value(text, "tts", "voice", f'"{VOICES.get(lang, VOICES["en"])}"')
    path.write_text(text, encoding="utf-8")


def write_project(path: Path, folder: Path) -> None:
    write_settings(path, folder, "ru")


# -- the wizard ----------------------------------------------------------------------------


def run_setup(
    ui: Console,
    *,
    project: str | None = None,
    language: str | None = None,
    assume_yes: bool = False,
    ask: Callable[[str], str] = input,
    interactive: bool | None = None,
    speak: Callable | None = None,
) -> int:
    if interactive is None:
        interactive = not assume_yes and bool(sys.stdin and sys.stdin.isatty())
    problems = 0
    path = config_path()

    current_cfg = None
    if path.exists():
        try:
            current_cfg = load_config(path)[0]
        except ConfigError as e:
            ui.warn(f"config: {e}")

    # 0. Language (asked in both languages)
    previous_lang = current_cfg.language if current_cfg else None
    lang = language or previous_lang or default_language()
    if interactive and not language:
        while True:
            choice = parse_language(ask(f"Language / Язык [en/ru] (Enter — {lang}): "), lang)
            if choice:
                lang = choice
                break
    ru = lang == "ru"

    def L(ru_text: str, en_text: str) -> str:  # noqa: N802
        return ru_text if ru else en_text

    def confirm(question: str, default: bool = True) -> bool:
        if not interactive:
            return default
        hint = L("[Д/н]", "[Y/n]") if default else L("[д/Н]", "[y/N]")
        answer = ask(f"{question} {hint} ").strip().lower()
        if not answer:
            return default
        return answer[0] in "дyаоo"  # да / yes / ага / ок / ok

    def ok(msg: str) -> None:
        ui.info(f"✔ {msg}")

    def bad(msg: str) -> None:
        nonlocal problems
        problems += 1
        ui.error(msg)

    ui.state(L("Настройка fliprr", "Setting up fliprr"))

    # 1. The project folder Claude Code works in
    current = current_cfg.project_dir() if current_cfg else None
    default = Path(project).expanduser() if project else (current or Path.home())
    folder = None
    for _ in range(3):
        answer = str(default)
        if interactive and not project:
            answer = ask(L(f"Папка проекта, в которой будет работать Claude Code\n(Enter — {default}): ",
                           f"Project folder Claude Code should work in\n(Enter — {default}): ")).strip() or answer
        candidate = Path(os.path.expandvars(os.path.expanduser(answer.strip().strip('"').strip("'")))).resolve()
        if candidate.is_dir():
            folder = candidate
            break
        ui.error(L(f"Нет такой папки: {candidate}", f"No such folder: {candidate}"))
        if not interactive or project:
            break
    if folder is None:
        return 1
    write_settings(path, folder, lang, language_changed=lang != previous_lang)
    try:
        cfg = load_config(path)[0]
    except ConfigError as e:
        ui.error(f"{path}: {e}")
        return 1
    ok(L(f"Папка проекта: {folder}", f"Project folder: {folder}"))
    ui.info(L(f"  настройки: {path}", f"  settings: {path}"))

    # 2. Speech recognition model (downloads once)
    ui.info(L("Скачиваю и проверяю модель распознавания речи (только в первый раз, ~500 МБ)…",
              "Downloading and checking the speech recognition model (first time only, ~500 MB)…"))
    try:
        from fliprr.stt import make_transcriber

        make_transcriber(cfg.stt, ui.warn)
        ok(L("Распознавание речи готово", "Speech recognition is ready"))
    except Exception as e:  # noqa: BLE001
        bad(L(f"Распознавание речи не загрузилось: {e}", f"Speech recognition failed to load: {e}"))

    # 3. Claude login (the same as Claude Code's)
    cli = claude_cli.find_cli(cfg)
    if cli is None:
        bad(L("Claude Code не найден (переустанови: pip install claude-agent-sdk)",
              "Claude Code not found (reinstall: pip install claude-agent-sdk)"))
    else:
        status = claude_cli.auth_status(cli)
        if status and status.get("loggedIn"):
            ok(L("Вход в Claude выполнен", "Logged in to Claude"))
        elif interactive and confirm(L("Нужно войти в аккаунт Claude. Войти сейчас (откроется браузер)?",
                                       "You need to log in to Claude. Log in now (opens the browser)?")):
            claude_cli.login(cli)
            status = claude_cli.auth_status(cli)
            if status and status.get("loggedIn"):
                ok(L("Вход в Claude выполнен", "Logged in to Claude"))
            else:
                bad(L("Вход не выполнен — потом: fliprr login", "Not logged in — later: fliprr login"))
        else:
            bad(L("Не выполнен вход в Claude — выполни: fliprr login", "Not logged in to Claude — run: fliprr login"))

    # 4. Microphone and speakers
    try:
        from fliprr.audio.devices import import_sounddevice

        sd = import_sounddevice()
        for kind, label in (("input", L("Микрофон", "Microphone")), ("output", L("Колонки", "Speakers"))):
            try:
                ok(f"{label}: {sd.query_devices(kind=kind)['name']}")
            except Exception:  # noqa: BLE001
                bad(L(f"{label}: не найдены — подключи и выбери их в настройках звука системы",
                      f"{label}: not found — connect them and pick them in the system sound settings"))
    except Exception as e:  # noqa: BLE001
        bad(f"Audio: {e}")

    # 5. Say something, so it's clear the voice works
    try:
        (speak or speak_once)(cfg, ui, L("Привет! Я настроен. Зови меня: Клод или Клод Код.",
                                         "Hi! I'm set up. Call me Claude, or Claude Code."))
        ok(L("Голос работает (если ты ничего не услышал — проверь колонки)",
             "The voice works (if you heard nothing, check your speakers)"))
    except Exception as e:  # noqa: BLE001
        bad(L(f"Голос: {e}", f"Voice: {e}"))

    # 6. Start at login, and 7. start now
    already_running = instance.is_running(lock_path(cfg.data_path))
    enabled = False
    if confirm(L("Запускать fliprr автоматически при входе в систему?", "Start fliprr automatically when you log in?")):
        try:
            ui.info(autostart.enable())
            enabled = True
        except Exception as e:  # noqa: BLE001
            bad(L(f"Автозапуск: {e}", f"Autostart: {e}"))
    if already_running:
        ui.info(L("fliprr уже работает. Новые настройки он подхватит после перезапуска: "
                  "закрой его окно и перезайди в систему (или запусти fliprr вручную).",
                  "fliprr is already running. It picks up the new settings after a restart: "
                  "close its window and log in again (or start fliprr by hand)."))
    elif enabled and confirm(L("Запустить сейчас?", "Start it now?")):
        if autostart.start_now():
            ok(L("fliprr запущен в отдельном окне", "fliprr started in its own window"))

    ui.state(L("Готово.", "Done.") if not problems
             else L(f"Готово, но есть проблемы: {problems} (см. выше).", f"Done, with {problems} problem(s) (see above)."))
    if enabled:
        ui.info(L("Больше ничего запускать не нужно: fliprr стартует сам при входе в систему.",
                  "Nothing else to start: fliprr starts by itself when you log in."))
        ui.info(L("Выключить автозапуск: fliprr autostart off", "Turn autostart off: fliprr autostart off"))
    else:
        ui.info(L("Запуск вручную: fliprr", "Start by hand: fliprr"))
    ui.info(L("Скажи: «Клод Код, покажи статус гита» или «Клод, какая погода?»",
              "Say: “Claude Code, show the git status” or “Claude, what's the weather?”"))
    return 0 if not problems else 1


def speak_once(cfg, ui: Console, text: str) -> None:  # noqa: ANN001
    from fliprr.audio.player import AudioPlayer
    from fliprr.speakable import to_speakable
    from fliprr.tts import Speaker, make_engines

    async def go() -> None:
        engines = make_engines(cfg.tts, cfg.data_path, ui.warn)
        if not engines:
            raise RuntimeError("no voice available (see [tts] in the settings)")
        speaker = Speaker(engines, AudioPlayer(cfg.audio.output_device), log=ui.warn)
        speaker.start()
        try:
            await speaker.say_and_wait(to_speakable(text))
        finally:
            await speaker.close()
        if not speaker.recent:  # every engine failed (the reasons were logged)
            raise RuntimeError("couldn't speak the phrase")

    asyncio.run(go())
