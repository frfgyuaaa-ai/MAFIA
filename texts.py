"""Barcha o'zbekcha matnlar bir joyda."""
from __future__ import annotations

import config
from game_logic import Game, NightResult, Player, Role, Winner

ROLE_NAMES = {
    Role.MAFIA: "🔫 Mafiya",
    Role.DOCTOR: "👨‍⚕️ Doktor",
    Role.DETECTIVE: "🕵️ Detektiv",
    Role.CIVILIAN: "👤 Tinch aholi",
}

ROLE_DESCRIPTIONS = {
    Role.MAFIA: "Vazifangiz: har tuni bitta o'yinchini otish. Kunduzi o'zingizni tinch aholidek tutib, osilishdan qoching.",
    Role.DOCTOR: "Vazifangiz: har tuni bitta o'yinchini (o'zingizni ham) davolash. Bir odamni ketma-ket ikki kecha davolay olmaysiz.",
    Role.DETECTIVE: "Vazifangiz: har tuni bitta o'yinchini tekshirish va uning Mafiya yoki Tinch aholi ekanini bilish.",
    Role.CIVILIAN: "Vazifangiz: kunduzi muhokamada qatnashib, mafiyani topish va osish uchun ovoz berish.",
}

# ---------- Umumiy ----------
WELCOME = (
    "👋 Salom! Men <b>Mafiya</b> o'yini botiman.\n\n"
    "Meni guruhga qo'shing (imkon bo'lsa admin qiling) va guruhda "
    "<code>/game</code> buyrug'ini yuboring."
)
GROUP_ONLY = "Bu buyruq faqat guruhlarda ishlaydi."
GAME_EXISTS = "Bu guruhda o'yin allaqachon mavjud. To'xtatish uchun: /stop_mafia"
NO_GAME = "Bu guruhda faol o'yin yo'q."
ONLY_ADMIN = "Faqat o'yin yaratuvchisi yoki guruh adminlari bunday qila oladi."
NOT_ENOUGH = f"❗ O'yinni boshlash uchun kamida {config.MIN_PLAYERS} ta o'yinchi kerak."
LOBBY_EXPIRED = "⌛ Ro'yxatdan o'tish vaqti tugadi, o'yin bekor qilindi."
GAME_STOPPED = "🛑 O'yin to'xtatildi."
ERROR = "⚠️ Kutilmagan xatolik yuz berdi, o'yin to'xtatildi."
STARTING = "🎬 <b>O'yin boshlanmoqda...</b>\nRollar shaxsiy xabarlarda yuborilmoqda."
JOIN_NOT_FOUND = "Bu o'yin topilmadi yoki ro'yxatdan o'tish yakunlangan."
DEAD_WARNING = "🤫 {mention}, o'lganlar gapira olmaydi! Xabaringiz o'chirildi."


def lobby_text(game: Game) -> str:
    lines = [
        "🎭 <b>MAFIYA O'YINI</b>",
        "",
        "Qo'shilish uchun pastdagi tugmani bosing.",
        f"Kamida <b>{config.MIN_PLAYERS}</b> ta, ko'pi bilan {config.MAX_PLAYERS} ta o'yinchi.",
        "",
        f"👥 <b>O'yinchilar ({len(game.players)}):</b>",
    ]
    if game.players:
        lines += [f"{i}. {p.mention}" for i, p in enumerate(game.players.values(), 1)]
    else:
        lines.append("— hozircha hech kim yo'q —")
    return "\n".join(lines)


def joined_dm(chat_title: str | None) -> str:
    where = f"<b>{chat_title}</b> guruhidagi" if chat_title else "guruhdagi"
    return f"✅ Siz {where} Mafiya o'yiniga qo'shildingiz.\nO'yin boshlanganda rolingiz shu yerga yuboriladi."


def role_message(player: Player, game: Game) -> str:
    text = (
        "🎭 <b>O'yin boshlandi!</b>\n\n"
        f"Sizning rolingiz: <b>{ROLE_NAMES[player.role]}</b>\n\n"
        f"{ROLE_DESCRIPTIONS[player.role]}"
    )
    if player.role == Role.MAFIA:
        mates = [p.mention for p in game.players.values() if p.role == Role.MAFIA and p is not player]
        if mates:
            text += "\n\n🤝 Sheriklaringiz: " + ", ".join(mates)
    return text


