# Telegram Bot (Webhook, Multi-language, Link Manager)

## Quick start (local)
1. Copy `.env.example` to `.env` and fill `BOT_TOKEN` and `WEBHOOK_BASE` (your public URL).
2. Install dependencies: `pip install -r requirements.txt`
3. Run: `python main.py`
4. Expose `WEBHOOK_BASE` (for local testing use a tunnel like ngrok).

## Deployment on Render
- Push this repo to Git, create a Render web service, set environment variables (BOT_TOKEN, WEBHOOK_BASE, ADMIN_IDS, CHANNEL_URL).
- UptimeRobot can ping `https://your-render-app.onrender.com/webhook` to keep alive.

## Notes & Limitations
- For membership checks, set `CHANNEL_USERNAME` (e.g. @mychannel) or `CHANNEL_ID` and add the bot as admin in that channel with permission to see members.
- Media group aggregation uses a short timer (1.5s) to collect album items — send the album in one go after /link.
