BOT_NAME = "WWE VOID"
EMBED_COLOUR = 0x804BBE

CURRENCY_NAME = "VOID Coins"
CURRENCY_EMOJI = "💰"  # TODO: replace with your custom emoji, e.g. "<:voidcoin:123456789012345678>"

# Higher weight = spawns more often
RARITIES = {
    "common":    {"weight": 60, "colour": 0x95A5A6},
    "rare":      {"weight": 25, "colour": 0x3498DB},
    "epic":      {"weight": 10, "colour": 0x9B59B6},
    "legendary": {"weight": 5,  "colour": 0xF1C40F},
}

SPAWN_MESSAGE_THRESHOLD = 20  # chat messages before a card spawns