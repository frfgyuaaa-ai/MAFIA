"""O'yinning sof mantiqi (Telegram'dan mustaqil). State xotirada saqlanadi."""
from __future__ import annotations

import asyncio
import random
from collections import Counter
from dataclasses import dataclass, field
from enum import Enum
from html import escape
from typing import Optional

import config

# Tungi harakat kodlari
ACTION_KILL = "m"   # mafiya
ACTION_HEAL = "d"   # doktor
ACTION_CHECK = "s"  # detektiv


class Role(str, Enum):
    MAFIA = "mafia"
    DOCTOR = "doctor"
    DETECTIVE = "detective"
    CIVILIAN = "civilian"


class Phase(str, Enum):
    LOBBY = "lobby"
    STARTING = "starting"
    NIGHT = "night"
    DISCUSSION = "discussion"
    VOTING = "voting"
    ENDED = "ended"


class Winner(str, Enum):
    TOWN = "town"
    MAFIA = "mafia"


def role_distribution(n: int) -> tuple[int, int, int]:
    """O'yinchilar soniga qarab (mafiya, doktor, detektiv) sonini qaytaradi.
    Qolganlari tinch aholi.

      5-6   -> 1 mafiya, 1 doktor, 1 detektiv
      7-11  -> 2 mafiya, 1 doktor, 1 detektiv
      12-15 -> 3 mafiya, 2 doktor, 2 detektiv
      16-20 -> 4 mafiya, 3 doktor, 3 detektiv
    """
    if n <= 6:
        return 1, 1, 1
    if n <= 11:
        return 2, 1, 1
    if n <= 15:
        return 3, 2, 2
    return 4, 3, 3


@dataclass
class Player:
    user_id: int
    full_name: str
    role: Role = Role.CIVILIAN
    alive: bool = True
    is_bot: bool = False

    @property
    def name(self) -> str:
        return escape(self.full_name)

    @property
    def mention(self) -> str:
        # Hamma o'yinchi bir xil ko'rinishda chiqishi uchun oddiy qalin matn
        return f"<b>{escape(self.full_name)}</b>"


@dataclass
class NightResult:
    target: Optional[Player]
    killed: Optional[Player]
    saved: bool


