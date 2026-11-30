import asyncio
import time

from conftest import FakeEngine

from fliprr.audio.player import NullPlayer
from fliprr.tts.engines import pick_voice, voice_script
from fliprr.tts.speaker import Speaker


async def test_speaks_in_order_and_goes_idle():
    engine, player = FakeEngine(), NullPlayer()
    speaker = Speaker([engine], player, earcons=False)
    speaker.start()
    for text in ("один", "два", "три"):
        speaker.say(text)
    assert speaker.speaking
    await asyncio.wait_for(speaker.wait_idle(), 2)
    assert engine.texts == ["один", "два", "три"]
    assert len(player.clips) == 3
    assert not speaker.speaking
    await speaker.close()


async def test_stop_drops_queue():
    engine, player = FakeEngine(), NullPlayer(realtime=True)
    speaker = Speaker([engine], player, earcons=False)
    speaker.start()
    for i in range(10):
        speaker.say(f"фраза {i}")
    await asyncio.sleep(0.02)
    speaker.stop()
    await asyncio.wait_for(speaker.wait_idle(), 2)
    assert len(player.clips) < 10
    await speaker.close()


async def test_falls_back_to_next_engine_and_skips_broken_one():
    broken, good = FakeEngine(fail=True), FakeEngine()
    logs = []
    speaker = Speaker([broken, good], NullPlayer(), earcons=False, log=logs.append)
    speaker.start()
    speaker.say("привет")
    speaker.say("ещё раз")
    await asyncio.wait_for(speaker.wait_idle(), 2)
    assert good.texts == ["привет", "ещё раз"]
    assert len(logs) == 1  # the broken engine was tried once, then skipped
    await speaker.close()


async def test_earcons_and_empty_text():
    player = NullPlayer()
    speaker = Speaker([FakeEngine()], player, earcons=True)
    speaker.start()
    speaker.say("   ")
    speaker.earcon("wake")
    await asyncio.wait_for(speaker.wait_idle(), 2)
    assert len(player.clips) == 1 and player.clips[0][1] == 24000
    await speaker.close()


async def test_echo_detection():
    speaker = Speaker([FakeEngine()], NullPlayer(), earcons=False)
    speaker.start()
    speaker.say("Я Claude, ассистент от Anthropic.")
    await asyncio.wait_for(speaker.wait_idle(), 2)
    now = time.monotonic()
    assert speaker.is_echo("Я Клод, ассистент от Антропик.", now)  # what the mic heard
    assert not speaker.is_echo("Клод Код, запусти тесты", now)
    assert not speaker.is_echo("Я Клод, ассистент от Антропик.", now + 10)  # long after speaking
    await speaker.close()


async def test_close_never_hangs_even_if_cancellation_is_swallowed():
    """Python < 3.12: asyncio.wait_for could swallow a cancellation and leave
    the synthesis loop running forever, so shutdown hung (seen in CI on 3.10)."""
    speaker = Speaker([FakeEngine()], NullPlayer(realtime=True), earcons=False)
    speaker.start()
    for _ in range(3):
        speaker.say("Не услышал ответа, отменяю это действие.")
        await asyncio.sleep(0.01)
    await asyncio.wait_for(speaker.close(), 5)
    assert speaker._tasks == []


async def test_with_timeout_propagates_cancellation():
    from fliprr.aio import with_timeout

    async def quick():
        return 42

    assert await with_timeout(quick(), 1) == 42
    started = asyncio.Event()

    async def worker():
        started.set()
        while True:  # like a worker loop calling with_timeout() over and over
            await with_timeout(quick(), 1)

    task = asyncio.create_task(worker())
    await started.wait()
    task.cancel()
    done, _ = await asyncio.wait({task}, timeout=2)
    assert done and task.cancelled()


EDGE = {"en": "en-US-AvaNeural", "ru": "ru-RU-SvetlanaNeural"}


def test_voice_follows_the_sentence_script():
    # English main voice: Russian sentences go to the Russian voice, and vice versa.
    assert pick_voice("en-US-AndrewNeural", "en", EDGE) == "en-US-AndrewNeural"
    assert pick_voice("en-US-AndrewNeural", "ru", EDGE) == "ru-RU-SvetlanaNeural"
    assert pick_voice("ru-RU-DmitryNeural", "en", EDGE) == "en-US-AvaNeural"
    assert pick_voice("ru-RU-DmitryNeural", "ru", EDGE) == "ru-RU-DmitryNeural"
    # A German voice keeps German (Latin-script) sentences; "42." stays with the main voice.
    assert pick_voice("de-DE-KatjaNeural", "en", EDGE) == "de-DE-KatjaNeural"
    assert pick_voice("ru-RU-DmitryNeural", "", EDGE) == "ru-RU-DmitryNeural"
    # Piper names use an underscore; no voice for that script keeps the main one.
    assert pick_voice("en_US-lessac-medium", "ru", {"ru": "ru_RU-irina-medium"}) == "ru_RU-irina-medium"
    assert pick_voice("en_US-lessac-medium", "ru", {"ru": ""}) == "en_US-lessac-medium"
    assert voice_script("uk-UA-PolinaNeural") == "ru" and voice_script("ja-JP-NanamiNeural") == "en"
