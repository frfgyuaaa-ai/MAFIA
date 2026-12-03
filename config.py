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
NIGHT_SECONDS: int = 35
DISCUSSION_SECONDS: int = 60
VOTING_SECONDS: int = 30
LOBBY_TIMEOUT: int = 600  # ro'yxatdan o'tish bosqichi 10 daqiqadan keyin bekor bo'ladi

# --- Sozlamalar ---
# True  -> o'lgan o'yinchining roli darhol e'lon qilinadi
# False -> rol o'yin oxirigacha sir saqlanadi
REVEAL_ROLE_ON_DEATH: bool = True