@dataclass
class Game:
    chat_id: int
    creator_id: int
    creator_name: str = ""
    players: dict[int, Player] = field(default_factory=dict)
    phase: Phase = Phase.LOBBY
    day_number: int = 0
    lobby_message_id: Optional[int] = None

    # Tun holati (bir nechta doktor/detektiv bo'lishi mumkin)
    last_healed: dict[int, int] = field(default_factory=dict)      # doktor -> kecha davolagan odami
    mafia_votes: dict[int, int] = field(default_factory=dict)      # mafiya -> nishon
    doctor_targets: dict[int, int] = field(default_factory=dict)   # doktor -> davolanuvchi
    detective_targets: dict[int, int] = field(default_factory=dict)
    night_messages: dict[int, int] = field(default_factory=dict)   # user_id -> DM message_id
    night_done: asyncio.Event = field(default_factory=asyncio.Event)

    # Ovoz berish holati
    votes: dict[int, int] = field(default_factory=dict)  # ovoz beruvchi -> nomzod
    vote_message_id: Optional[int] = None
    vote_done: asyncio.Event = field(default_factory=asyncio.Event)

    # Texnik
    task: Optional[asyncio.Task] = None
    lobby_task: Optional[asyncio.Task] = None
    last_warn: dict[int, float] = field(default_factory=dict)

    # ---------- O'yinchilar ----------
    def alive_players(self) -> list[Player]:
        return [p for p in self.players.values() if p.alive]

    def alive_with_role(self, role: Role) -> list[Player]:
        return [p for p in self.alive_players() if p.role == role]

    def alive_humans(self) -> list[Player]:
        return [p for p in self.alive_players() if not p.is_bot]

    def assign_roles(self) -> None:
        n = len(self.players)
        mafia, doctors, detectives = role_distribution(n)
        civilians = max(0, n - mafia - doctors - detectives)
        roles = (
            [Role.MAFIA] * mafia
            + [Role.DOCTOR] * doctors
            + [Role.DETECTIVE] * detectives
            + [Role.CIVILIAN] * civilians
        )
        random.shuffle(roles)
        for player, role in zip(self.players.values(), roles):
            player.role = role

    # ---------- Tun ----------
    def reset_night(self) -> None:
        self.mafia_votes = {}
        self.doctor_targets = {}
        self.detective_targets = {}
        self.night_messages = {}
        self.night_done = asyncio.Event()

    def submit_night_action(self, user_id: int, action: str, target_id: int) -> Optional[str]:
        """Muvaffaqiyatli bo'lsa None, aks holda xato matnini qaytaradi."""
        if self.phase != Phase.NIGHT:
            return "Tun allaqachon tugagan."
        player = self.players.get(user_id)
        if not player or not player.alive:
            return "Siz o'yinda emassiz yoki o'lgansiz."
        target = self.players.get(target_id)
        if not target or not target.alive:
            return "Bu o'yinchi tirik emas."

        if action == ACTION_KILL:
            if player.role != Role.MAFIA:
                return "Sizda bunday imkoniyat yo'q."
            if user_id in self.mafia_votes:
                return "Siz allaqachon tanlov qilgansiz."
            if target.role == Role.MAFIA:
                return "O'z sherigingizni otib bo'lmaydi."
            self.mafia_votes[user_id] = target_id
        elif action == ACTION_HEAL:
            if player.role != Role.DOCTOR:
                return "Sizda bunday imkoniyat yo'q."
            if user_id in self.doctor_targets:
                return "Siz allaqachon tanlov qilgansiz."
            if target_id == self.last_healed.get(user_id):
                return "Bu o'yinchini ketma-ket ikki kecha davolay olmaysiz."
            self.doctor_targets[user_id] = target_id
        elif action == ACTION_CHECK:
            if player.role != Role.DETECTIVE:
                return "Sizda bunday imkoniyat yo'q."
            if user_id in self.detective_targets:
                return "Siz allaqachon tanlov qilgansiz."
            if target_id == user_id:
                return "O'zingizni tekshira olmaysiz."
            self.detective_targets[user_id] = target_id
        else:
            return "Noma'lum harakat."

        if self.all_night_actions_done():
            self.night_done.set()
        return None

    def all_night_actions_done(self) -> bool:
        return (
            all(p.user_id in self.mafia_votes for p in self.alive_with_role(Role.MAFIA))
            and all(p.user_id in self.doctor_targets for p in self.alive_with_role(Role.DOCTOR))
            and all(p.user_id in self.detective_targets for p in self.alive_with_role(Role.DETECTIVE))
        )

    def resolve_night(self) -> NightResult:
        target_id: Optional[int] = None
        if self.mafia_votes:
            counts = Counter(self.mafia_votes.values())
            top = max(counts.values())
            target_id = random.choice([t for t, c in counts.items() if c == top])

        healed = set(self.doctor_targets.values())
        # Tun o'tkazib yuborgan doktorning cheklovi bekor bo'ladi
        self.last_healed = dict(self.doctor_targets)

        target = self.players.get(target_id) if target_id is not None else None
        killed, saved = None, False
        if target:
            if target_id in healed:
                saved = True
            else:
                target.alive = False
                killed = target
        return NightResult(target=target, killed=killed, saved=saved)

    # ---------- Ovoz berish ----------
    def reset_votes(self) -> None:
        self.votes = {}
        self.vote_message_id = None
        self.vote_done = asyncio.Event()

    def submit_vote(self, voter_id: int, target_id: int) -> Optional[str]:
        if self.phase != Phase.VOTING:
            return "Ovoz berish tugagan."
        voter = self.players.get(voter_id)
        if not voter or not voter.alive:
            return "Faqat tirik o'yinchilar ovoz bera oladi."
        target = self.players.get(target_id)
        if not target or not target.alive:
            return "Bu o'yinchi tirik emas."
        if voter_id == target_id:
            return "O'zingizga ovoz bera olmaysiz."
        if voter_id in self.votes:
            return "Siz allaqachon ovoz bergansiz."
        self.votes[voter_id] = target_id
        if len(self.votes) >= len(self.alive_players()):
            self.vote_done.set()
        return None

    def vote_counts(self) -> Counter:
        return Counter(self.votes.values())

    def resolve_votes(self) -> Optional[Player]:
        """Eng ko'p ovoz olgan o'yinchi osiladi. Ovozlar teng bo'lsa — hech kim."""
        counts = self.vote_counts()
        if not counts:
            return None
        top = max(counts.values())
        leaders = [t for t, c in counts.items() if c == top]
        if len(leaders) != 1:
            return None
        victim = self.players[leaders[0]]
        victim.alive = False
        return victim

    # ---------- G'alaba ----------
    def check_winner(self) -> Optional[Winner]:
        mafia = len(self.alive_with_role(Role.MAFIA))
        others = len(self.alive_players()) - mafia
        if mafia == 0:
            return Winner.TOWN
        if mafia >= others:
            return Winner.MAFIA
        return None


class GameManager:
    """Bir nechta guruhdagi o'yinlarni mustaqil boshqaradi."""

    def __init__(self) -> None:
        self.games: dict[int, Game] = {}
        self.user_games: dict[int, int] = {}  # user_id -> chat_id

    def get(self, chat_id: int) -> Optional[Game]:
        return self.games.get(chat_id)

    def create(self, chat_id: int, creator_id: int, creator_name: str = "") -> Game:
        game = Game(chat_id=chat_id, creator_id=creator_id, creator_name=creator_name)
        self.games[chat_id] = game
        return game

    def remove(self, game: Game) -> None:
        if self.games.get(game.chat_id) is game:
            del self.games[game.chat_id]
        for uid in list(game.players):
            if self.user_games.get(uid) == game.chat_id:
                del self.user_games[uid]

    def can_join(self, game: Game, user_id: int) -> Optional[str]:
        if game.phase != Phase.LOBBY:
            return "Ro'yxatdan o'tish yakunlangan."
        if user_id in game.players:
            return "Siz allaqachon o'yinga qo'shilgansiz."
        other = self.user_games.get(user_id)
        if other is not None and other != game.chat_id:
            return "Siz boshqa guruhdagi o'yinda qatnashyapsiz."
        if len(game.players) >= config.MAX_PLAYERS:
            return f"O'yin to'lgan (maksimum {config.MAX_PLAYERS} kishi)."
        return None

    def join(self, game: Game, user_id: int, full_name: str) -> Optional[str]:
        err = self.can_join(game, user_id)
        if err:
            return err
        game.players[user_id] = Player(user_id=user_id, full_name=full_name)
        self.user_games[user_id] = game.chat_id
        return None


manager = GameManager()
