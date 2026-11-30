import os
import json
import asyncio
from telethon import TelegramClient
from telethon.sessions import StringSession

# ---- Configuration from GitHub Variables ----
API_ID = int(os.environ["API_ID"])
API_HASH = os.environ["API_HASH"]
SESSION_STR = os.environ["SESSION_STRING"]
TARGET_CHAT = os.environ["TARGET_CHAT"]

# Comma-separated source chats, whitespace-trimmed, empties dropped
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


async def process_chat(client, entity, state):
    """Forward new messages from one source chat and update its last_id."""
    key = str(entity.id)
    last_id = int(state.get(key, 0))

    messages = await client.get_messages(entity, min_id=last_id, limit=100)
    if not messages:
        print(f"[{key}] No new messages.")
        return

    messages.reverse()  # chronological order
    new_last_id = last_id
    forwarded = 0

    for msg in messages:
        try:
            if msg.action is not None:  # skip service messages
                if msg.id > new_last_id:
                    new_last_id = msg.id
                continue

            await client.forward_messages(TARGET_CHAT, msg)
            forwarded += 1
            print(f"[{key}] Forwarded msg {msg.id} from {msg.sender_id}")

            if msg.id > new_last_id:
                new_last_id = msg.id
        except Exception as e:
            print(f"[{key}] Failed to forward msg {msg.id}: {e}")

    if new_last_id > last_id:
        try:
            await client.mark_read(entity, max_id=new_last_id)
        except Exception as e:
            print(f"[{key}] mark_read failed: {e}")

        state[key] = new_last_id
        print(f"[{key}] last_id -> {new_last_id}, forwarded {forwarded}")


async def main():
    state = load_state()

    client = TelegramClient(StringSession(SESSION_STR), API_ID, API_HASH)
    await client.start()

    # Warm up the entity cache so numeric IDs can be resolved.
    # This only works for chats the account has actually joined.
    try:
        await client.get_dialogs()
        print("Dialog cache warmed.")
    except Exception as e:
        print(f"get_dialogs failed: {e}")

    for chat in SOURCE_CHATS:
        try:
            entity = await client.get_entity(chat)
            print(f"Resolved {chat} -> id={entity.id}")
            await process_chat(client, entity, state)
        except Exception as e:
            print(f"[{chat}] Unhandled error: {e}")

    save_state(state)
    await client.disconnect()


if __name__ == "__main__":
    asyncio.run(main())
