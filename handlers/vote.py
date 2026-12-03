"""Guruhdagi ovoz berish tugmalari."""
from aiogram import Bot, F, Router
from aiogram.types import CallbackQuery

from game_flow import refresh_vote_message
from game_logic import manager

router = Router(name="vote")


@router.callback_query(F.data.startswith("vote:"))
async def on_vote(call: CallbackQuery, bot: Bot) -> None:
    try:
        _, chat_id, target_id = call.data.split(":")
        chat_id, target_id = int(chat_id), int(target_id)
    except ValueError:
        await call.answer("Noto'g'ri so'rov.", show_alert=True)
        return

    game = manager.get(chat_id)
    if not game:
        await call.answer("O'yin topilmadi.", show_alert=True)
        return

    err = game.submit_vote(call.from_user.id, target_id)
    if err:
        await call.answer(err, show_alert=True)
        return

    await call.answer("✅ Ovozingiz qabul qilindi")
    await refresh_vote_message(bot, game)
