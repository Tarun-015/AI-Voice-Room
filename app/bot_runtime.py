"""Helpers shared by the Dost and Sathi workers."""
import os

from livekit import rtc
from livekit.agents.utils import http_context
from livekit.plugins import elevenlabs
from livekit.plugins.elevenlabs.tts import DEFAULT_VOICE_ID

from app.routing.bot_control import BOT_REPLY_TOPIC, encode_line


VOICES_URL = "https://api.elevenlabs.io/v1/voices"
TTS_MODEL = "eleven_multilingual_v2"


def choose_voice(voices: list[dict], gender: str) -> str | None:
    """Pick a voice of the given gender, preferring an Indian accent."""
    matching = [
        voice
        for voice in voices
        if (voice.get("labels") or {}).get("gender") == gender
    ]
    if not matching:
        return None

    for voice in matching:
        if "indian" in (voice["labels"].get("accent") or "").lower():
            return voice["voice_id"]

    return matching[0]["voice_id"]


async def resolve_voice(bot: str, gender: str) -> str:
    """
    <BOT>_VOICE_ID in .env wins. Otherwise use a voice the ElevenLabs
    account really has, because hardcoded IDs stop working when
    ElevenLabs retires them.
    """
    configured = os.getenv(f"{bot.upper()}_VOICE_ID")
    if configured:
        return configured

    try:
        async with http_context.http_session().get(
            VOICES_URL,
            headers={"xi-api-key": os.environ["ELEVEN_API_KEY"]},
        ) as response:
            response.raise_for_status()
            voices = (await response.json())["voices"]
        voice_id = choose_voice(voices, gender)
        if voice_id:
            return voice_id
        print(f"[{bot.upper()}] No {gender} voice in this ElevenLabs account.")
    except Exception as e:
        print(f"[{bot.upper()}] Could not list ElevenLabs voices: {e}")

    print(
        f"[{bot.upper()}] Using the plugin's default voice. "
        f"Set {bot.upper()}_VOICE_ID in .env to choose one."
    )
    return DEFAULT_VOICE_ID


async def create_tts(bot: str, gender: str) -> elevenlabs.TTS:
    return elevenlabs.TTS(
        model=TTS_MODEL,
        voice_id=await resolve_voice(bot, gender),
    )


async def report_reply(room: rtc.Room, bot: str, handle) -> None:
    """Send what the bot said back, so it enters the shared memory."""
    text = " ".join(
        item.text_content
        for item in handle.chat_items
        if item.type == "message"
        and item.role == "assistant"
        and item.text_content
    )
    if text:
        await room.local_participant.publish_data(
            encode_line(f"roxstar-{bot}", text),
            reliable=True,
            destination_identities=["roxstar-input"],
            topic=BOT_REPLY_TOPIC,
        )
