import os
import json
import asyncio
from telethon import TelegramClient
from telethon.sessions import StringSession

API_ID = int(os.environ["API_ID"])
API_HASH = os.environ["API_HASH"]
SESSION_STR = os.environ["SESSION_STRING"]
TARGET_CHAT = os.environ["TARGET_CHAT"]

# Split comma-separated sources, strip whitespace, drop empties
SOURCE_CHATS = [s.strip() for s in os.environ["SOURCE_CHAT"].split(",") if s.strip()]

STATE_FILE = "last_id.json"


def load_state():
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE, "r") as f:
            return json.load(f)
    return {}


def save_state(state):
    with open(STATE_FILE, "w") as f:
        json.dump(state, f, indent=2)


async def process_chat(client, chat, state):
    """Forward new messages from one source chat and update its last_id."""
    key = str(chat)
    last_id = int(state.get(key, 0))

    messages = await client.get_messages(chat, min_id=last_id, limit=100)
    if not messages:
        print(f"[{chat}] No new messages.")
        return

    messages.reverse()  # chronological order
    new_last_id = last_id
    forwarded = 0

    for msg in messages:
        try:
            if msg.action is not None:          # skip service messages
                if msg.id > new_last_id:
                    new_last_id = msg.id
                continue

            await client.forward_messages(TARGET_CHAT, msg)
            forwarded += 1
            print(f"[{chat}] Forwarded msg {msg.id} from {msg.sender_id}")

            if msg.id > new_last_id:
                new_last_id = msg.id
        except Exception as e:
            print(f"[{chat}] Failed to forward msg {msg.id}: {e}")

    if new_last_id > last_id:
        try:
            await client.mark_read(chat, max_id=new_last_id)
        except Exception as e:
            print(f"[{chat}] mark_read failed: {e}")

        state[key] = new_last_id
        print(f"[{chat}] last_id -> {new_last_id}, forwarded {forwarded}")


async def main():
    state = load_state()

    client = TelegramClient(StringSession(SESSION_STR), API_ID, API_HASH)
    await client.start()

    for chat in SOURCE_CHATS:
        try:
            await process_chat(client, chat, state)
        except Exception as e:
            print(f"[{chat}] Unhandled error: {e}")

    save_state(state)
    await client.disconnect()


if __name__ == "__main__":
    asyncio.run(main())
