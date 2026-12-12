"""Bot o'yinchilar: odam yetmaganda o'yinni to'ldiradi va tasodifiy o'ynaydi."""
from __future__ import annotations

import random
from typing import Optional

from game_logic import Game, Player, Role

# Oddiy foydalanuvchi ismlariga o'xshash turli ko'rinishdagi ismlar
NAMES = [
    "Jasur", "Dilshod", "Sardor", "Bekzod", "Otabek", "Sherzod", "Aziz", "Javohir",
    "Nodir", "Rustam", "Akmal", "Shaxzod", "Umid", "Farhod", "Anvar", "Timur", "Eldor",
    "Madina", "Dilnoza", "Malika", "Nigora", "Zilola", "Sevara", "Gulnoza", "Feruza",
    "Kamola", "Nilufar", "Aziza", "Dildora", "Lola",
    "Jasur Karimov", "Dilshod K.", "Madina 🌸", "sardor_07", "Otabek ⚡", "Nodira",
    "Bobur", "Sanjar", "Ulugbek", "Iroda ✨", "Behzod_uz", "Shahzoda", "Aziz.M",
    "Laziz", "Oybek", "Mohira", "Jahongir", "Zafar", "Sitora", "Doniyor",
]


def add_bots(game: Game, count: int) -> list[Player]:
    """O'yinga `count` ta bot qo'shadi. Bot id'lari manfiy — haqiqiy id'lar bilan to'qnashmaydi."""
    taken = {p.full_name.lower() for p in game.players.values()}
    pool = [n for n in NAMES if n.lower() not in taken]
    random.shuffle(pool)
    added: list[Player] = []
    for i in range(count):
        name = pool[i] if i < len(pool) else f"User{random.randint(1000, 9999)}"
        uid = -(sum(1 for p in game.players.values() if p.is_bot) + 1)
        player = Player(user_id=uid, full_name=name, is_bot=True)
        game.players[uid] = player
        added.append(player)
    return added


def choose_night_target(game: Game, p: Player) -> Optional[Player]:
    alive = game.alive_players()
    if p.role == Role.MAFIA:
        candidates = [x for x in alive if x.role != Role.MAFIA]
    elif p.role == Role.DOCTOR:
        candidates = [x for x in alive if x.user_id != game.last_healed.get(p.user_id)]
    elif p.role == Role.DETECTIVE:
        candidates = [x for x in alive if x.user_id != p.user_id]
    else:
        return None
    return random.choice(candidates) if candidates else None


def choose_vote_target(game: Game, p: Player) -> Optional[Player]:
    candidates = [x for x in game.alive_players() if x.user_id != p.user_id]
    if p.role == Role.MAFIA:  # mafiya bot o'z sheriklariga ovoz bermaydi
        candidates = [x for x in candidates if x.role != Role.MAFIA]
    return random.choice(candidates) if candidates else None
