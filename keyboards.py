"""Inline klaviaturalar."""
from collections import Counter
from typing import Iterable

from aiogram.types import InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from game_logic import Player


def lobby_kb(chat_id: int) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(text="➕ O'yinga qo'shilish", callback_data=f"lobby:join:{chat_id}")
    b.button(text="▶️ O'yinni boshlash", callback_data=f"lobby:start:{chat_id}")
    b.adjust(1)
    return b.as_markup()


def night_kb(chat_id: int, action: str, targets: Iterable[Player]) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    for p in targets:
        b.button(text=p.full_name, callback_data=f"night:{chat_id}:{action}:{p.user_id}")
    b.adjust(2)
    return b.as_markup()


def vote_kb(chat_id: int, players: Iterable[Player], counts: Counter) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    for p in players:
        c = counts.get(p.user_id, 0)
        label = f"{p.full_name} ({c})" if c else p.full_name
        b.button(text=label, callback_data=f"vote:{chat_id}:{p.user_id}")
    b.adjust(2)
    return b.as_markup()


def open_bot_kb(bot_username: str) -> InlineKeyboardMarkup:
    """O'yin boshlanganda guruhda chiqadi: botning shaxsiy chatiga olib boradi."""
    import texts

    b = InlineKeyboardBuilder()
    b.button(text=texts.OPEN_BOT_BUTTON, url=f"https://t.me/{bot_username}")
    return b.as_markup()
