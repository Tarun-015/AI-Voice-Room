import pytest

from app.memory.conversation_manager import ConversationManager


def test_turns_alternate_and_follow_up_stays_with_last_bot():
    manager = ConversationManager()

    turns = [
        ("Tarun", "Maine Rahul ko A/B testing ka idea bataya.", "dost", "balanced_fallback"),
        ("Rahul", "Haan, mujhe woh interesting laga.", "sathi", "balanced_fallback"),
        ("Tarun", "Usko simple mein samjhao.", "sathi", "follow_up"),
    ]

    for speaker, message, bot, reason in turns:
        result = manager.process_turn(speaker=speaker, message=message)
        assert (result["bot"], result["reason"]) == (bot, reason)

    # The last context still says who said what.
    assert "Tarun: Maine Rahul ko A/B testing" in result["context"]
    assert "Rahul: Haan, mujhe woh" in result["context"]


@pytest.mark.parametrize(
    ("message", "bot"),
    [
        ("Dost, kya haal hai?", "dost"),
        ("Saathi, tum batao", "sathi"),
        ("दोस्त, क्या हाल है?", "dost"),
        ("साथी, तुम बताओ", "sathi"),
    ],
)
def test_explicit_address(message, bot):
    result = ConversationManager().process_turn("Tarun", message)
    assert (result["bot"], result["reason"]) == (bot, "explicit_address")


def test_devanagari_follow_up():
    manager = ConversationManager()
    manager.process_turn("Tarun", "साथी, A/B testing क्या है?")
    result = manager.process_turn("Krish", "उसको simple में समझाओ")
    assert (result["bot"], result["reason"]) == ("sathi", "follow_up")
