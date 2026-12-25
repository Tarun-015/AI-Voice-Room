from dataclasses import dataclass
import json


# multi_user_input -> bot
BOT_CONTROL_TOPIC = "roxstar.bot.control"

# bot -> multi_user_input: what the bot actually said
BOT_REPLY_TOPIC = "roxstar.bot.reply"

# multi_user_input -> everyone: one line of the conversation
TRANSCRIPT_TOPIC = "roxstar.transcript"


def encode_line(speaker: str, text: str) -> str:
    return json.dumps({"speaker": speaker, "text": text})


@dataclass
class BotCommand:
    bot: str
    speaker: str
    message: str
    context: str
    reason: str

    def to_json(self) -> str:
        return json.dumps(
            {
                "type": "generate_reply",
                "bot": self.bot,
                "speaker": self.speaker,
                "message": self.message,
                "context": self.context,
                "reason": self.reason,
            }
        )

    @staticmethod
    def from_json(payload: str) -> "BotCommand":

        data = json.loads(payload)

        return BotCommand(
            bot=data["bot"],
            speaker=data["speaker"],
            message=data["message"],
            context=data["context"],
            reason=data["reason"],
        )
