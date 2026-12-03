# 🎭 Mafiya — Telegram bot (aiogram 3.x)

## Ishga tushirish
1. Python 3.10+ kerak.
2. `pip install -r requirements.txt`
3. [@BotFather](https://t.me/BotFather) da bot yarating, tokenni oling.
4. `.env.example` ni `.env` ga nusxalab, tokenni yozing.
5. `python main.py`

## BotFather sozlamalari
- `/setprivacy` → **Disable** (bot guruhdagi barcha xabarlarni ko'rishi uchun — o'lganlarni jim qilishga kerak)
- Botni guruhga qo'shib, **admin** qiling (xabarlarni o'chirish huquqi bilan).

## Buyruqlar
- `/game` yoki `/start_mafia` — o'yin yaratish (guruhda)
- `/stop_mafia` — o'yinni to'xtatish (yaratuvchi yoki admin)

## Sozlamalar (`config.py`)
Vaqtlar, minimal/maksimal o'yinchilar soni va `REVEAL_ROLE_ON_DEATH` (o'lganning rolini e'lon qilish yoki sir saqlash).

## Tuzilma
- `main.py` — kirish nuqtasi
- `config.py` — sozlamalar
- `game_logic.py` — sof o'yin mantiqi va holat (xotirada, har guruh uchun alohida)
- `game_flow.py` — tun/kun/ovoz berish tsikli
- `keyboards.py`, `texts.py` — tugmalar va o'zbekcha matnlar
- `handlers/` — `lobby`, `night`, `vote`, `moderation`
