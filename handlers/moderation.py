"""O'lgan o'yinchilarning guruhdagi xabarlarini o'chirish."""
import time

from aiogram import Bot, F, Router
from aiogram.exceptions import TelegramAPIError
from aiogram.types import Message

import texts
from game_flow import safe_send
from game_logic import Phase, manager

router = Router(name="moderation")
WARN_COOLDOWN = 30  # soniya


@router.message(F.chat.type.in_({"group", "supergroup"}))
async def delete_dead_messages(message: Message, bot: Bot) -> None:
    game = manager.get(message.chat.id)
    if not game or not message.from_user:
        return
    if game.phase in (Phase.LOBBY, Phase.STARTING, Phase.ENDED):
        return
    player = game.players.get(message.from_user.id)
    if not player or player.alive:
        return

    try:
        await message.delete()  # bot admin bo'lmasa, xato beradi — e'tiborsiz qoldiramiz
    except TelegramAPIError:
        return

    now = time.monotonic()
    if now - game.last_warn.get(player.user_id, 0) >= WARN_COOLDOWN:
        game.last_warn[player.user_id] = now
        await safe_send(bot, game.chat_id, texts.DEAD_WARNING.format(mention=player.mention))
