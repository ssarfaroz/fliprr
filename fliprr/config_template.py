"""The commented config file written by `fliprr setup` / `fliprr init`."""

from __future__ import annotations

VOICES = {"ru": "ru-RU-SvetlanaNeural", "en": "en-US-AvaNeural"}

_EN = """\
# fliprr settings. Lines starting with # are comments.
# Looked up in this order: $FLIPRR_CONFIG → ./fliprr.toml → this file.

language = "{lang}"            # language of fliprr's own phrases: en | ru

[claude_code]
# The project folder Claude Code works in ("Claude Code, …").
cwd = "{cwd}"
# Projects you can switch between by voice: "Claude Code, project blog".
# [claude_code.projects]
# blog = "~/code/blog"

permission_mode = "default"   # default — ask by voice before commands and edits
                              # acceptEdits — edit files without asking (commands still ask)
ask_timeout_s = 60            # how long to wait for "yes" / "no"
speak = "all"                 # all — speak progress and the summary; final — summary only
announce_tools = false        # announce every tool ("Running a command…")
continue_last = false         # resume the last session in this folder on start
# model = "sonnet"            # empty — Claude Code's default model
# auto_allow = ["Bash(git status:*)", "Bash(npm test:*)"]   # allowed without asking

[chat]
# "Claude, …" — a plain conversation with Claude (no file access).
effort = "low"                # low — quick spoken answers
web = true                    # allow web search
resume = true                 # continue the last chat after a restart
# model = ""
# instructions = "Keep answers short."

[wake]
default_target = "chat"       # who a plain "Claude" addresses: chat or code
followup_s = 8                # after an answer you can go on without the name this long; 0 = off
listen_timeout_s = 8          # after a bare "Claude!", wait this long for the request
max_prefix_words = 3          # "Claude" must be among the first N words
# extra_claude_words = ["clyde"]   # if recognition spells the name its own way

[stt]
engine = "whisper"            # whisper — local (faster-whisper); openai — via an API
model = "small"               # tiny | base | small | medium | large-v3-turbo (best, needs a GPU)
device = "auto"               # auto | cpu | cuda
language = "{lang}"               # "" — detect automatically (less reliable for short phrases)
beam_size = 5
# Slow computer? Recognition via Groq (fast, has a free tier):
# engine = "openai"
# api_base = "https://api.groq.com/openai/v1"
# api_key_env = "GROQ_API_KEY"
# api_model = "whisper-large-v3-turbo"

[tts]
engine = "edge"               # edge — Microsoft neural voices (free, needs internet)
                              # piper — offline voices; system — the OS voice; none — silent
fallback = "system"           # used when the main engine fails
voice = "{voice}"   # e.g. en-US-AndrewNeural, en-GB-SoniaNeural, ru-RU-DmitryNeural
voice_en = "en-US-AvaNeural"  # for English sentences inside other-language answers
rate = "+10%"
# piper_voice = "en_US-lessac-medium"

[audio]
input_device = ""             # microphone: number or part of the name (see `fliprr devices`)
output_device = ""
input_gain = 1.0              # boost if you talk from far away (e.g. 2.0)
vad_threshold = 0.5           # speech detector sensitivity (lower = more sensitive)
end_silence_ms = 900          # a pause this long ends a phrase
barge_in = true               # keep listening while speaking, so "Claude, stop" works
earcons = true                # short beeps
earcon_volume = 0.25
"""

_RU = """\
# Настройки fliprr. Строки с # — комментарии.
# Файл ищется так: $FLIPRR_CONFIG → ./fliprr.toml → этот файл.

language = "{lang}"            # язык фраз самого ассистента: ru | en

[claude_code]
# Папка проекта, в которой работает Claude Code («Клод Код, …»).
cwd = "{cwd}"
# Проекты, между которыми можно переключаться голосом: «Клод Код, проект блог».
# [claude_code.projects]
# блог = "~/code/blog"

permission_mode = "default"   # default — спрашивать голосом перед командами и правками
                              # acceptEdits — правки файлов без вопросов (команды — с вопросом)
ask_timeout_s = 60            # сколько ждать ответа «да/нет»
speak = "all"                 # all — озвучивать ход работы и итог; final — только итог
announce_tools = false        # озвучивать каждый инструмент («Выполняю команду…»)
continue_last = false         # при запуске продолжать прошлую сессию в этой папке
# model = "sonnet"            # пусто — модель по умолчанию из Claude Code
# auto_allow = ["Bash(git status:*)", "Bash(npm test:*)"]   # разрешено без вопросов

[chat]
# «Клод, …» — обычный разговор с Claude (без доступа к файлам).
effort = "low"                # low — быстрые ответы голосом
web = true                    # разрешить поиск в интернете
resume = true                 # после перезапуска продолжать последний чат
# model = ""
# instructions = "Обращайся ко мне на ты."

[wake]
default_target = "chat"       # кого зовёт просто «Клод»: chat или code
followup_s = 8                # после ответа можно продолжать без «Клод» столько секунд; 0 — выключить
listen_timeout_s = 8          # после одиночного «Клод!» ждать просьбу столько секунд
max_prefix_words = 3          # «Клод» должен быть среди первых N слов фразы
# extra_claude_words = ["клоди"]   # если распознавание пишет имя по-своему

[stt]
engine = "whisper"            # whisper — локально (faster-whisper); openai — через API
model = "small"               # tiny | base | small | medium | large-v3-turbo (лучше всего, нужен мощный ПК/GPU)
device = "auto"               # auto | cpu | cuda
language = "{lang}"               # "" — определять язык автоматически
beam_size = 5
# Для слабого компьютера: распознавание через Groq (быстро, есть бесплатный тариф)
# engine = "openai"
# api_base = "https://api.groq.com/openai/v1"
# api_key_env = "GROQ_API_KEY"
# api_model = "whisper-large-v3-turbo"

[tts]
engine = "edge"               # edge — голоса Microsoft (бесплатно, нужен интернет)
                              # piper — офлайн-голоса; system — голос системы; none — без звука
fallback = "system"           # запасной вариант, если основной не сработал
voice = "{voice}"   # или ru-RU-DmitryNeural
voice_en = "en-US-AvaNeural"
rate = "+10%"
# piper_voice = "ru_RU-irina-medium"   # ещё: ru_RU-dmitri-medium, ru_RU-denis-medium, ru_RU-ruslan-medium

[audio]
input_device = ""             # микрофон: номер или часть названия (см. fliprr devices)
output_device = ""
input_gain = 1.0              # усиление микрофона, если говоришь издалека (например 2.0)
vad_threshold = 0.5           # чувствительность детектора речи (меньше — чувствительнее)
end_silence_ms = 900          # пауза, после которой фраза считается законченной
barge_in = true               # слушать во время ответа, чтобы работало «Клод, стоп»
earcons = true                # короткие звуковые сигналы
earcon_volume = 0.25
"""


def render(lang: str, cwd: str) -> str:
    """The template for ``lang`` (ru, en; others get English comments)."""
    template = _RU if lang == "ru" else _EN
    voice = VOICES.get(lang, VOICES["en"])
    return template.replace("{lang}", lang).replace("{voice}", voice).replace("{cwd}", cwd)


# Backwards compatible name: the Russian template with a {cwd} placeholder.
TEMPLATE = _RU.replace("{lang}", "ru").replace("{voice}", VOICES["ru"])