def game_started(game: Game) -> str:
    n = len(game.players)
    mafia = sum(1 for p in game.players.values() if p.role == Role.MAFIA)
    civ = n - mafia - 2
    return (
        f"🎬 <b>O'yin boshlandi!</b> Ishtirokchilar: {n} kishi\n\n"
        f"🔫 Mafiya: {mafia}\n👨‍⚕️ Doktor: 1\n🕵️ Detektiv: 1\n👤 Tinch aholi: {civ}\n\n"
        "Rollar shaxsiy xabarlarda yuborildi. Botning shaxsiy chatini tekshiring!"
    )


# ---------- Tun ----------
def night_started(day: int) -> str:
    return (
        f"🌙 <b>{day}-tun boshlandi.</b>\n\n"
        "Tun boshlandi, shahar uyquga ketdi...\n"
        f"Maxsus rollar shaxsiy xabarlarda tanlov qilmoqda ({config.NIGHT_SECONDS} soniya)."
    )


def night_prompt(player: Player, game: Game) -> str:
    sec = config.NIGHT_SECONDS
    if player.role == Role.MAFIA:
        text = f"🌙 <b>Tun!</b> Kimni otamiz? ({sec} soniya)"
        mates = [p.mention for p in game.alive_with_role(Role.MAFIA) if p is not player]
        if mates:
            text += "\n🤝 Tirik sheriklar: " + ", ".join(mates)
            text += "\nHar bir mafiya o'z tanlovini qiladi, ko'pchilik ovozi bilan qaror qilinadi."
        return text
    if player.role == Role.DOCTOR:
        text = f"🌙 <b>Tun!</b> Kimni davolaysiz? ({sec} soniya)"
        if game.last_healed is not None and game.last_healed in game.players:
            text += f"\n⚠️ {game.players[game.last_healed].name}ni bu kecha davolay olmaysiz."
        return text
    return f"🌙 <b>Tun!</b> Kimni tekshirasiz? ({sec} soniya)"


def death_text(player: Player) -> str:
    if config.REVEAL_ROLE_ON_DEATH:
        return f"{player.mention} (<b>{ROLE_NAMES[player.role]}</b>)"
    return player.mention


def morning(result: NightResult) -> str:
    if result.killed:
        body = f"Kecha mafiya {death_text(result.killed)}ni o'ldirdi. 💀"
    elif result.saved:
        body = "Mafiya kimnidir o'ldirmoqchi bo'ldi, lekin Doktor o'z vaqtida yetib keldi — hech kim o'lmadi! 💊"
    else:
        body = "Kecha tinch o'tdi, hech kim o'lmadi."
    return f"☀️ <b>Tong otdi!</b>\n\n{body}"


# ---------- Kun ----------
def discussion(game: Game) -> str:
    alive = "\n".join(f"• {p.mention}" for p in game.alive_players())
    return (
        f"💬 <b>Muhokama boshlandi</b> ({config.DISCUSSION_SECONDS} soniya)\n\n"
        "Mafiya kim ekanini toping!\n\n"
        f"<b>Tirik o'yinchilar ({len(game.alive_players())}):</b>\n{alive}"
    )


def vote_text(game: Game, final: bool = False) -> str:
    title = "🗳 <b>Ovoz berish yakunlandi</b>" if final else (
        f"🗳 <b>Ovoz berish!</b> Kimni osamiz? ({config.VOTING_SECONDS} soniya)"
    )
    lines = [title, ""]
    if game.votes:
        lines.append("<b>Ovozlar:</b>")
        for voter_id, target_id in game.votes.items():
            lines.append(f"• {game.players[voter_id].name} ➜ {game.players[target_id].name}")
    else:
        lines.append("Hozircha ovoz berilmadi.")
    waiting = [p.name for p in game.alive_players() if p.user_id not in game.votes]
    if waiting and not final:
        lines += ["", "⏳ Kutilmoqda: " + ", ".join(waiting)]
    return "\n".join(lines)


def hanged(player: Player, votes: int) -> str:
    return f"⚖️ Xalq qarori: {death_text(player)} <b>{votes}</b> ovoz bilan osildi."


NO_VOTES = "⚖️ Hech kim ovoz bermadi — bugun hech kim osilmadi."
TIE = "⚖️ Ovozlar teng bo'ldi — bugun hech kim osilmadi."


def game_over(game: Game, winner: Winner) -> str:
    title = (
        "🏆 <b>Tinch aholi g'alaba qozondi!</b>"
        if winner == Winner.TOWN
        else "🔫 <b>Mafiya g'alaba qozondi!</b>"
    )
    lines = [title, "", "<b>Barcha rollar:</b>"]
    for p in game.players.values():
        status = "tirik" if p.alive else "o'lgan"
        lines.append(f"• {p.mention} — {ROLE_NAMES[p.role]} ({status})")
    lines += ["", "Yangi o'yin uchun: /game"]
    return "\n".join(lines)
