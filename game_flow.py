"""O'yin jarayoni: tun -> kun -> ovoz berish tsikli (asyncio vazifasi)."""
from __future__ import annotations

import asyncio
import logging
import random
from typing import Optional

from aiogram import Bot
from aiogram.exceptions import TelegramAPIError
from aiogram.types import InlineKeyboardMarkup, Message

import bot_players
import config
import keyboards
import texts
from game_logic import (
    ACTION_CHECK,
    ACTION_HEAL,
    ACTION_KILL,
    Game,
    Phase,
    Role,
    Winner,
    manager,
)

logger = logging.getLogger(__name__)


# ---------- Xavfsiz yuborish / tahrirlash ----------
async def safe_send(bot: Bot, chat_id: int, text: str, **kwargs) -> Optional[Message]:
    try:
        return await bot.send_message(chat_id, text, **kwargs)
    except TelegramAPIError as e:
        logger.warning("Xabar yuborilmadi (%s): %s", chat_id, e)
        return None


async def dm(bot: Bot, game: Game, user_id: int, text: str, **kwargs) -> Optional[Message]:
    """Shaxsiy xabar yuboradi; bot o'yinchilarga hech narsa yuborilmaydi."""
    player = game.players.get(user_id)
    if player is None or player.is_bot:
        return None
    return await safe_send(bot, user_id, text, **kwargs)


async def safe_edit(
    bot: Bot,
    chat_id: int,
    message_id: int,
    text: str,
    reply_markup: Optional[InlineKeyboardMarkup] = None,
) -> None:
    try:
        await bot.edit_message_text(text, chat_id=chat_id, message_id=message_id, reply_markup=reply_markup)
    except TelegramAPIError as e:
        if "not modified" not in str(e):
            logger.warning("Xabar tahrirlanmadi (%s): %s", chat_id, e)


async def update_lobby(bot: Bot, game: Game) -> None:
    if game.phase == Phase.LOBBY and game.lobby_message_id:
        await safe_edit(
            bot, game.chat_id, game.lobby_message_id,
            texts.lobby_text(game), keyboards.lobby_kb(game.chat_id),
        )


async def lobby_timeout(bot: Bot, game: Game) -> None:
    """Ro'yxatdan o'tish uzoq davom etsa, o'yinni bekor qiladi."""
    await asyncio.sleep(config.LOBBY_TIMEOUT)
    if game.phase == Phase.LOBBY:
        game.phase = Phase.ENDED
        manager.remove(game)
        if game.lobby_message_id:
            await safe_edit(bot, game.chat_id, game.lobby_message_id, texts.LOBBY_EXPIRED)


# ---------- Asosiy tsikl ----------
async def run_game(bot: Bot, game: Game) -> None:
    try:
        await _start_game(bot, game)
        while True:
            game.day_number += 1

            await _night_phase(bot, game)
            winner = game.check_winner()
            if winner:
                await _finish(bot, game, winner)
                return

            await _discussion_phase(bot, game)

            await _voting_phase(bot, game)
            winner = game.check_winner()
            if winner:
                await _finish(bot, game, winner)
                return
    except asyncio.CancelledError:
        raise
    except Exception:
        logger.exception("O'yinda xatolik (chat_id=%s)", game.chat_id)
        await safe_send(bot, game.chat_id, texts.ERROR)
    finally:
        game.phase = Phase.ENDED
        manager.remove(game)


async def _start_game(bot: Bot, game: Game) -> None:
    game.assign_roles()
    me = await bot.me()
    await safe_send(
        bot, game.chat_id, texts.game_started(game),
        reply_markup=keyboards.open_bot_kb(me.username),
    )
    for p in game.players.values():
        await dm(bot, game, p.user_id, texts.role_message(p, game))
    await asyncio.sleep(5)


async def _night_phase(bot: Bot, game: Game) -> None:
    game.reset_night()
    game.phase = Phase.NIGHT
    await safe_send(bot, game.chat_id, texts.night_started(game.day_number))

    alive = game.alive_players()
    for p in alive:
        if p.role == Role.MAFIA:
            action, targets = ACTION_KILL, [x for x in alive if x.role != Role.MAFIA]
        elif p.role == Role.DOCTOR:
            action = ACTION_HEAL
            targets = [x for x in alive if x.user_id != game.last_healed.get(p.user_id)]
        elif p.role == Role.DETECTIVE:
            action, targets = ACTION_CHECK, [x for x in alive if x.user_id != p.user_id]
        else:
            continue
        if p.is_bot:
            continue
        msg = await safe_send(
            bot, p.user_id, texts.night_prompt(p, game),
            reply_markup=keyboards.night_kb(game.chat_id, action, targets),
        )
        if msg:
            game.night_messages[p.user_id] = msg.message_id

    night_bots = [
        asyncio.create_task(_bot_night_action(bot, game, p))
        for p in alive if p.is_bot and p.role != Role.CIVILIAN
    ]
    try:
        await asyncio.wait_for(game.night_done.wait(), timeout=config.NIGHT_SECONDS)
    except asyncio.TimeoutError:
        pass

    game.phase = Phase.DISCUSSION  # kech kelgan tugma bosishlari rad etiladi
    _cancel_tasks(night_bots)
    for uid, mid in list(game.night_messages.items()):
        await safe_edit(bot, uid, mid, "⌛ Vaqt tugadi — siz tanlov qilmadingiz.")
    game.night_messages.clear()

    result = game.resolve_night()
    await safe_send(bot, game.chat_id, texts.morning(result))
    if result.killed:
        await dm(bot, game, result.killed.user_id, "💀 Siz mafiya tomonidan o'ldirildingiz. Endi guruhda yoza olmaysiz.")


