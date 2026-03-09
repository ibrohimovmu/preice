# FORCE_RESTART: Thu Feb 26 19:13:42 2026
# -*- coding: utf-8 -*-
"""
MEGA QUIZ DATABASE & LEARNING CENTER
Kategoriyalar: Islomiy, Fizika, Matematika, Tarix, Ingliz tili, Umumiy bilim
Har bir kategoriya uchun "info" (Darslik) va "questions" mavjud.
"""

QUIZ_DB = {
    "🕌 Islomiy bilimlar": {
        "info": "<b>Islom asoslari:</b>\n\n1. <b>Iymon kashfiyoti:</b> Allohga, Farishtalarga, Kitoblarga, Payg'ambarlarga, Oxirat kuniga va Taqdirga ishonish.\n2. <b>Islom ruknlari:</b> Shahodat, Namoz, Ro'za, Zakot va Haj.\n3. <b>Ramazon:</b> Bu oyda Qur'on nozil bo'la boshlagan. Ro'za tutish balog'atga yetgan har bir musulmon uchun farzdir.",
        "questions": [
            {"q":"Qur'oni Karimda nechta sura bor?","a":"114","options":["114","112","120","110"]},
            {"q":"Payg'ambarimiz (s.a.v) necha yoshda vafot etgan?","a":"63","options":["60","63","65","70"]},
            {"q":"Taroveh namozi necha rakatdan iborat? (Sunnatga muvofiq)","a":"20","options":["8","12","20","36"]},
            {"q":"Ramazon oyida tutiladigan ro'zaning hukmi nima?","a":"Farz","options":["Vojib","Farz","Sunnat","Mustahab"]},
            {"q":"Iftorlik paytida qilinadigan duo qaysi?","a":"Allohumma laka sumtu...","options":["Subhanallohi...","Allohumma laka sumtu...","Allohu akbar","Alhamdulillah"]},
        ]
    },
    "⚡ Fizika": {
        "info": "<b>Fizika - Koinot qonunlari:</b>\n\n1. <b>Nyuton qonunlari:</b> Harakat va kuch o'rtasidagi bog'liqlikni tushuntiradi. (F=ma)\n2. <b>Optika:</b> Yorug'likning tarqalishi va sinishi. Yorug'lik tezligi ~300,000 km/s.\n3. <b>Termodinamika:</b> Issiqlik va energiya almashinuvi.",
        "questions": [
            {"q":"Yorug'lik tezligi qancha (vakuumda)?","a":"3×10⁸ m/s","options":["3×10⁸ m/s","3×10⁶ m/s","3×10¹⁰ m/s","3×10⁵ m/s"]},
            {"q":"Nyutonning birinchi qonuni nima deyiladi?","a":"Inersiya qonuni","options":["Tortishish qonuni","Inersiya qonuni","Harakat qonuni","Energiya qonuni"]},
            {"q":"Elektr tokining o'lchov birligi nima?","a":"Amper","options":["Volt","Amper","Vatt","Om"]},
            {"q":"F = ma formulasi kimga tegishli?","a":"Nyuton","options":["Eynshteyn","Nyuton","Galiley","Paskal"]},
        ]
    },
    "🔢 Matematika": {
        "info": "<b>Matematika - Fanlar podshohi:</b>\n\n1. <b>Arifmetika:</b> Qo'shish, ayirish, ko'paytirish va bo'lish asoslari.\n2. <b>Geometriya:</b> Shakllar va ularning xossalari. Pifagor teoremasi: a² + b² = c².\n3. <b>Algebra:</b> Noma'lum o'zgaruvchilar bilan ishlash.",
        "questions": [
            {"q":"2 + 2 × 2 = ?","a":"6","options":["6","8","4","10"]},
            {"q":"Uchburchakning ichki burchaklari yig'indisi?","a":"180°","options":["90°","180°","270°","360°"]},
            {"q":"π (pi) sonining taxminiy qiymati?","a":"3.14","options":["3.14","2.71","1.62","3.41"]},
            {"q":"100 ning kvadrat ildizi?","a":"10","options":["5","10","20","50"]},
        ]
    },
    "📜 Tarix": {
        "info": "<b>O'tmishdan saboqlar:</b>\n\n1. <b>Amir Temur:</b> Markaziy Osiyoda ulkan saltanat barpo etgan buyuk sarkarda.\n2. <b>Buyuk Ipak Yo'li:</b> Sharq va G'arbni bog'lagan savdo yo'li.\n3. <b>Mustaqillik:</b> O'zbekiston 1991-yil 31-avgustda o'z mustaqilligini e'lon qilgan.",
        "questions": [
            {"q":"Amir Temur nechanchi yilda tug'ilgan?","a":"1336","options":["1330","1336","1340","1345"]},
            {"q":"O'zbekiston mustaqilligi qachon e'lon qilingan?","a":"1991-yil","options":["1990-yil","1991-yil","1992-yil","1989-yil"]},
            {"q":"Buyuk ipak yo'li qaysi davlatlarni bog'lagan?","a":"Xitoy va Yevropa","options":["Amerika va Osiyo","Xitoy va Yevropa","Hindiston va Afrika","Rossiya va Avstraliya"]},
        ]
    },
    "🧠 Umumiy Bilim": {
        "info": "<b>Dunyoqarashni kengaytiramiz!</b>\n\nBu bo'limda turli sohalarga oid qiziqarli savollar jamlangan. Geografiya, texnologiya, sport va san'at.",
        "questions": [
            {"q":"Dunyoning eng katta okeani?","a":"Tinch okeani","options":["Atlantika","Hind","Tinch okeani","Shimoliy Muz"]},
            {"q":"Inson tanasidagi eng katta organ?","a":"Teri","options":["Yurak","Jigar","Teri","Miya"]},
            {"q":"Facebook asoschisi kim?","a":"Mark Sukerberg","options":["Ilon Mask","Bill Geyts","Mark Sukerberg","Stiv Jobs"]},
            {"q":"Olimpiya o'yinlari necha yilda bir o'tkaziladi?","a":"4 yilda","options":["2 yilda","3 yilda","4 yilda","5 yilda"]},
            {"q":"Eng baland cho'qqi (Everest) qaysi tog' tizmasida?","a":"Himolay","options":["Kavkaz","Pomir","Himolay","Alp"]},
        ]
    }
}

