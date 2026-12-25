# AI Talk Room

A voice room where several people talk with two AI participants, **Dost** and **Sathi**. One bot answers each turn.

## Run

Needs Python 3.10+ and a `.env` file (copy `.env.example`).

```
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt

python run.py --check    # tests the keys, uses a few credits
python run.py            # starts everything and opens http://localhost:8000
```

Wait for `=== Ready ===` before joining. Use headphones if two people share one room.

To add someone on another computer, run `python join_tokens.py Asha` and send them the join link. The link lets anyone who has it into the room for 6 hours.

## How it works

```
each person's mic -> multi_user_input.py -> speech-to-text -> shared memory -> router
                                                                                 |
                 agent.py (Dost) or sathi_agent.py (Sathi) <- control message ---+
                 LLM -> ElevenLabs voice -> room, and the reply goes back to shared memory
```

Router order: bot named in the sentence, then follow-up words ("usko", "that") go to the last bot, then the bots alternate.

`multi_listener_agent.py` and `multi_user_test.py` are earlier transcription-only experiments. `run.py` does not use them.

## Voices

Each bot uses a voice of the right gender from your ElevenLabs account, Indian accent first. Set `DOST_VOICE_ID` and `SATHI_VOICE_ID` in `.env` to choose.

## Tests

```
pip install pytest
python -m pytest
```

## If something fails

- **Bots never appear:** the room was created before the workers were ready. Everyone leaves, wait a minute, rejoin.
- **Bots appear but stay silent:** run `python run.py --check`.