async def _discussion_phase(bot: Bot, game: Game) -> None:
    game.phase = Phase.DISCUSSION
    await safe_send(bot, game.chat_id, texts.discussion(game))
    await asyncio.sleep(config.DISCUSSION_SECONDS if game.alive_humans() else 3)


async def refresh_vote_message(bot: Bot, game: Game, final: bool = False) -> None:
    if not game.vote_message_id or (not final and game.phase != Phase.VOTING):
        return
    markup = None if final else keyboards.vote_kb(game.chat_id, game.alive_players(), game.vote_counts())
    await safe_edit(bot, game.chat_id, game.vote_message_id, texts.vote_text(game, final), markup)


async def _voting_phase(bot: Bot, game: Game) -> None:
    game.reset_votes()
    game.phase = Phase.VOTING
    msg = await safe_send(
        bot, game.chat_id, texts.vote_text(game),
        reply_markup=keyboards.vote_kb(game.chat_id, game.alive_players(), game.vote_counts()),
    )
    if msg:
        game.vote_message_id = msg.message_id

    vote_bots = [
        asyncio.create_task(_bot_vote(bot, game, p))
        for p in game.alive_players() if p.is_bot
    ]
    try:
        await asyncio.wait_for(game.vote_done.wait(), timeout=config.VOTING_SECONDS)
    except asyncio.TimeoutError:
        pass

    game.phase = Phase.DISCUSSION  # yangi ovozlar qabul qilinmaydi
    _cancel_tasks(vote_bots)
    await refresh_vote_message(bot, game, final=True)

    if not game.votes:
        await safe_send(bot, game.chat_id, texts.NO_VOTES)
        return
    counts = game.vote_counts()
    victim = game.resolve_votes()
    if victim is None:
        await safe_send(bot, game.chat_id, texts.TIE)
    else:
        await safe_send(bot, game.chat_id, texts.hanged(victim, counts[victim.user_id]))
        await dm(bot, game, victim.user_id, "⚖️ Sizni osishdi. Endi guruhda yoza olmaysiz.")


async def _finish(bot: Bot, game: Game, winner: Winner) -> None:
    game.phase = Phase.ENDED
    await safe_send(bot, game.chat_id, texts.game_over(game, winner))


# ---------- Bot o'yinchilar ----------
def _delay(game: Game, lo: float, hi: float) -> float:
    """Tirik odam bo'lmasa, bot o'yini tez o'tishi uchun kechikish qisqa bo'ladi."""
    if not game.alive_humans():
        return random.uniform(0.5, 2.0)
    return random.uniform(lo, max(lo + 1, hi))


def _cancel_tasks(tasks: list[asyncio.Task]) -> None:
    for t in tasks:
        if not t.done():
            t.cancel()


async def _bot_night_action(bot: Bot, game: Game, p) -> None:
    await asyncio.sleep(_delay(game, 3, config.NIGHT_SECONDS - 10))
    target = bot_players.choose_night_target(game, p)
    if target is None:
        return
    action = {Role.MAFIA: ACTION_KILL, Role.DOCTOR: ACTION_HEAL, Role.DETECTIVE: ACTION_CHECK}[p.role]
    if game.submit_night_action(p.user_id, action, target.user_id) is None and p.role == Role.MAFIA:
        for mate in game.alive_with_role(Role.MAFIA):
            if mate is not p:
                await dm(bot, game, mate.user_id, f"🔫 Sherigingiz {p.name} {target.name}ni tanladi.")


async def _bot_vote(bot: Bot, game: Game, p) -> None:
    await asyncio.sleep(_delay(game, 4, config.VOTING_SECONDS - 6))
    target = bot_players.choose_vote_target(game, p)
    if target and game.submit_vote(p.user_id, target.user_id) is None:
        await refresh_vote_message(bot, game)
