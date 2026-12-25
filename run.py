"""
Start the whole room: the three workers plus a local join page.

    python run.py           start everything
    python run.py --check   test the keys in .env, then exit
"""
import asyncio
import os
import re
import subprocess
import sys
import threading
import webbrowser
from pathlib import Path

from aiohttp import web
from dotenv import load_dotenv
from livekit import api
from livekit.agents import inference, llm
from livekit.agents.utils import http_context

from app.bot_runtime import TTS_MODEL, resolve_voice
from join_tokens import ROOM, create_token


ROOT = Path(__file__).parent
PORT = 8000

WORKERS = {
    "input": "multi_user_input.py",
    "dost": "agent.py",
    "sathi": "sathi_agent.py",
}

REQUIRED = (
    "LIVEKIT_URL",
    "LIVEKIT_API_KEY",
    "LIVEKIT_API_SECRET",
    "ELEVEN_API_KEY",
)


# ------------------------------------------------------------
# Key check
# ------------------------------------------------------------

async def check_livekit():
    async with api.LiveKitAPI() as lk:
        await lk.room.list_rooms(api.ListRoomsRequest())


async def check_llm():
    ctx = llm.ChatContext.empty()
    ctx.add_message(role="user", content="Say hi.")
    model = inference.LLM(model="google/gemini-3-flash-preview")
    async with model.chat(chat_ctx=ctx) as stream:
        async for _ in stream:
            pass


async def check_voice(bot: str, gender: str):
    voice_id = await resolve_voice(bot, gender)
    async with http_context.http_session().post(
        f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}",
        headers={"xi-api-key": os.environ["ELEVEN_API_KEY"]},
        json={"text": "Hi", "model_id": TTS_MODEL},
    ) as response:
        if response.status != 200:
            raise RuntimeError(
                f"voice {voice_id}: HTTP {response.status} "
                f"{(await response.text())[:300]}"
            )


async def check() -> bool:
    ok = True
    async with http_context.open():
        for name, test in (
            ("LiveKit login", check_livekit()),
            ("LLM (LiveKit Inference)", check_llm()),
            ("Dost voice (ElevenLabs)", check_voice("dost", "male")),
            ("Sathi voice (ElevenLabs)", check_voice("sathi", "female")),
        ):
            try:
                await asyncio.wait_for(test, timeout=40)
                print(f"  OK    {name}")
            except Exception as e:
                ok = False
                print(f"  FAIL  {name}: {type(e).__name__}: {e}")
    return ok


# ------------------------------------------------------------
# Join page
# ------------------------------------------------------------

async def index(_request):
    return web.FileResponse(ROOT / "web" / "index.html")


async def token(request):
    name = request.query.get("name", "").strip()
    if not 1 <= len(name) <= 40 or name.lower().startswith("roxstar"):
        return web.json_response(
            {"error": "Enter a name of 1-40 characters that does not start with 'roxstar'."},
            status=400,
        )
    return web.json_response(
        {
            "url": os.environ["LIVEKIT_URL"],
            "token": create_token(name),
            "room": ROOM,
        }
    )


async def serve():
    app = web.Application()
    app.router.add_get("/", index)
    app.router.add_get("/token", token)
    app.router.add_static("/web", ROOT / "web")
    runner = web.AppRunner(app, access_log=None)
    await runner.setup()
    # Localhost only: anyone who can open /token can join the room.
    try:
        await web.TCPSite(runner, "127.0.0.1", PORT).start()
    except OSError:
        sys.exit(
            f"Port {PORT} is busy. Close the other copy of run.py, "
            "or set PORT in .env to another number."
        )


# ------------------------------------------------------------
# Workers
# ------------------------------------------------------------

def start_worker(name: str, script: str, ready: threading.Event):
    process = subprocess.Popen(
        [sys.executable, "-u", script, "dev", "--no-reload", "--log-level", "info"],
        cwd=ROOT,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        encoding="utf-8",
        errors="replace",
        # Windows pipes are not UTF-8 by default; Hindi output would crash.
        env={**os.environ, "PYTHONUTF8": "1"},
    )

    def relay():
        for line in process.stdout:
            if "registered worker" in line:
                ready.set()
            print(f"{name:>5} | {line.rstrip()}", flush=True)

    threading.Thread(target=relay, daemon=True).start()
    return process


async def run_room():
    await serve()

    workers = {}
    try:
        ready = {name: threading.Event() for name in WORKERS}
        for name, script in WORKERS.items():
            workers[name] = start_worker(name, script, ready[name])

        announced = False
        while True:
            for name, process in workers.items():
                if process.poll() is not None:
                    sys.exit(f"\nWorker '{name}' stopped. Its error is above.")

            # Joining earlier would create the room before the bots can enter.
            if not announced and all(e.is_set() for e in ready.values()):
                announced = True
                url = f"http://localhost:{PORT}"
                print(f"\n=== Ready: {url}  (Ctrl+C to stop) ===\n", flush=True)
                if not os.getenv("NO_BROWSER"):
                    webbrowser.open(url)

            await asyncio.sleep(0.5)
    finally:
        for process in workers.values():
            process.terminate()
        for process in workers.values():
            try:
                process.wait(timeout=20)
            except subprocess.TimeoutExpired:
                process.kill()


def main():
    global PORT
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    load_dotenv(ROOT / ".env")
    PORT = int(os.getenv("PORT") or 8000)

    missing = [key for key in REQUIRED if not os.getenv(key)]
    if missing:
        sys.exit(f"Missing in .env: {', '.join(missing)} (see .env.example)")

    if "--check" in sys.argv:
        sys.exit(0 if asyncio.run(check()) else 1)

    try:
        asyncio.run(run_room())
    except KeyboardInterrupt:
        print("Stopped.")


if __name__ == "__main__":
    main()
