# Telegram Hourly Auto-Forward

Forwards new messages from a source chat to a target chat every hour,
preserves sender names, and marks forwarded messages as read.

## Setup

1. Add **Secrets** (Settings → Secrets and variables → Actions → Secrets):
   - `API_ID`          – from https://my.telegram.org
   - `API_HASH`        – from https://my.telegram.org
   - `SESSION_STRING`  – generated once locally (see below)

2. Add **Variables** (same page → Variables tab):
   - `SOURCE_CHAT`  – e.g. `@mychannel` or `-1001234567890`
   - `TARGET_CHAT`  – e.g. `@myotherchannel` or `-1009876543210`

3. Run the workflow manually once (`Actions → Telegram Hourly Forward → Run workflow`).

## Generate SESSION_STRING (run locally once)

```python
from telethon.sync import TelegramClient
from telethon.sessions import StringSession

with TelegramClient(StringSession(), API_ID, API_HASH) as client:
    print(client.session.save())
