"""Ro'yxatdan o'tish: /game, qo'shilish, boshlash (faqat boshlovchi), to'xtatish, deep-link."""
import asyncio

from aiogram import Bot, F, Router
from aiogram.exceptions import TelegramBadRequest, TelegramForbiddenError
from aiogram.filters import (
    ADMINISTRATOR,
    IS_NOT_MEMBER,
    MEMBER,
    ChatMemberUpdatedFilter,
    Command,
    CommandObject,
    CommandStart,
)
from aiogram.types import CallbackQuery, ChatMemberUpdated, Message

import bot_players
import config
import keyboards
import texts
from game_flow import lobby_timeout, run_game, safe_edit, safe_send, update_lobby
from game_logic import Game, Phase, manager

router = Router(name="lobby")
GROUP = F.chat.type.in_({"group", "supergroup"})
PRIVATE = F.chat.type == "private"


async def _can_stop(bot: Bot, game: Game, user_id: int) -> bool:
    """To'xtatish: faqat boshlovchi (ADMINS_CAN_STOP yoqilgan bo'lsa, adminlar ham)."""
    if user_id == game.creator_id:
        return True
    if not config.ADMINS_CAN_STOP:
        return False
    try:
        member = await bot.get_chat_member(game.chat_id, user_id)
    except (TelegramBadRequest, TelegramForbiddenError):
        return False
    return member.status in ("creator", "administrator")


# ---------- Bot guruhga qo'shilganda ----------
@router.my_chat_member(ChatMemberUpdatedFilter(IS_NOT_MEMBER >> (MEMBER | ADMINISTRATOR)), GROUP)
async def bot_added_to_group(event: ChatMemberUpdated, bot: Bot) -> None:
    await safe_send(bot, event.chat.id, texts.GROUP_WELCOME)


# ---------- Buyruqlar ----------
@router.message(Command("game", "start_mafia"), GROUP)
async def cmd_game(message: Message, bot: Bot) -> None:
    if manager.get(message.chat.id):
        await message.reply(texts.GAME_EXISTS)
        return
    game = manager.create(message.chat.id, message.from_user.id, message.from_user.full_name)
    msg = await message.answer(texts.lobby_text(game), reply_markup=keyboards.lobby_kb(game.chat_id))
    game.lobby_message_id = msg.message_id
    game.lobby_task = asyncio.create_task(lobby_timeout(bot, game))


@router.message(Command("game", "start_mafia"), PRIVATE)
async def cmd_game_private(message: Message) -> None:
    await message.answer(texts.GROUP_ONLY)


@router.message(Command("stop_mafia"), GROUP)
async def cmd_stop(message: Message, bot: Bot) -> None:
    game = manager.get(message.chat.id)
    if not game:
        await message.reply(texts.NO_GAME)
        return
    if not await _can_stop(bot, game, message.from_user.id):
        await message.reply(texts.ONLY_HOST_STOP)
        return
    was_lobby = game.phase == Phase.LOBBY
    game.phase = Phase.ENDED
    manager.remove(game)
    for t in (game.task, game.lobby_task):
        if t and not t.done():
            t.cancel()
    if was_lobby and game.lobby_message_id:
        await safe_edit(bot, game.chat_id, game.lobby_message_id, texts.GAME_STOPPED)
    await message.answer(texts.GAME_STOPPED)


# ---------- /start (shaxsiy chat) ----------
@router.message(CommandStart(deep_link=True), PRIVATE)
async def start_deeplink(message: Message, command: CommandObject, bot: Bot) -> None:
    arg = command.args or ""
    if not arg.startswith("join_"):
        await message.answer(texts.WELCOME)
        return
    try:
        chat_id = int(arg[len("join_"):])
    except ValueError:
        await message.answer(texts.WELCOME)
        return

    game = manager.get(chat_id)
    if not game or game.phase != Phase.LOBBY:
        await message.answer(texts.JOIN_NOT_FOUND)
        return
    user = message.from_user
    err = manager.join(game, user.id, user.full_name)
    if err:
        await message.answer(f"❗ {err}")
        return
    try:
        chat = await bot.get_chat(chat_id)
        title = chat.title
    except TelegramBadRequest:
        title = None
    await message.answer(texts.joined_dm(title))
    await update_lobby(bot, game)


@router.message(CommandStart(), PRIVATE)
async def start_plain(message: Message) -> None:
    await message.answer(texts.WELCOME)


# ---------- Tugmalar ----------
@router.callback_query(F.data.startswith("lobby:join:"))
async def cb_join(call: CallbackQuery, bot: Bot) -> None:
    chat_id = int(call.data.split(":")[2])
    game = manager.get(chat_id)
    if not game or game.phase != Phase.LOBBY:
        await call.answer("Ro'yxatdan o'tish yakunlangan.", show_alert=True)
        return

    user = call.from_user
    err = manager.can_join(game, user.id)
    if err:
        await call.answer(err, show_alert=True)
        return

    # Foydalanuvchi botga /start bosganmi? — DM yuborib tekshiramiz.
    title = call.message.chat.title if call.message else None
    try:
        await bot.send_message(user.id, texts.joined_dm(title))
    except (TelegramForbiddenError, TelegramBadRequest):
        me = await bot.me()
        await call.answer(url=f"https://t.me/{me.username}?start=join_{chat_id}")
        return

    err = manager.join(game, user.id, user.full_name)  # await'dan keyin qayta tekshiriladi
    if err:
        await call.answer(err, show_alert=True)
        return
    await call.answer("✅ Siz o'yinga qo'shildingiz!")
    await update_lobby(bot, game)


@router.callback_query(F.data.startswith("lobby:start:"))
async def cb_start(call: CallbackQuery, bot: Bot) -> None:
    chat_id = int(call.data.split(":")[2])
    game = manager.get(chat_id)
    if not game or game.phase != Phase.LOBBY:
        await call.answer("O'yin allaqachon boshlangan yoki bekor qilingan.", show_alert=True)
        return
    if call.from_user.id != game.creator_id:  # faqat boshlovchi
        await call.answer(texts.ONLY_HOST_START, show_alert=True)
        return
    if not game.players:
        await call.answer(texts.NEED_PLAYER, show_alert=True)
        return
    if len(game.players) < config.MIN_PLAYERS and not config.BOTS_ENABLED:
        await call.answer(texts.NOT_ENOUGH, show_alert=True)
        return

    await call.answer()
    game.phase = Phase.STARTING
    if config.BOTS_ENABLED and len(game.players) < config.MIN_PLAYERS:
        bot_players.add_bots(game, config.MIN_PLAYERS - len(game.players))
    if game.lobby_task and not game.lobby_task.done():
        game.lobby_task.cancel()
    if game.lobby_message_id:
        await safe_edit(bot, chat_id, game.lobby_message_id, texts.STARTING)
    game.task = asyncio.create_task(run_game(bot, game))
