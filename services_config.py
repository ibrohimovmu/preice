# FORCE_RESTART: Thu Feb 26 19:13:40 2026
# Static Configuration for Manual Services

SMM_SERVICES = {
    "tg": {
        "name": "Telegram 🚀",
        "categories": [
            {
                "name": "👤 Obunachilar (Followers)",
                "services": [
                    {"id": "tg_sub_bez", "name": "💎 Obunachi (Bezminus)", "price": 27000},
                    {"id": "tg_sub_uzb", "name": "🇺🇿 Obunachi (O'zbek)", "price": 100000},
                    {"id": "tg_sub_mix", "name": "✨ Obunachi (Premium Mix)", "price": 15000}
                ]
            },
            {
                "name": "🔥 Reaksiyalar & Ko'rishlar",
                "services": [
                    {"id": "tg_react_all", "name": "🎭 Reaksiya (Istalgan tur)", "price": 3500},
                    {"id": "tg_view_fast", "name": "👁 Prasmotr (Tezkor)", "price": 1500},
                    {"id": "tg_view_last", "name": "📊 Oxirgi 10 post ko'rish", "price": 5000}
                ]
            }
        ]
    },
    "ig": {
        "name": "Instagram 📸",
        "categories": [
            {
                "name": "👤 Obunachilar & Like",
                "services": [
                    {"id": "ig_sub_bez", "name": "💎 Obunachi (Bezminus)", "price": 35000},
                    {"id": "ig_like_real", "name": "❤️ Like (Sifatli)", "price": 10000},
                    {"id": "ig_sub_live", "name": "🔥 Jonli obunachi (Kelishilgan)", "price": 0}
                ]
            },
            {
                "name": "🚀 Biznes & Rivojlanish",
                "services": [
                    {"id": "ig_target", "name": "🎯 Target yoqib berish", "price": 0},
                    {"id": "ig_biz_boost", "name": "📈 Akkauntni ko'tarib berish", "price": 0}
                ]
            }
        ]
    }
}

GAME_SERVICES = [
    {
        "id": "pubg",
        "name": "PUBG Mobile UC 🔫",
        "items": [
            {"id": "pubg_60", "name": "60 UC", "price": 14000},
            {"id": "pubg_325", "name": "325 UC", "price": 65000},
            {"id": "pubg_660", "name": "660 UC", "price": 125000}
        ]
    },
    {
        "id": "mlbb",
        "name": "Mobile Legends 💎",
        "items": [
            {"id": "mlbb_86", "name": "86 Diamonds", "price": 22000},
            {"id": "mlbb_172", "name": "172 Diamonds", "price": 42000}
        ]
    }
]

# Payment rekvizitlari
PAYMENT_METHODS = {
    "uzcard": "8600 0123 4567 8901",
    "humo": "9860 0123 4567 8901",
    "owner": "Ibrohimov M."
}