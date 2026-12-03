Deploy on Render Background Worker.
Build: pip install -r requirements.txt
Start: python bot.py
Environment variable: BOT_TOKEN only. Firebase URL is preconfigured.

Owner: @lnsupportteam
No slash commands needed for admin tasks:
- Add New Button -> choose Link/Text -> enter title -> enter link or text.
- Manage Buttons -> tap button to delete.
- Broadcast -> type message and send.
- Join Channel -> type channel name.
Bot must be channel admin for membership verification.

User flow: /start -> join channel -> verify -> menu.
Firebase Realtime Database rules must permit REST reads and writes.
Owner check is by Telegram username as requested; this is less secure than numeric Telegram ID.
This build currently supports Link and Text buttons; APK/file upload and nested submenus are not yet included.
