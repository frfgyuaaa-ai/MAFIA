"""Bot sozlamalari. Tokenni .env fayl yoki muhit o'zgaruvchisidan oladi."""
import os

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:  # python-dotenv o'rnatilmagan bo'lsa ham ishlayveradi
    pass

BOT_TOKEN: str = os.getenv("BOT_TOKEN", "")

# --- O'yinchilar soni ---
MIN_PLAYERS: int = 5
MAX_PLAYERS: int = 20

# --- Bosqich vaqtlari (soniyada) ---
NIGHT_SECONDS: int = 30        # tun: mafiya, doktor, detektiv tanlaydi
DISCUSSION_SECONDS: int = 30   # tong: muhokama
VOTING_SECONDS: int = 20       # ovoz berish
LOBBY_TIMEOUT: int = 600       # ro'yxatdan o'tish 10 daqiqadan keyin bekor bo'ladi

# --- Boshqaruv ---
# O'yinni faqat uni yaratgan odam (boshlovchi) boshlay va to'xtata oladi.
# True qilinsa, guruh adminlari ham to'xtata oladi (boshlovchi o'yinni tashlab ketgan holatlar uchun).
ADMINS_CAN_STOP: bool = False

# --- Sozlamalar ---
# True  -> o'lgan o'yinchining roli darhol e'lon qilinadi
# False -> rol o'yin oxirigacha sir saqlanadi
REVEAL_ROLE_ON_DEATH: bool = True

# --- Bot o'yinchilar ---
# Odam yetishmasa, o'yin boshlanganda bo'sh o'rinlar bot o'yinchilar bilan to'ldiriladi.
BOTS_ENABLED: bool = True
# True bo'lsa, ro'yxatdan o'tish xabarida bot o'yinchilar bo'lishi mumkinligi haqida umumiy eslatma chiqadi.
BOTS_DISCLOSURE: bool = True
