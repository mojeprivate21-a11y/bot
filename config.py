import os
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("DISCORD_TOKEN", "")
GUILD_IDS = [
    int(x.strip())
    for x in os.getenv("GUILD_IDS", "").split(",")
    if x.strip().isdigit()
]

DEFAULT_GUILD_CONFIG = {
    "verify_channel_id": 1583120012497912000,
    "results_channel_id": 1583120853787345018,
    "suggestions_channel_id": 1583132558559019048,
    "logs_channel_id": 1585246921344290918,
    "ticket_logs_channel_id": 1585247152291192853,
    "media_changelog_channel_id": 1583519167770787960,
    "media_recruit_category_id": 1581475322358923364,
    "player_role_id": 1583159953537892434,
    "ticket_support_role_id": 1583220498597154986,
    "media_roles_order": [
        1583490950934569000,  # Mini Media
        1583490913156473053,  # Media
        1583490785670594712,  # Twórca
    ],
    "media_channels": {
        "minimedie": 1581645798255493240,
        "media": 1581645819386400798,
        "tworca": 1581645868900028538,
    },
}

# Nadpisania dla konkretnych serwerów (podmień ID na realne z drugiego Discorda)
GUILD_CONFIG: dict[int, dict] = {
    # 111111111111111111: {
    #     "verify_channel_id": ...,
    #     "logs_channel_id": ...,
    # },
    # 222222222222222222: {
    #     "media_changelog_channel_id": ...,
    # },
}


def get_guild_cfg(guild_id: int) -> dict:
    merged = dict(DEFAULT_GUILD_CONFIG)
    override = GUILD_CONFIG.get(guild_id)
    if override:
        for k, v in override.items():
            if isinstance(v, dict) and isinstance(merged.get(k), dict):
                merged[k] = {**merged[k], **v}
            else:
                merged[k] = v
    return merged


TICKET_CATEGORIES = {
    "niesluszny_ban": {
        "label": "Niesłuszny ban",
        "category_id": 1583228919316746271,
        "questions": ["Nick", "Opisz sytuację"],
    },
    "zglos_gracza": {
        "label": "Zgłoś gracza",
        "category_id": 1583229693434273952,
        "questions": ["Twój nick", "Nick osoby którą zgłaszasz", "Opisz sytuację", "Posiadasz dowód"],
    },
    "backup": {
        "label": "Backup",
        "category_id": 1583229749432684574,
        "questions": ["Nick", "Opisz sytuację", "Posiadasz dowód"],
    },
    "rekrutacja": {
        "label": "Rekrutacja",
        "category_id": 1585011415138435332,
        "questions": ["Nick"],
    },
    "haslo": {
        "label": "Problem z hasłem",
        "category_id": 1583229826309820547,
        "questions": ["Nick", "Czy posiadasz konto premium", "Opisz sytuację"],
    },
    "platnosc": {
        "label": "Problem z płatnością",
        "category_id": 1583229903774552246,
        "questions": ["Nick", "Opisz sytuację"],
    },
    "pytanie_blad": {
        "label": "Pytanie / błąd",
        "category_id": 1583229933235216464,
        "questions": ["Nick", "Zadaj pytanie lub opisz błąd", "Czy posiadasz dowód na błąd"],
    },
    "inne": {
        "label": "Inne",
        "category_id": 1583229994254082079,
        "questions": ["Nick", "Opisz sprawę"],
    },
}

# Punkty i % za aktywność admina
MSG_PERCENT = 2
MSG_POINTS = 4
TICKET_CLOSE_PERCENT = 6
TICKET_CLOSE_POINTS = 12

# AutoMod
BANNED_WORDS = {
    "kurwa", "kurwy", "chuj", "chuja", "pierdol", "jebac", "jebać", "spierdalaj", "cipa", "pizda"
}
BLOCKED_DOMAINS = (
    "http://", "https://", "www.", ".pl", ".com", ".net", ".org", ".gg", ".xyz", ".io", ".tk"
)
MUTE_MINUTES_ON_SWEAR = 15