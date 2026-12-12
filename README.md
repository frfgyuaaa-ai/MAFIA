# 🎭 Mafiya — Telegram bot (aiogram 3.x)

## Ishga tushirish
1. Python 3.10+ kerak.
2. `python3 -m venv venv && source venv/bin/activate`
3. `pip install -r requirements.txt`
4. [@BotFather](https://t.me/BotFather) da bot yarating va tokenni oling.
5. `cp .env.example .env` va ichiga `BOT_TOKEN=...` yozing.
6. `python main.py`

## BotFather va guruh sozlamalari
- `/setprivacy` → **Disable** (o'lganlarni jim qilish uchun bot xabarlarni ko'rishi kerak)
- Botni guruhga qo'shing va **admin** qiling (xabarlarni o'chirish huquqi bilan)

## O'yin tartibi
1. Har bir o'yinchi botga shaxsiy chatda `/start` bosadi (bosmagan bo'lsa, qo'shilish tugmasi o'zi botga yo'naltiradi).
2. Bot guruhga qo'shiladi, guruhda `/game` yoki `/start_mafia` yuboriladi.
3. O'yinchilar «O'yinga qo'shilish» tugmasini bosadi.
4. **Faqat o'yinni yaratgan odam (boshlovchi)** «O'yinni boshlash»ni bosadi va faqat u `/stop_mafia` bilan to'xtata oladi.
5. Rollar botning shaxsiy chatiga yuboriladi (guruhdagi tugma botga olib boradi).

## Vaqtlar
Tun 30 soniya → Tong (muhokama) 30 soniya → Ovoz berish 20 soniya. (`config.py` da o'zgartiriladi)

## Rollar soni
| O'yinchilar | Mafiya | Doktor | Detektiv | Tinch aholi |
|---|---|---|---|---|
| 5–6 | 1 | 1 | 1 | qolganlari |
| 7–11 | 2 | 1 | 1 | qolganlari |
| 12–15 | 3 | 2 | 2 | 5–8 |
| 16–20 | 4 | 3 | 3 | 6–10 |

## Sozlamalar (`config.py`)
Vaqtlar, o'yinchilar soni, `REVEAL_ROLE_ON_DEATH`, `ADMINS_CAN_STOP`, `BOTS_ENABLED`, `BOTS_DISCLOSURE`.

## Tuzilma
`main.py` · `config.py` · `game_logic.py` (qoidalar, holat) · `game_flow.py` (tun/tong/ovoz tsikli) · `bot_players.py` (bot o'yinchilar) · `keyboards.py` · `texts.py` · `handlers/` (`lobby`, `night`, `vote`, `moderation`)
