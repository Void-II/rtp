import os
import json
import asyncio
from telethon import TelegramClient
from telethon.sessions import StringSession

API_ID = int(os.environ["API_ID"])
API_HASH = os.environ["API_HASH"]
SESSION_STR = os.environ["SESSION_STRING"]
SOURCE_CHAT = os.environ["SOURCE_CHAT"]
TARGET_CHAT = os.environ["TARGET_CHAT"]

STATE_FILE = "last_id.json"


def load_state():
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE, "r") as f:
            return json.load(f)
    return {}


def save_state(state):
    with open(STATE_FILE, "w") as f:
        json.dump(state, f, indent=2)


async def main():
    state = load_state()
    last_id = int(state.get("last_id", 0))

    client = TelegramClient(StringSession(SESSION_STR), API_ID, API_HASH)
    await client.start()

    # Fetch only messages newer than last_id
    messages = await client.get_messages(SOURCE_CHAT, min_id=last_id, limit=100)

    if not messages:
        print("No new messages.")
        await client.disconnect()
        return

    # Telethon returns newest-first; reverse for chronological forwarding
    messages.reverse()

    new_last_id = last_id
    forwarded_count = 0

    for msg in messages:
        try:
            # Skip empty/service messages that cannot be forwarded
            if msg.action is not None:
                print(f"Skipping service message {msg.id}")
                if msg.id > new_last_id:
                    new_last_id = msg.id
                continue

            await client.forward_messages(TARGET_CHAT, msg)
            forwarded_count += 1
            print(f"Forwarded message {msg.id} from sender {msg.sender_id}")

            if msg.id > new_last_id:
                new_last_id = msg.id
        except Exception as e:
            print(f"Failed to forward message {msg.id}: {e}")

    # Mark source chat as read up to the latest processed message
    if new_last_id > last_id:
        try:
            await client.mark_read(SOURCE_CHAT, max_id=new_last_id)
        except Exception as e:
            print(f"mark_read failed: {e}")

        state["last_id"] = new_last_id
        save_state(state)
        print(f"Updated last_id to {new_last_id}. Forwarded {forwarded_count} messages.")

    await client.disconnect()


if __name__ == "__main__":
    asyncio.run(main())
