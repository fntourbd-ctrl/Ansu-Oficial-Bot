# LN Username Admin Telegram Bot

Render Background Worker. No admin password, no Firebase JSON, no service-account key.

## Deploy
1. Upload these files to GitHub.
2. Render -> New -> Background Worker -> connect repository.
3. Build command: `pip install -r requirements.txt`
4. Start command: `python bot.py`
5. Environment variable: `BOT_TOKEN` = token from BotFather.
6. Firebase URL is already configured in render.yaml.

## Use
- Owner Telegram username: @lnsupportteam
- Send `/start` to bot from that Telegram account to see Admin Panel.
- Add a button: `TITLE | url | https://example.com`
- Add a text button: `TITLE | text | Message to show`
- `/admin` opens admin panel.
- Manage Buttons lets you delete existing buttons.

## Important
This build checks the Telegram username supplied by Telegram updates, as requested. Username-based ownership is weaker than numeric Telegram ID: if the username changes or is reassigned, access behavior changes. Firebase REST writes require your database rules to allow unauthenticated writes. If reads are open but writes are denied, saving buttons/users will fail; no client code can bypass Firebase rules.
This starter currently supports URL and text buttons. Telegram file uploads, APK delivery, nested menus and broadcast are not included in this minimal build.
