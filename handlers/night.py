"""Tungi harakatlar (shaxsiy chatdagi tugmalar)."""
from aiogram import Bot, F, Router
from aiogram.types import CallbackQuery

from game_flow import safe_edit, safe_send
from game_logic import ACTION_CHECK, ACTION_HEAL, ACTION_KILL, Role, manager

router = Router(name="night")


@router.callback_query(F.data.startswith("night:"))
async def on_night_action(call: CallbackQuery, bot: Bot) -> None:
    try:
        _, chat_id, action, target_id = call.data.split(":")
        chat_id, target_id = int(chat_id), int(target_id)
    except ValueError:
        await call.answer("Noto'g'ri so'rov.", show_alert=True)
        return

    game = manager.get(chat_id)
    if not game:
        await call.answer("O'yin topilmadi.", show_alert=True)
        return

    uid = call.from_user.id
    err = game.submit_night_action(uid, action, target_id)
    if err:
        await call.answer(err, show_alert=True)
        return

    player, target = game.players[uid], game.players[target_id]
    if action == ACTION_KILL:
        text = f"🔫 Siz {target.name}ni otishni tanladingiz."
        for mate in game.alive_with_role(Role.MAFIA):
            if mate.user_id != uid and not mate.is_bot:
                await safe_send(bot, mate.user_id, f"🔫 Sherigingiz {player.name} {target.name}ni tanladi.")
    elif action == ACTION_HEAL:
        text = f"💊 Siz {target.name}ni davolashni tanladingiz."
    else:
        verdict = "🔫 <b>MAFIYA</b>" if target.role == Role.MAFIA else "👤 <b>Tinch aholi</b>"
        text = f"🔎 Tekshiruv natijasi: {target.name} — {verdict}"

    game.night_messages.pop(uid, None)
    if call.message:
        await safe_edit(bot, call.message.chat.id, call.message.message_id, text)
    await call.answer("✅ Tanlov qabul qilindi")
