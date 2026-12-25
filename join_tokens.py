"""Create room tokens. Usage: python join_tokens.py [name ...]"""
import os
import sys
from urllib.parse import urlencode

from dotenv import load_dotenv
from livekit import api

load_dotenv()

ROOM = "roxstar-test"

# Workers registered with an agent_name are never dispatched automatically.
# LiveKit reads this list from the token when the first human creates the room.
AGENT_NAMES = (
    "roxstar-multi-input",
    "roxstar-dost",
    "roxstar-sathi",
)


def create_token(identity: str, room: str = ROOM) -> str:
    return (
        api.AccessToken(
            os.getenv("LIVEKIT_API_KEY"),
            os.getenv("LIVEKIT_API_SECRET"),
        )
        .with_identity(identity)
        .with_name(identity)
        .with_grants(
            api.VideoGrants(
                room_join=True,
                room=room,
            )
        )
        .with_room_config(
            api.RoomConfiguration(
                agents=[
                    api.RoomAgentDispatch(agent_name=name)
                    for name in AGENT_NAMES
                ]
            )
        )
        .to_jwt()
    )


if __name__ == "__main__":
    for name in sys.argv[1:] or ["Tarun", "Krish"]:
        token = create_token(name)
        query = urlencode(
            {
                "liveKitUrl": os.getenv("LIVEKIT_URL"),
                "token": token,
            }
        )
        print(f"\n{name} token:\n{token}")
        print(f"\n{name} join link:\nhttps://meet.livekit.io/custom?{query}")