ENGLISH_LESSONS = {
    "Kundalik so'zlar": [
        {"en": "Determination", "uz": "Azmu-qaror", "example": "His determination led to success."},
        {"en": "Grateful", "uz": "Minnatdor", "example": "Be grateful for what you have."},
        {"en": "Ambition", "uz": "Intilish/Maqsad", "example": "Professional ambition is key."},
    ],
    "Grammatika qoidalari": [
        {"rule": "Present Simple", "explanation": "Har doim bo'ladigan ishlar uchun. I/You/We/They + Verb, He/She/It + Verb(s).", "example": "He works every day."},
        {"rule": "Past Simple", "explanation": "O'tmishda tugagan ishlar. Verb + ed yoki Irregular verbs.", "example": "She visited London last year."},
    ]
}

DAILY_FACTS = [
    "💡 Asal hech qachon aynimaydi. Arxeologlar 3000 yillik asalni topib, uning yeyishli ekanligini aniqlashgan.",
    "💡 Odam burni 50 000 xil hidni eslab qola oladi.",
    "💡 Octopuplarning (sakkizoyoq) 3 ta yuragi bor.",
    "💡 Venera sayyorasida bir kun Yerdagi bir yildan uzunroq.",
    "💡 Delfinlar uxlaganda bir ko'zi ochiq turadi.",
    "💡 Yer yuzidagi eng kuchli mushak bu — til.",
    "💡 Timsohlar tillarini og'izdan chiqara olmaydi.",
    "💡 Chumolilar hech qachon uxlamaydi.",
    "💡 Issiq suv sovuq suvdan ko'ra tezroq muzlaydi (Mpemba effekti).",
    "💡 Inson DNKsi banan DNKsi bilan 50% o'xshash."
]