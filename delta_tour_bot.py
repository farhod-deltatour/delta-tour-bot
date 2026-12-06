# -*- coding: utf-8 -*-
"""
Delta Tour Premium — Telegram bot (O'zbek / Rus tillarida)
Yopiq kanal uchun tarif tanlash va to'lov havolasini yuboruvchi bot.

ISHGA TUSHIRISH:
1. pip install pyTelegramBotAPI flask
2. Pastdagi BOT_TOKEN, ADMIN_USERNAME, PAYMENT_LINK qiymatlarini o'zgartiring
3. python delta_tour_bot.py

MUHIM: Taklif/shikoyatlarni admin'ga yo'naltirish uchun ADMIN_CHAT_ID kerak.
Buni olish uchun: botni ishga tushiring, o'zingiz botga /myid deb yozing,
bot qaytargan raqamni pastdagi ADMIN_CHAT_ID ga qo'ying, qayta deploy qiling.
"""

import os
import time
import json
import datetime
import threading
import requests
import telebot
from telebot import types
from flask import Flask

# ==========================================
# SOZLAMALAR — shu joylarni o'zgartiring
# ==========================================

BOT_TOKEN = "8550889867:AAHxX6aW2c3mvT1suArtd4X81u2twX26QFk"

# To'lov qilingandan keyin mijoz murojaat qiladigan admin username (@siz)
ADMIN_USERNAME = "@deltatour_admin"

# Taklif/shikoyatlarni yuborish uchun sizning shaxsiy chat ID'ingiz.
# /myid buyrug'i orqali oling va shu yerga qo'ying (raqam, tirnoqsiz).
ADMIN_CHAT_ID = 5103323070

# Click/Payme to'lov sahifangiz havolasi
PAYMENT_LINK = "https://payme.uz/fallback/merchant/?id=6981e2d99949957019e20311"

# Kanal invite linklari
CHANNEL_INVITE_LINK = "https://t.me/+b3wNF7hhzvliZDUy"   # Pullik Premium kanal
FREE_CHANNEL_LINK = "https://t.me/deltatouruz"            # Bepul kanal

# /start bosilganda yuboriladigan dumaloq (video note) tanishtiruv videosi.
WELCOME_VIDEO_NOTE = "welcome.mp4"

# Telefon raqamlar
PHONE_NUMBERS = ["+998 90 823 90 00", "+998 90 814 90 00"]

# Ofis joylashuvi (Google Maps koordinatalari)
OFFICE_LATITUDE = 41.363040428422835
OFFICE_LONGITUDE = 69.2754007070276

# Manzil rasmi
OFFICE_PHOTO = "office_photo.jpg"

# Litsenziya hujjatlari (PDF)
LICENSE_DOCS = ["guvohnoma.pdf", "litsenziya.pdf"]

# Foydalanuvchilar ro'yxati saqlanadigan fayl (bayram tabriklari uchun)
USERS_FILE = "bot_users.json"
# Qaysi bayram qaysi yilda yuborilganini saqlash uchun fayl
HOLIDAY_LOG_FILE = "holiday_log.json"
# Foydalanuvchi tanlagan til saqlanadigan fayl
LANG_FILE = "user_lang.json"
DEFAULT_LANG = "uz"

# ==========================================
# VAUCHER SOZLAMALARI («Tez Natija 7» uchun)
# ==========================================
# Vaucherdagi QR kod shu havolaga olib keladi:
#   https://t.me/DeltaTour_Premium_bot?start=vaucher
VOUCHER_START_PARAM = "vaucher"
VOUCHER_PREFIX = "DT-TN7-"         # vaucher raqamining o'zgarmas boshi; mijoz faqat oxirgi 3 raqamni yozadi
VOUCHER_FREE_DAYS = 5              # shu kun ichida tur olsa, ro'yxatdan o'tish shart emas
VOUCHER_LONG_MONTHS = 6            # ro'yxatdan o'tganda amal qilish muddati (oy)
VOUCHER_ACTIVATION_PRICE = "200 000"   # so'm — 6 oyga ro'yxatdan o'tkazish
VOUCHER_GIFT_PRICE = "300 000"         # so'm — sovg'a qilish (qaytadan ro'yxatdan o'tkazish)
VOUCHER_MAX_WRONG = 5              # shuncha marta noto'g'ri raqam kiritilsa...
VOUCHER_BLOCK_SECONDS = 60 * 60    # ...shuncha vaqtga bloklanadi (1 soat)
# Vaucher arizalari va to'lov cheklari keladigan adminlar (Telegram ID)
VOUCHER_ADMIN_IDS = [5103323070]
# Google Sheets "Vaucherlar TN7" jadvaliga ulangan Apps Script manzili va maxfiy kalit
VOUCHER_API_URL = os.environ.get(
    "VOUCHER_API_URL",
    "https://script.google.com/macros/s/AKfycbzSoaWZ2C_PeNmyJuA9F8Pmadm1H6y9JXd6UCV5oPE4H8SgNBDLXNbAAtNKpOfUyDQ2/exec",
)
VOUCHER_API_SECRET = os.environ.get("VOUCHER_API_SECRET", "DeltaTN7-9fK2xQ7mZp")

# ==========================================
# STIKERLAR — turli holatlar uchun
# ==========================================

STICKERS = {
    "welcome": "CAACAgIAAxkBAAMVaphWMNhWdNoPCmrPZN0TLFokWv0AAphfAAJ_f6BIFLmS5SAPVpY9BA",
    "va_alaykum": "CAACAgIAAxkBAAMraphd6TEI-oHGjLFwrom9Th5_2uQAAulkAAIbQ5hIFf4B0VZddsY9BA",
    "logo": "CAACAgIAAxkBAAM5aphefS4TWBBUK1u7tNCWBbFqR9wAAkpiAAK5MqFINeXuV-cjHCo9BA",
    "thanks": "CAACAgIAAxkBAAMWaphWOBWIcsQ4QrG5JDZWft06xXkAAoVrAAIUlKFIel6jfB7bAAFsPQQ",
    "thanks_for_choosing": "CAACAgIAAxkBAAM7aphejsxNbq3Znc9Vt4dXZNQiwecAAr5oAAIrYslIuBB-rOIIE9U9BA",
    "holiday": "CAACAgIAAxkBAAMzapheOkH7FpbuJI0GguDh4rXapAYAAstiAAJZv6FIse5EY2-k1BM9BA",
    "qurbon_hayit": "CAACAgIAAxkBAAMxapheIbJ2WZfNAgiAUlMmmVReXMUAAvBtAAI956FIZuzDgJjY9xk9BA",
    "sorry": "CAACAgIAAxkBAAMvapheEphkSO-8rOVwkBLiSIwUqYkAAqdgAAJUC6hIOGW2PX2pgPY9BA",
    "phone": "CAACAgIAAxkBAAMtaphd--zLu8HRsSnEE7OypsYpeF0AAsBiAAKph6lIu6WR5l0NNWo9BA",
    "labbay": "CAACAgIAAxkBAAM1apheU-wOB9DYcby2q1lZrvvZybMAAvtnAAJxvqFIiMIHOtI1xVg9BA",
}

# ==========================================
# TARIFLAR (ikki tilda)
# ==========================================

TARIFFS = {
    "uz": {
        "standard": {"emoji": "⛱", "name": "STANDART", "period": "1 oyga (1 martalik to'lov)", "price": "atigi 150 000 so'm",
                      "overview_line": "1 oyga (oyma-oy) atigi - 150 000 so'm",
                      "people": "Siz va +1 kishigacha (Chegirma amal qiladi)", "gifts": "—"},
        "premium": {"emoji": "🥇", "name": "PREMIUM", "period": "3 oyga (1 martalik to'lov)", "price": "atigi 600 000 so'm",
                     "overview_line": "xar 3 oyda 1 marta atigi 600 000 so'm",
                     "people": "Siz va +4 kishigacha (Chegirma amal qiladi)", "gifts": "Yostiqcha + esdalik sovg'a"},
        "vip": {"emoji": "👑", "name": "VIP", "period": "6 oyga (1 martalik to'lov)", "price": "2 300 000 so'm",
                "overview_line": "2 300 000 so'm / 6 oylik",
                "people": "10 kishigacha sovg'a qilish imkoni (Chegirma amal qiladi)", "gifts": "Esm + yostiqcha + maxsus esdalik + ryukzak"},
    },
    "ru": {
        "standard": {"emoji": "⛱", "name": "СТАНДАРТ", "period": "1 месяц (единоразово)", "price": "всего 150 000 сум",
                      "overview_line": "1 месяц (ежемесячно) всего - 150 000 сум",
                      "people": "Вы и +1 человек (Скидка действует)", "gifts": "—"},
        "premium": {"emoji": "🥇", "name": "ПРЕМИУМ", "period": "3 месяца (единоразово)", "price": "всего 600 000 сум",
                     "overview_line": "раз в 3 месяца всего 600 000 сум",
                     "people": "Вы и +4 человека (Скидка действует)", "gifts": "Подушка + памятный подарок"},
        "vip": {"emoji": "👑", "name": "VIP", "period": "6 месяцев (единоразово)", "price": "2 300 000 сум",
                "overview_line": "2 300 000 сум / 6 месяцев",
                "people": "Возможность подарить до 10 человек (Скидка действует)", "gifts": "Кепка + подушка + особый подарок + рюкзак"},
    },
}

# ==========================================
# UMUMIY MATNLAR (ikki tilda)
# ==========================================

TEXTS = {
    "uz": {
        "choose_language": "🌐 Iltimos, tilni tanlang / Пожалуйста, выберите язык:",
        "welcome": (
            "🦅 <b>DELTA TOUR PREMIUM</b>\n\n"
            "Assalomu alaykum, hurmatli turist!\n\n"
            "Delta Tour Premium kanaliga xush kelibsiz.\n\n"
            "Har bir sayohat — bizning tajribamiz, sizning ishonchingiz bilan boshlanadi.\n\n"
            "👥 10 000+ mijozimiz allaqachon unutilmas sayohatga chiqdi, shundan 500+ "
            "mijozimiz shengen vizasini muvaffaqiyatli qo'lga kiritdi ✅\n\n"
            "Bu kanalda sizni nimalar kutmoqda:\n\n"
            "💎 Eksklyuziv, hamyonbop narxlardagi turlar\n"
            "💰 Har bir turda kafolatlangan tejamkorlik — 100$dan minglab dollargacha\n"
            "🛂 Shengen viza xizmatlarida <b>70% chegirma</b> va professional yordam\n"
            "🎁 Har bir tarifda sizni kutayotgan noyob sovg'alar\n\n"
            "Hoziroq obuna bo'lib, birinchilardan bo'lib ushbu imkoniyatlarga ega bo'ling.\n\n"
            "⏳ Joylar cheklangan — o'zingizga mos tarifni tanlang 👇"
        ),
        "menu_hint": "Pastdagi menyudan kerakli bo'limni tanlashingiz mumkin 👇",
        "all_tariffs_title": "📋 <b>Barcha tariflar:</b>\n\n",
        "note_btn": "Eslatma",
        "tariffs_note": (
            "⚠️ <b>Eslatma:</b> Barcha chegirmalardan faqat pullik obuna aktiv "
            "vaqtida foydalanishingiz mumkin! Obuna muddati tugashidan oldin "
            "to'lovni amalga oshirishingizni so'raymiz.\n\n"
            "Ushbu eksklyuziv kanaldagi xizmatlardan turli xil ko'rinishdagi "
            "vaucher va sertifikatlardan foydalanib bo'lmaydi — lekin bizning "
            "boshqa kanalimizdagi (masalan: https://t.me/deltatouruz) turlar "
            "uchun ulardan to'liq foydalanishingiz mumkin."
        ),
        "select_tariff_btn": "{name} tanlash",
        "all_info_btn": "ℹ️ Barcha tariflar haqida",
        "pay_btn": "💳 To'lash",
        "paid_btn": "✅ To'lov qildim",
        "back_btn": "⬅️ Orqaga",
        "tariff_detail": (
            "✨ <b>{name} tarifi</b>\n\n"
            "⏳ Muddat: {period}\n"
            "💰 Narx: {price}\n"
            "👥 Kimlar uchun: {people}\n"
            "🎁 Sovg'alar: {gifts}\n\n"
            "To'lovni amalga oshirish uchun pastdagi tugmani bosing.\n"
            "To'lov qilgach, chekning skrinshotini {admin} ga yuboring — "
            "tekshirilgach, kanalga qo'shilish havolasi yuboriladi."
        ),
        "paid_confirmation": (
            "✅ Rahmat! <b>{name}</b> tarifi uchun to'lov haqida xabaringiz qabul qilindi.\n\n"
            "Iltimos, to'lov chekining skrinshotini {admin} ga shaxsan yuboring.\n"
            "Tasdiqlangach, sizga kanalga qo'shilish havolasi yuboriladi. 🙌"
        ),
        "paid_answer": "Ma'lumot qabul qilindi!",
        "reminder": (
            "👋 <b>Salom!</b>\n\n"
            "Siz kecha ✨ <b>{name}</b> tarifiga qiziqish bildirgan edingiz, "
            "lekin hali to'lovni yakunlamadingiz 🤔\n\n"
            "💰 Narx: <b>{price}</b>\n"
            "👥 {people}\n"
            "🎁 {gifts}\n\n"
            "⏳ Joylar cheklangan — bu imkoniyatni qo'ldan boy bermang!\n"
            "Hoziroq tarifni rasmiylashtirish uchun pastdagi tugmani bosing 👇"
        ),
        "about_us": (
            "🦅 <b>Delta Tour</b> — 2021 yildan buyon xizmatingizda, 5 yildan ortiq "
            "tajriba bilan.\n\n"
            "🏆 2023 yil — Sharm el-Shayx yo'nalishi bo'yicha sotuvlar yetakchisi\n"
            "🏆 2024-2025 yillar — Turkiya yo'nalishi bo'yicha sotuvlar yetakchisi\n\n"
            "Biz Turkiya, Sharm el-Shayx, Vetnam, Tailand, Bali, Kuala-Lumpur, Gruziya "
            "va Ozarbayjon yo'nalishlari bo'yicha turlar tashkil qilamiz. Bundan tashqari, "
            "dunyoning istalgan shahriga shaxsiy va ekskursion turlar, jamoaviy va "
            "korporativ sayohatlar bilan ham shug'ullanamiz.\n\n"
            "Har bir sayohat — bizning tajribamiz, sizning ishonchingiz bilan boshlanadi.\n\n"
            "👥 10 000+ mijozimiz allaqachon unutilmas sayohatga chiqdi, shundan 500+ "
            "mijozimiz shengen vizasini muvaffaqiyatli qo'lga kiritdi ✅"
        ),
        "location_caption": (
            "📍 <b>Delta Tour — Yunusobod filiali</b>\n\n"
            "Sizni <b>Yunusobod filialimizda</b> kutib qolamiz! ☕️\n"
            "Keling, <b>orzuingizdagi sayohatni</b> birga rejalashtiramiz ✈️\n\n"
            "📞 +998 90 823 90 00 | +998 90 814 90 00"
        ),
        "phone_reply": "👤 <b>Menejer bilan bog'lanish:</b>\n\nTelegram: {admin}\n{phones}",
        "greeting_reply": "Va alaykum assalom! Sizga qanday yordam bera olamiz? 😊",
        "thanks_reply": "Arzimaydi! Doim xizmatingizdamiz 🦅",
        # Pastki (doimiy) menyu tugmalari
        "menu_tariffs": "🎫 Obuna bo'lish",
        "menu_manager": "💬 Menejer bilan aloqa",
        "menu_info": "ℹ️ Ma'lumot",
        "menu_location": "📍 Manzil",
        "menu_free_channel": "🎁 Bepul kanal",
        "menu_premium_channel": "💎 Premium kanal",
        "menu_complaint": "📝 Taklif va shikoyatlar",
        # "Ma'lumot" ichki bo'limi
        "info_about_btn": "🏢 Biz haqimizda",
        "info_license_btn": "📜 Litsenziya",
        "license_caption": "📜 Delta Tour rasmiy hujjatlari",
        # Kanal tugmalari
        "free_channel_text": "🆓 Bizning bepul kanalimizga xush kelibsiz!",
        "free_channel_btn": "Kanalga o'tish",
        "premium_channel_text": "💎 Bu — yopiq Premium kanal. A'zo bo'lish uchun quyidagi havolani bosing (to'lov tasdiqlangach kirish huquqi beriladi).",
        "premium_channel_btn": "Kanalga o'tish",
        # Taklif va shikoyatlar
        "complaint_prompt": "📝 Fikringiz biz uchun muhim! Taklif yoki shikoyatingizni shu yerga yozing — albatta ko'rib chiqamiz.",
        "complaint_thanks": "✅ Rahmat! Xabaringiz qabul qilindi, tez orada ko'rib chiqamiz.",
        # ---------- VAUCHER ----------
        "menu_voucher": "🎟 Vaucherni ro'yxatdan o'tkazish",
        "menu_start": "🚀 Start",
        "greeting": (
            "🦅 <b>DELTA TOUR PREMIUM</b>\n\n"
            "Assalomu alaykum, hurmatli turist!\n\n"
            "Delta Tour Premium'ga xush kelibsiz.\n\n"
            "Har bir sayohat — bizning tajribamiz, sizning ishonchingiz bilan boshlanadi.\n\n"
            "👥 10 000+ mijozimiz allaqachon unutilmas sayohatga chiqdi, shundan 500+ "
            "mijozimiz shengen vizasini muvaffaqiyatli qo'lga kiritdi ✅\n\n"
            "👇 <b>Pastdagi menyudan kerakli bo'limni tanlang</b>"
        ),
        "voucher_terms": (
            "🎁 <b>«TEZ NATIJA 7» VAUCHERI — $300</b>\n\n"
            "Tabriklaymiz! 🎉 Siz <b>«Tez Natija 7»</b> ishtirokchisi sifatida <b>$300 lik sayohat vaucheriga</b> ega bo'ldingiz.\n\n"
            "✈️ Vaucheringiz <b>6 oy davomida kuchda qolishini</b> xohlaysizmi yoki uni <b>yaqiningizga sovg'a qilmoqchimisiz</b>? "
            "Unda <b>hoziroq faollashtiring!</b>\n"
            "💳 Faollashtirish narxi — atigi <b>{act_price} so'm</b>.\n\n"
            "📌 <b>VAUCHER SHARTLARI:</b>\n\n"
            "1️⃣ Faollashtirilgan vaucher <b>6 oy davomida</b> amal qiladi.\n"
            "2️⃣ Vaucherdan <b>bir marta, o'zingiz uchun</b> foydalanasiz.\n"
            "3️⃣ <b>Sovg'a qilish</b> — qayta rasmiylashtirish narxi <b>300 000 so'm</b>.\n"
            "4️⃣ <b>5 kun ichida</b> tur sotib olsangiz — faollashtirish <b>shart emas</b> ✅\n"
            "5️⃣ <b>$2500 va undan yuqori</b> tur paketda — <b>to'liq $300</b> ishlatiladi.\n"
            "6️⃣ <b>$2500 dan arzon</b> tur paketda — <b>$150</b> ishlatiladi.\n"
            "7️⃣ Vaucher <b>naqd pulga almashtirilmaydi</b>." "\n\n"
            "⏳ <b>{act_price} so'm</b> to'lab, <b>$300 lik imkoniyatingizni</b> 6 oyga saqlab qoling — "
            "sayohatni o'zingizga qulay vaqtda rejalashtirasiz!\n\n"
            "👇 <b>«✅ Faollashtirish»</b> tugmasini bosing"
        ),
        "voucher_register_btn": "✅ Faollashtirish — {act_price} so'm",
        "voucher_gift_btn": "🎁 Sovg'a qilish — {gift_price} so'm",
        "voucher_ask_name": "✍️ <b>Iltimos, ism va familiyangizni yozing:</b>",
        "voucher_ask_phone": "📱 Endi <b>telefon raqamingizni</b> yuboring — pastdagi <b>«📱 Raqamni yuborish»</b> tugmasini bosing:",
        "voucher_share_phone_btn": "📱 Raqamni yuborish",
        "voucher_bad_phone": "⚠️ Raqam noto'g'ri ko'rinadi. Iltimos, pastdagi <b>«📱 Raqamni yuborish»</b> tugmasini bosing yoki <b>+998 90 123 45 67</b> ko'rinishida yozing.",
        "voucher_ask_code": (
            "🎟 <b>Vaucheringiz raqamining oxirgi 3 ta raqamini yozing:</b>\n\n"
            "Masalan, vaucheringizda <b>{prefix}125</b> deb yozilgan bo'lsa — <b>125</b> deb yozing."
        ),
        "voucher_bad_code": "⚠️ Faqat <b>3 ta raqam</b> yozing. Masalan: <b>125</b>",
        "voucher_checking": "🔎 Tekshirilmoqda...",
        "voucher_not_found": "❌ <b>{code}</b> raqamli vaucher topilmadi. Raqamni tekshirib, qaytadan yozing.\n\n<i>Qolgan urinishlar: {left}</i>",
        "voucher_busy": (
            "⚠️ <b>{code}</b> raqamli vaucher <b>allaqachon ro'yxatdan o'tgan</b>.\n\n"
            "Agar bu sizning vaucheringiz bo'lsa, menejerga murojaat qiling: {admin}\n📞 {phones}\n\n"
            "<i>Qolgan urinishlar: {left}</i>"
        ),
        "voucher_used": "⚠️ <b>{code}</b> raqamli vaucher <b>ishlatib bo'lingan</b> yoki bekor qilingan.",
        "voucher_blocked": "⛔️ Juda ko'p noto'g'ri urinish bo'ldi. Iltimos, <b>1 soatdan keyin</b> qayta urinib ko'ring yoki menejerga yozing: {admin}",
        "voucher_api_error": "⚠️ Hozir tekshirib bo'lmadi. Iltimos, birozdan keyin qayta urinib ko'ring yoki menejerga yozing: {admin}",
        "voucher_ok_code": "✅ Vaucher <b>{code}</b> topildi!",
        "voucher_ask_gift_name": "🎁 <b>Iltimos, sovg'a qilmoqchi bo'lgan insoningizning ism va familiyasini yozing:</b>",
        "voucher_ask_gift_phone": (
            "📱 <b>Sovg'a qilmoqchi bo'lgan insoningizning yoki o'zingizning telefon raqamingizni yozing:</b>\n\n"
            "<i>Masalan: +998 90 123 45 67 — yoki pastdagi «📱 Raqamni yuborish» tugmasini bosing</i>"
        ),
        "voucher_confirm": (
            "📋 <b>Ma'lumotlaringiz:</b>\n\n"
            "🎟 Vaucher: <b>{code}</b>\n"
            "👤 Ism-familiya: <b>{name}</b>\n"
            "📱 Telefon: <b>{phone}</b>\n"
            "{gift_part}"
            "💰 To'lov: <b>{price} so'm</b>\n"
            "⏳ Muddat: <b>{months} oy</b>\n\n"
            "❓ <b>{months} oylik vaucher shartlari bilan tanishib chiqdingizmi?</b>"
        ),
        "voucher_gift_part": "🎁 Kimga: <b>{gift_name}</b> ({gift_phone})\n",
        "voucher_agree_btn": "✅ Ha, tanishdim va roziman",
        "voucher_show_terms_btn": "📄 Shartlarni ko'rish",
        "voucher_pay_info": (
            "💳 <b>To'lov summasi: {price} so'm</b>\n\n"
            "1️⃣ Pastdagi <b>«💳 To'lash»</b> tugmasini bosing — Payme sahifasi ochiladi.\n\n"
            "2️⃣ Payme sahifasida quyidagilarni yozing:\n"
            "👤 <b>Ism:</b> {name}\n"
            "📄 <b>Номер договора:</b> <code>{code}</code>\n"
            "💰 <b>Summa:</b> {price} so'm\n\n"
            "3️⃣ To'lovdan keyin <b>chek skrinshotini shu botga</b> yuboring.\n\n"
            "Chek tekshirilgach, vaucheringiz <b>ro'yxatdan o'tkaziladi</b> va sizga xabar keladi ✅"
        ),
        "voucher_wait_receipt": "📸 To'lov chekining <b>skrinshotini (rasm)</b> shu yerga yuboring.",
        "voucher_receipt_received": "✅ Chek qabul qilindi! Tekshirilgach, vaucheringiz faollashtiriladi — <b>tez orada xabar beramiz</b> 🙌",
        "voucher_activated": (
            "🎉 <b>Vaucheringiz faollashtirildi!</b>\n\n"
            "🎟 Vaucher raqami: <b>{code}</b>\n"
            "⏳ Amal qiladi: <b>{until}</b> gacha\n\n"
            "Tur tanlash uchun menejerimizga yozing yoki qo'ng'iroq qiling. "
            "<b>Ofisga qog'oz vaucherni olib keling</b> va <b>raqamini aytishni unutmang!</b>\n\n"
            "📞 {phones}\n💬 {admin}"
        ),
        "voucher_gift_done": (
            "🎁 <b>Sovg'a vaucheringiz tayyor!</b>\n\n"
            "🎟 Vaucher raqami: <b>{code}</b>\n"
            "{name_line}"
            "⏳ Amal qiladi: <b>{until}</b> gacha\n\n"
            "💝 Endi <b>vaucheringizni sovg'a qilgan insoningizga taqdim eting</b>.\n\n"
            "U <b>ofisimizga kelishi</b> yoki <b>biz bilan bog'lanishi</b> mumkin. Tur paket olayotganda "
            "<b>vaucher raqamini aytib</b>, <b>$300 gacha chegirmaga</b> ega bo'ladi! ✈️\n\n"
            "📞 {phones}\n💬 {admin}"
        ),
        "voucher_rejected": (
            "⚠️ Afsuski, to'lovingiz <b>tasdiqlanmadi</b>.\n\n"
            "Iltimos, menejerimizga murojaat qiling: {admin}\n📞 {phones}"
        ),
        "voucher_cancel_btn": "❌ Bekor qilish",
        "voucher_cancelled": (
            "❌ Ro'yxatdan o'tkazish bekor qilindi.\n\n"
            "🎁 Lekin <b>$300 lik vaucheringiz</b> hali ham sizni kutmoqda! Fikringiz o'zgarsa — "
            "<b>«🎟 Vaucherni ro'yxatdan o'tkazish»</b> tugmasini bosing."
        ),
        "premium_intro": (
            "💎 <b>DELTA TOUR PREMIUM KANALI</b>\n\n"
            "Bu kanalda sizni nimalar kutmoqda:\n\n"
            "💎 Eksklyuziv, hamyonbop narxlardagi turlar\n"
            "💰 Har bir turda kafolatlangan tejamkorlik — 100$dan minglab dollargacha\n"
            "🛂 Shengen viza xizmatlarida <b>70% chegirma</b> va professional yordam\n"
            "🎁 Har bir tarifda sizni kutayotgan noyob sovg'alar\n\n"
            "Hoziroq obuna bo'lib, birinchilardan bo'lib ushbu imkoniyatlarga ega bo'ling.\n\n"
            "⏳ Joylar cheklangan — o'zingizga mos tarifni tanlang 👇"
        ),
        "voucher_terms_only": (
            "📌 <b>VAUCHER SHARTLARI:</b>\n\n"
            "1️⃣ Faollashtirilgan vaucher <b>6 oy davomida</b> amal qiladi.\n"
            "2️⃣ Vaucherdan <b>bir marta, o'zingiz uchun</b> foydalanasiz.\n"
            "3️⃣ <b>Sovg'a qilish</b> — qayta rasmiylashtirish narxi <b>300 000 so'm</b>.\n"
            "4️⃣ <b>5 kun ichida</b> tur sotib olsangiz — faollashtirish <b>shart emas</b> ✅\n"
            "5️⃣ <b>$2500 va undan yuqori</b> tur paketda — <b>to'liq $300</b> ishlatiladi.\n"
            "6️⃣ <b>$2500 dan arzon</b> tur paketda — <b>$150</b> ishlatiladi.\n"
            "7️⃣ Vaucher <b>naqd pulga almashtirilmaydi</b>." "\n\n"
            "❓ <b>Shartlar bilan tanishib chiqdingizmi?</b>"
        ),
        "voucher_pay_btn": "💳 To'lash (Payme)",
        "voucher_start": (
            "🎁 <b>«TEZ NATIJA 7» VAUCHERI — $300</b>\n\n"
            "Tabriklaymiz! 🎉 Siz <b>«Tez Natija 7»</b> ishtirokchisi sifatida <b>$300 lik sayohat vaucheriga</b> ega bo'ldingiz.\n\n"
            "✈️ Vaucheringiz <b>6 oy davomida kuchda qolishini</b> xohlaysizmi yoki uni <b>yaqiningizga sovg'a qilmoqchimisiz</b>? "
            "Unda <b>hoziroq faollashtiring!</b>\n\n"
            "👇 <b>Kerakli tugmani tanlang:</b>"
        ),
        "reminders_off": "🔕 Eslatmalar o'chirildi. Kerak bo'lsa, pastdagi menyudan foydalaning.",
        "voucher_restart": (
            "⚠️ Kechirasiz, ro'yxatdan o'tish jarayoni uzilib qoldi.\n\n"
            "Iltimos, <b>«🎟 Vaucherni ro'yxatdan o'tkazish»</b> tugmasini bosib, qaytadan boshlang."
        ),
        "voucher_gift_pay_info": (
            "🎁 <b>Sovg'a vaucheri: {code}</b>\n"
            "👤 Kimga: <b>{name}</b>\n\n"
            "💳 <b>To'lov summasi: {price} so'm</b>\n\n"
            "1️⃣ Pastdagi <b>«💳 To'lash»</b> tugmasini bosing — Payme sahifasi ochiladi.\n\n"
            "2️⃣ Payme sahifasida quyidagilarni yozing:\n"
            "👤 <b>Ism:</b> {name}\n"
            "📄 <b>Номер договора:</b> <code>{code}</code>\n"
            "💰 <b>Summa:</b> {price} so'm\n\n"
            "3️⃣ To'lovdan keyin <b>chek skrinshotini shu botga</b> yuboring.\n\n"
            "Chek tekshirilgach, <b>sovg'a vaucheringiz tayyor bo'ladi</b> va sizga xabar keladi ✅"
        ),
        "voucher_gift_name_line": "👤 Kimga: <b>{name}</b>\n",
        "voucher_gift_receipt_received": "✅ Chek qabul qilindi! Tekshirilgach, <b>sovg'a vaucheringiz tayyor bo'ladi</b> — tez orada xabar beramiz 🙌",
    },
    "ru": {
        "choose_language": "🌐 Iltimos, tilni tanlang / Пожалуйста, выберите язык:",
        "welcome": (
            "🦅 <b>DELTA TOUR PREMIUM</b>\n\n"
            "Здравствуйте, уважаемый турист!\n\n"
            "Добро пожаловать в Delta Tour Premium.\n\n"
            "Каждое путешествие начинается с нашего опыта и вашего доверия.\n\n"
            "👥 Более 10 000 наших клиентов уже отправились в незабываемое путешествие, "
            "из них 500+ клиентов успешно получили шенгенскую визу ✅\n\n"
            "Что вас ждёт в этом канале:\n\n"
            "💎 Эксклюзивные туры по доступным ценам\n"
            "💰 Гарантированная экономия в каждом туре — от 100$ до нескольких тысяч долларов\n"
            "🛂 Скидка <b>70%</b> на услуги шенгенской визы и профессиональная помощь\n"
            "🎁 Уникальные подарки в каждом тарифе\n\n"
            "Подпишитесь прямо сейчас и одним из первых получите эти возможности.\n\n"
            "⏳ Места ограничены — выберите подходящий тариф 👇"
        ),
        "menu_hint": "Вы можете выбрать нужный раздел в меню ниже 👇",
        "all_tariffs_title": "📋 <b>Все тарифы:</b>\n\n",
        "note_btn": "Примечание",
        "tariffs_note": (
            "⚠️ <b>Примечание:</b> Все скидки действуют только во время активной "
            "платной подписки! Просим вас произвести оплату до истечения срока "
            "подписки.\n\n"
            "Различные ваучеры и сертификаты нельзя использовать на услуги этого "
            "эксклюзивного канала — но для туров в нашем другом канале "
            "(например: https://t.me/deltatouruz) вы можете использовать их "
            "в полной мере."
        ),
        "select_tariff_btn": "Выбрать {name}",
        "all_info_btn": "ℹ️ Обо всех тарифах",
        "pay_btn": "💳 Оплатить",
        "paid_btn": "✅ Я оплатил(а)",
        "back_btn": "⬅️ Назад",
        "tariff_detail": (
            "✨ <b>Тариф {name}</b>\n\n"
            "⏳ Срок: {period}\n"
            "💰 Цена: {price}\n"
            "👥 Для кого: {people}\n"
            "🎁 Подарки: {gifts}\n\n"
            "Для оплаты нажмите кнопку ниже.\n"
            "После оплаты отправьте скриншот чека {admin} — "
            "после проверки вам будет отправлена ссылка на вступление в канал."
        ),
        "paid_confirmation": (
            "✅ Спасибо! Информация об оплате тарифа <b>{name}</b> принята.\n\n"
            "Пожалуйста, отправьте скриншот чека лично {admin}.\n"
            "После подтверждения вам будет отправлена ссылка на вступление в канал. 🙌"
        ),
        "paid_answer": "Информация принята!",
        "reminder": (
            "👋 <b>Здравствуйте!</b>\n\n"
            "Вчера вы интересовались тарифом ✨ <b>{name}</b>, но ещё не завершили оплату 🤔\n\n"
            "💰 Цена: <b>{price}</b>\n"
            "👥 {people}\n"
            "🎁 {gifts}\n\n"
            "⏳ Места ограничены — не упустите эту возможность!\n"
            "Нажмите кнопку ниже, чтобы оформить тариф прямо сейчас 👇"
        ),
        "about_us": (
            "🦅 <b>Delta Tour</b> — работаем для вас с 2021 года, более 5 лет опыта.\n\n"
            "🏆 2023 год — лидер продаж по направлению Шарм-эль-Шейх\n"
            "🏆 2024-2025 годы — лидер продаж по направлению Турция\n\n"
            "Мы организуем туры по направлениям Турция, Шарм-эль-Шейх, Вьетнам, "
            "Таиланд, Бали, Куала-Лумпур, Грузия и Азербайджан. Кроме того, "
            "занимаемся индивидуальными и экскурсионными турами в любой город мира, "
            "а также групповыми и корпоративными поездками.\n\n"
            "Каждое путешествие начинается с нашего опыта и вашего доверия.\n\n"
            "👥 Более 10 000 наших клиентов уже отправились в незабываемое путешествие, "
            "из них 500+ клиентов успешно получили шенгенскую визу ✅"
        ),
        "location_caption": (
            "📍 <b>Delta Tour — Юнусабадский филиал</b>\n\n"
            "Ждём вас в нашем <b>Юнусабадском филиале</b>! ☕️\n"
            "Приходите — вместе спланируем <b>путешествие вашей мечты</b> ✈️\n\n"
            "📞 +998 90 823 90 00 | +998 90 814 90 00"
        ),
        "phone_reply": "👤 <b>Связь с менеджером:</b>\n\nTelegram: {admin}\n{phones}",
        "greeting_reply": "И вам здравствуйте! Чем можем помочь? 😊",
        "thanks_reply": "Не за что! Всегда к вашим услугам 🦅",
        "menu_tariffs": "🎫 Оформить подписку",
        "menu_manager": "💬 Связь с менеджером",
        "menu_info": "ℹ️ Информация",
        "menu_location": "📍 Адрес",
        "menu_free_channel": "🎁 Бесплатный канал",
        "menu_premium_channel": "💎 Премиум канал",
        "menu_complaint": "📝 Предложения и жалобы",
        "info_about_btn": "🏢 О нас",
        "info_license_btn": "📜 Лицензия",
        "license_caption": "📜 Официальные документы Delta Tour",
        "free_channel_text": "🆓 Добро пожаловать в наш бесплатный канал!",
        "free_channel_btn": "Перейти в канал",
        "premium_channel_text": "💎 Это закрытый Premium канал. Для вступления нажмите на ссылку ниже (доступ открывается после подтверждения оплаты).",
        "premium_channel_btn": "Перейти в канал",
        "complaint_prompt": "📝 Ваше мнение важно для нас! Напишите ваше предложение или жалобу — мы обязательно рассмотрим её.",
        "complaint_thanks": "✅ Спасибо! Ваше сообщение принято, мы скоро его рассмотрим.",
        # ---------- ВАУЧЕР ----------
        "menu_voucher": "🎟 Регистрация ваучера",
        "menu_start": "🚀 Старт",
        "greeting": (
            "🦅 <b>DELTA TOUR PREMIUM</b>\n\n"
            "Здравствуйте, уважаемый турист!\n\n"
            "Добро пожаловать в Delta Tour Premium.\n\n"
            "Каждое путешествие начинается с нашего опыта и вашего доверия.\n\n"
            "👥 Более 10 000 наших клиентов уже отправились в незабываемое путешествие, "
            "из них 500+ клиентов успешно получили шенгенскую визу ✅\n\n"
            "👇 <b>Выберите нужный раздел в меню ниже</b>"
        ),
        "voucher_terms": (
            "🎁 <b>ВАУЧЕР «ТЕЗ НАТИЖА 7» — $300</b>\n\n"
            "Поздравляем! 🎉 Как участник <b>«Тез Натижа 7»</b>, вы получили <b>туристический ваучер на $300</b>.\n\n"
            "✈️ Хотите, чтобы ваучер <b>действовал 6 месяцев</b>, или хотите <b>подарить его близкому</b>? "
            "Тогда <b>активируйте его прямо сейчас!</b>\n"
            "💳 Стоимость активации — всего <b>{act_price} сум</b>.\n\n"
            "📌 <b>УСЛОВИЯ ВАУЧЕРА:</b>\n\n"
            "1️⃣ Активированный ваучер действует <b>6 месяцев</b>.\n"
            "2️⃣ Ваучер можно использовать <b>один раз, для себя</b>.\n"
            "3️⃣ <b>Подарить</b> — переоформление стоит <b>300 000 сум</b>.\n"
            "4️⃣ Если купите тур <b>в течение 5 дней</b> — активация <b>не нужна</b> ✅\n"
            "5️⃣ На турпакет <b>от $2500</b> — ваучер действует <b>полностью, $300</b>.\n"
            "6️⃣ На турпакет <b>дешевле $2500</b> — действует <b>$150</b>.\n"
            "7️⃣ Ваучер <b>не обменивается на деньги</b>." "\n\n"
            "⏳ Оплатите <b>{act_price} сум</b> и сохраните <b>возможность на $300</b> на 6 месяцев — "
            "планируйте поездку в удобное для вас время!\n\n"
            "👇 Нажмите кнопку <b>«✅ Активировать»</b>"
        ),
        "voucher_register_btn": "✅ Активировать — {act_price} сум",
        "voucher_gift_btn": "🎁 Подарить — {gift_price} сум",
        "voucher_ask_name": "✍️ <b>Пожалуйста, напишите ваши имя и фамилию:</b>",
        "voucher_ask_phone": "📱 Теперь отправьте <b>ваш номер телефона</b> — нажмите кнопку <b>«📱 Отправить номер»</b> ниже:",
        "voucher_share_phone_btn": "📱 Отправить номер",
        "voucher_bad_phone": "⚠️ Номер выглядит неверно. Нажмите кнопку <b>«📱 Отправить номер»</b> или напишите в формате <b>+998 90 123 45 67</b>.",
        "voucher_ask_code": (
            "🎟 <b>Напишите последние 3 цифры номера вашего ваучера:</b>\n\n"
            "Например, если на ваучере написано <b>{prefix}125</b> — напишите <b>125</b>."
        ),
        "voucher_bad_code": "⚠️ Напишите только <b>3 цифры</b>. Например: <b>125</b>",
        "voucher_checking": "🔎 Проверяем...",
        "voucher_not_found": "❌ Ваучер с номером <b>{code}</b> не найден. Проверьте номер и напишите снова.\n\n<i>Осталось попыток: {left}</i>",
        "voucher_busy": (
            "⚠️ Ваучер <b>{code}</b> <b>уже зарегистрирован</b>.\n\n"
            "Если это ваш ваучер, свяжитесь с менеджером: {admin}\n📞 {phones}\n\n"
            "<i>Осталось попыток: {left}</i>"
        ),
        "voucher_used": "⚠️ Ваучер <b>{code}</b> <b>уже использован</b> или аннулирован.",
        "voucher_blocked": "⛔️ Слишком много неверных попыток. Пожалуйста, попробуйте <b>через 1 час</b> или напишите менеджеру: {admin}",
        "voucher_api_error": "⚠️ Сейчас не удалось проверить. Попробуйте чуть позже или напишите менеджеру: {admin}",
        "voucher_ok_code": "✅ Ваучер <b>{code}</b> найден!",
        "voucher_ask_gift_name": "🎁 <b>Пожалуйста, напишите имя и фамилию человека, которому хотите подарить ваучер:</b>",
        "voucher_ask_gift_phone": (
            "📱 <b>Напишите номер телефона получателя подарка или ваш номер:</b>\n\n"
            "<i>Например: +998 90 123 45 67 — или нажмите кнопку «📱 Отправить номер» ниже</i>"
        ),
        "voucher_confirm": (
            "📋 <b>Ваши данные:</b>\n\n"
            "🎟 Ваучер: <b>{code}</b>\n"
            "👤 Имя и фамилия: <b>{name}</b>\n"
            "📱 Телефон: <b>{phone}</b>\n"
            "{gift_part}"
            "💰 Оплата: <b>{price} сум</b>\n"
            "⏳ Срок: <b>{months} месяцев</b>\n\n"
            "❓ <b>Вы ознакомились с условиями ваучера на {months} месяцев?</b>"
        ),
        "voucher_gift_part": "🎁 Кому: <b>{gift_name}</b> ({gift_phone})\n",
        "voucher_agree_btn": "✅ Да, ознакомился и согласен",
        "voucher_show_terms_btn": "📄 Посмотреть условия",
        "voucher_pay_info": (
            "💳 <b>Сумма оплаты: {price} сум</b>\n\n"
            "1️⃣ Нажмите кнопку <b>«💳 Оплатить»</b> — откроется страница Payme.\n\n"
            "2️⃣ На странице Payme укажите:\n"
            "👤 <b>Имя:</b> {name}\n"
            "📄 <b>Номер договора:</b> <code>{code}</code>\n"
            "💰 <b>Сумма:</b> {price} сум\n\n"
            "3️⃣ После оплаты отправьте <b>скриншот чека в этот бот</b>.\n\n"
            "После проверки чека ваучер будет <b>зарегистрирован</b>, и вы получите уведомление ✅"
        ),
        "voucher_wait_receipt": "📸 Отправьте сюда <b>скриншот (фото)</b> чека об оплате.",
        "voucher_receipt_received": "✅ Чек получен! После проверки ваучер будет активирован — <b>скоро сообщим</b> 🙌",
        "voucher_activated": (
            "🎉 <b>Ваш ваучер активирован!</b>\n\n"
            "🎟 Номер ваучера: <b>{code}</b>\n"
            "⏳ Действует до: <b>{until}</b>\n\n"
            "Для выбора тура напишите или позвоните нашему менеджеру. "
            "<b>Принесите бумажный ваучер в офис</b> и <b>не забудьте назвать его номер!</b>\n\n"
            "📞 {phones}\n💬 {admin}"
        ),
        "voucher_gift_done": (
            "🎁 <b>Ваш подарочный ваучер готов!</b>\n\n"
            "🎟 Номер ваучера: <b>{code}</b>\n"
            "{name_line}"
            "⏳ Действует до: <b>{until}</b>\n\n"
            "💝 Теперь <b>передайте ваучер человеку, которому вы его дарите</b>.\n\n"
            "Он может <b>прийти к нам в офис</b> или <b>связаться с нами</b>. При покупке турпакета, "
            "<b>назвав номер ваучера</b>, он получит <b>скидку до $300</b>! ✈️\n\n"
            "📞 {phones}\n💬 {admin}"
        ),
        "voucher_rejected": (
            "⚠️ К сожалению, ваша оплата <b>не подтверждена</b>.\n\n"
            "Пожалуйста, свяжитесь с менеджером: {admin}\n📞 {phones}"
        ),
        "voucher_cancel_btn": "❌ Отмена",
        "voucher_cancelled": (
            "❌ Регистрация отменена.\n\n"
            "🎁 Но <b>ваш ваучер на $300</b> всё ещё ждёт вас! Если передумаете — нажмите кнопку "
            "<b>«🎟 Регистрация ваучера»</b>."
        ),
        "premium_intro": (
            "💎 <b>ПРЕМИУМ КАНАЛ DELTA TOUR</b>\n\n"
            "Что вас ждёт в этом канале:\n\n"
            "💎 Эксклюзивные туры по доступным ценам\n"
            "💰 Гарантированная экономия в каждом туре — от 100$ до нескольких тысяч долларов\n"
            "🛂 Скидка <b>70%</b> на услуги шенгенской визы и профессиональная помощь\n"
            "🎁 Уникальные подарки в каждом тарифе\n\n"
            "Подпишитесь прямо сейчас и одним из первых получите эти возможности.\n\n"
            "⏳ Места ограничены — выберите подходящий тариф 👇"
        ),
        "voucher_terms_only": (
            "📌 <b>УСЛОВИЯ ВАУЧЕРА:</b>\n\n"
            "1️⃣ Активированный ваучер действует <b>6 месяцев</b>.\n"
            "2️⃣ Ваучер можно использовать <b>один раз, для себя</b>.\n"
            "3️⃣ <b>Подарить</b> — переоформление стоит <b>300 000 сум</b>.\n"
            "4️⃣ Если купите тур <b>в течение 5 дней</b> — активация <b>не нужна</b> ✅\n"
            "5️⃣ На турпакет <b>от $2500</b> — ваучер действует <b>полностью, $300</b>.\n"
            "6️⃣ На турпакет <b>дешевле $2500</b> — действует <b>$150</b>.\n"
            "7️⃣ Ваучер <b>не обменивается на деньги</b>." "\n\n"
            "❓ <b>Вы ознакомились с условиями?</b>"
        ),
        "voucher_pay_btn": "💳 Оплатить (Payme)",
        "voucher_start": (
            "🎁 <b>ВАУЧЕР «ТЕЗ НАТИЖА 7» — $300</b>\n\n"
            "Поздравляем! 🎉 Как участник <b>«Тез Натижа 7»</b>, вы получили <b>туристический ваучер на $300</b>.\n\n"
            "✈️ Хотите, чтобы ваучер <b>действовал 6 месяцев</b>, или хотите <b>подарить его близкому</b>? "
            "Тогда <b>активируйте его прямо сейчас!</b>\n\n"
            "👇 <b>Выберите нужную кнопку:</b>"
        ),
        "reminders_off": "🔕 Напоминания отключены. При необходимости воспользуйтесь меню ниже.",
        "voucher_restart": (
            "⚠️ Извините, процесс регистрации прервался.\n\n"
            "Пожалуйста, нажмите <b>«🎟 Регистрация ваучера»</b> и начните заново."
        ),
        "voucher_gift_pay_info": (
            "🎁 <b>Подарочный ваучер: {code}</b>\n"
            "👤 Кому: <b>{name}</b>\n\n"
            "💳 <b>Сумма оплаты: {price} сум</b>\n\n"
            "1️⃣ Нажмите кнопку <b>«💳 Оплатить»</b> — откроется страница Payme.\n\n"
            "2️⃣ На странице Payme укажите:\n"
            "👤 <b>Имя:</b> {name}\n"
            "📄 <b>Номер договора:</b> <code>{code}</code>\n"
            "💰 <b>Сумма:</b> {price} сум\n\n"
            "3️⃣ После оплаты отправьте <b>скриншот чека в этот бот</b>.\n\n"
            "После проверки чека <b>подарочный ваучер будет готов</b>, и вы получите уведомление ✅"
        ),
        "voucher_gift_name_line": "👤 Кому: <b>{name}</b>\n",
        "voucher_gift_receipt_received": "✅ Чек получен! После проверки <b>подарочный ваучер будет готов</b> — скоро сообщим 🙌",
    },
}

# ==========================================
# BAYRAMLAR — avtomatik tabriklash (ikki tilda)
# ==========================================

HOLIDAYS = {
    "01-01": {
        "uz": ("🎉 <b>Yangi yil bilan tabriklaymiz!</b>\n\n"
               "Delta Tour jamoasi sizga yangi yilda yangi manzillar, unutilmas "
               "sayohatlar va baxtli lahzalar tilaydi! 🥂✈️"),
        "ru": ("🎉 <b>С Новым годом!</b>\n\n"
               "Команда Delta Tour желает вам новых направлений, незабываемых "
               "путешествий и счастливых моментов в новом году! 🥂✈️"),
        "sticker": "holiday",
    },
    "03-21": {
        "uz": ("🌸 <b>Navro'z bayrami muborak bo'lsin!</b>\n\n"
               "Yangi bahor, yangi umidlar va yangi sayohatlar bilan! "
               "Delta Tour jamoasidan issiq tabriklar. 🌿"),
        "ru": ("🌸 <b>С праздником Навруз!</b>\n\n"
               "С новой весной, новыми надеждами и новыми путешествиями! "
               "Тёплые поздравления от команды Delta Tour. 🌿"),
        "sticker": "holiday",
    },
    "09-01": {
        "uz": ("🇺🇿 <b>Mustaqillik kuningiz muborak bo'lsin!</b>\n\n"
               "Delta Tour jamoasi sizni mamlakatimiz mustaqilligi bayrami bilan "
               "tabriklaydi! 🎊"),
        "ru": ("🇺🇿 <b>С Днём независимости!</b>\n\n"
               "Команда Delta Tour поздравляет вас с праздником независимости "
               "нашей страны! 🎊"),
        "sticker": "holiday",
    },
    # ⚠️ MUHIM: Qurbon hayiti sanasi har yili o'zgaradi (hijriy taqvim bo'yicha).
    "06-17": {
        "uz": ("🕌 <b>Qurbon hayiti muborak bo'lsin!</b>\n\n"
               "Delta Tour jamoasi sizni muqaddas Qurbon hayiti bayrami bilan "
               "tabriklaydi! Uy-joyingizga tinchlik, oilangizga baraka tilaymiz."),
        "ru": ("🕌 <b>С праздником Курбан-байрам!</b>\n\n"
               "Команда Delta Tour поздравляет вас со священным праздником "
               "Курбан-байрам! Желаем мира вашему дому и благополучия вашей семье."),
        "sticker": "qurbon_hayit",
    },
}

bot = telebot.TeleBot(BOT_TOKEN)

pending_users = {}

# Taklif/shikoyat kutilayotgan foydalanuvchilar (chat_id to'plami)
awaiting_complaint = set()

# Vaucher: QR orqali kelib, hali til tanlamaganlar
voucher_pending_start = set()
# Vaucher rasmiylashtirish jarayonidagi foydalanuvchilar:
# chat_id -> {"step": ..., "mode": "activate"/"gift", "name", "phone", ...}
voucher_state = {}


# ==========================================
# Foydalanuvchilarni saqlash
# ==========================================

def load_users():
    try:
        with open(USERS_FILE, "r") as f:
            return set(json.load(f))
    except (FileNotFoundError, json.JSONDecodeError):
        return set()


def save_user(chat_id):
    users = load_users()
    if chat_id not in users:
        users.add(chat_id)
        with open(USERS_FILE, "w") as f:
            json.dump(list(users), f)


def send_sticker_safe(chat_id, sticker_key):
    sticker_id = STICKERS.get(sticker_key)
    if sticker_id:
        try:
            bot.send_sticker(chat_id, sticker_id)
        except Exception as e:
            print(f"Stiker yuborishda xatolik ({sticker_key}): {e}")


# ==========================================
# Til bilan ishlash
# ==========================================

def load_langs():
    try:
        with open(LANG_FILE, "r") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def save_lang(chat_id, lang):
    langs = load_langs()
    langs[str(chat_id)] = lang
    with open(LANG_FILE, "w") as f:
        json.dump(langs, f)


def get_lang(chat_id):
    langs = load_langs()
    return langs.get(str(chat_id))


# ==========================================
# Pastki (doimiy) menyu klaviaturasi
# ==========================================

class RawKeyboard(types.JsonSerializable):
    """Telegram'ga to'g'ridan-to'g'ri JSON yuboriladigan klaviatura
    (rangli tugma — "style" — uchun, kutubxona versiyasiga bog'liq bo'lmasin)."""

    def __init__(self, data):
        self.data = data

    def to_json(self):
        return json.dumps(self.data, ensure_ascii=False)

    def to_dict(self):
        return self.data


def get_main_reply_keyboard(lang):
    t = TEXTS[lang]
    rows = [
        [{"text": t["menu_voucher"]}],                                    # butun qator
        [{"text": t["menu_tariffs"]}, {"text": t["menu_manager"]}],
        [{"text": t["menu_location"]}, {"text": t["menu_info"]}],
        [{"text": t["menu_free_channel"]}, {"text": t["menu_premium_channel"]}],
        [{"text": t["menu_complaint"]}],                                  # butun qator
    ]
    return RawKeyboard({"keyboard": rows, "resize_keyboard": True})


def get_menu_action_map():
    """Matn -> (action, lang) lug'atini quradi, ikkala til uchun ham."""
    mapping = {}
    actions = [
        "menu_tariffs", "menu_manager", "menu_info", "menu_location",
        "menu_free_channel", "menu_premium_channel", "menu_complaint",
        "menu_voucher", "menu_start",
    ]
    for lang in ("uz", "ru"):
        for action in actions:
            label = TEXTS[lang][action]
            mapping[label] = (action, lang)
    return mapping


# ==========================================
# Asosiy menyuni yuborish (til tanlangandan keyin)
# ==========================================

def send_main_menu(chat_id, lang):
    """Salomlashuv: qisqa xush kelibsiz matni va pastki menyu."""
    try:
        with open(WELCOME_VIDEO_NOTE, "rb") as video:
            bot.send_video_note(chat_id, video)
    except FileNotFoundError:
        pass
    send_sticker_safe(chat_id, "welcome")
    bot.send_message(chat_id, TEXTS[lang]["greeting"], parse_mode="HTML",
                     reply_markup=get_main_reply_keyboard(lang))


def send_premium_intro(chat_id, lang, user=None):
    """"Obuna bo'lish" bo'limi: Premium kanal haqida va tariflar."""
    remind_add(chat_id, lang, "obuna", user, "Obuna bo'limini ochdi")
    t = TEXTS[lang]
    markup = types.InlineKeyboardMarkup(row_width=1)
    for key, tariff in TARIFFS[lang].items():
        markup.add(
            types.InlineKeyboardButton(
                f"{tariff['emoji']} {tariff['name']} — {tariff['price']}", callback_data=f"tariff_{key}"
            )
        )
    markup.add(types.InlineKeyboardButton(t["all_info_btn"], callback_data="all_info"))
    bot.send_message(chat_id, t["premium_intro"], parse_mode="HTML", reply_markup=markup)


# ==========================================
# /start — til tanlash yoki asosiy menyu
# ==========================================

@bot.message_handler(commands=["start"])
def send_welcome(message):
    save_user(message.chat.id)
    lang = get_lang(message.chat.id)

    # QR koddan kelgan bo'lsa: /start vaucher
    parts = message.text.split(maxsplit=1)
    start_param = parts[1].strip().lower() if len(parts) > 1 else ""
    from_voucher_qr = start_param.startswith(VOUCHER_START_PARAM)
    if from_voucher_qr:
        voucher_pending_start.add(message.chat.id)

    if lang is not None and from_voucher_qr:
        voucher_pending_start.discard(message.chat.id)
        bot.send_message(message.chat.id, TEXTS[lang]["greeting"], parse_mode="HTML",
                         reply_markup=get_main_reply_keyboard(lang))
        send_voucher_terms(message.chat.id, lang, message.from_user)
        return

    if lang is None:
        markup = types.InlineKeyboardMarkup(row_width=2)
        markup.add(
            types.InlineKeyboardButton("🇺🇿 O'zbekcha", callback_data="setlang_uz"),
            types.InlineKeyboardButton("🇷🇺 Русский", callback_data="setlang_ru"),
        )
        bot.send_message(
            message.chat.id,
            TEXTS["uz"]["choose_language"],
            reply_markup=markup,
        )
    else:
        send_main_menu(message.chat.id, lang)


@bot.message_handler(commands=["vaucher"])
def cmd_voucher(message):
    save_user(message.chat.id)
    lang = get_lang(message.chat.id) or DEFAULT_LANG
    send_voucher_terms(message.chat.id, lang, message.from_user)


@bot.message_handler(commands=["menejer"])
def cmd_manager(message):
    save_user(message.chat.id)
    lang = get_lang(message.chat.id) or DEFAULT_LANG
    send_manager_contact(message.chat.id, lang)


@bot.message_handler(commands=["myid"])
def myid(message):
    bot.reply_to(message, f"Sizning chat ID: <code>{message.chat.id}</code>", parse_mode="HTML")


@bot.callback_query_handler(func=lambda call: call.data.startswith("setlang_"))
def set_language(call):
    lang = call.data.replace("setlang_", "")
    save_lang(call.message.chat.id, lang)
    bot.answer_callback_query(call.id)
    chat_id = call.message.chat.id
    if chat_id in voucher_pending_start:
        # QR orqali kelgan — to'g'ridan-to'g'ri vaucher shartlarini ko'rsatamiz
        voucher_pending_start.discard(chat_id)
        bot.send_message(chat_id, TEXTS[lang]["greeting"], parse_mode="HTML",
                         reply_markup=get_main_reply_keyboard(lang))
        send_voucher_terms(chat_id, lang, call.from_user)
        return
    send_main_menu(chat_id, lang)


# ==========================================
# Barcha tariflarni bitta xabarda ko'rsatish
# ==========================================

def send_tariffs_overview(chat_id, lang):
    t = TEXTS[lang]
    text = t["all_tariffs_title"]
    for tariff in TARIFFS[lang].values():
        text += (
            f"{tariff['emoji']} <b>{tariff['name']}</b> — {tariff['overview_line']}\n"
            f"👥 {tariff['people']}\n"
            f"🎁 {tariff['gifts']}\n\n"
        )
    markup = types.InlineKeyboardMarkup(row_width=1)
    for key, tariff in TARIFFS[lang].items():
        markup.add(
            types.InlineKeyboardButton(
                f"{tariff['emoji']} {tariff['name']}", callback_data=f"tariff_{key}"
            )
        )
    markup.add(types.InlineKeyboardButton(t["note_btn"], callback_data="show_note"))
    bot.send_message(chat_id, text, parse_mode="HTML", reply_markup=markup, disable_web_page_preview=True)


@bot.callback_query_handler(func=lambda call: call.data == "show_note")
def show_note(call):
    lang = get_lang(call.message.chat.id) or DEFAULT_LANG
    bot.send_message(call.message.chat.id, TEXTS[lang]["tariffs_note"], parse_mode="HTML", disable_web_page_preview=True)
    bot.answer_callback_query(call.id)


@bot.callback_query_handler(func=lambda call: call.data == "all_info")
def show_all(call):
    lang = get_lang(call.message.chat.id) or DEFAULT_LANG
    send_tariffs_overview(call.message.chat.id, lang)
    bot.answer_callback_query(call.id)


# ==========================================
# Bitta tarifni ko'rsatish + to'lov tugmasi
# ==========================================

@bot.callback_query_handler(func=lambda call: call.data.startswith("tariff_"))
def show_tariff(call):
    key = call.data.replace("tariff_", "")
    lang = get_lang(call.message.chat.id) or DEFAULT_LANG
    t = TEXTS[lang]
    tariff = TARIFFS[lang][key]
    user_id = call.from_user.id

    pending_users[user_id] = {"tariff": key, "confirmed": False, "lang": lang}
    remind_add(call.message.chat.id, lang, "obuna", call.from_user, f"Tarif tanladi: {tariff['name']}")

    text = t["tariff_detail"].format(
        name=tariff["name"], period=tariff["period"], price=tariff["price"],
        people=tariff["people"], gifts=tariff["gifts"], admin=ADMIN_USERNAME,
    )

    markup = types.InlineKeyboardMarkup(row_width=1)
    markup.add(types.InlineKeyboardButton(t["pay_btn"], url=PAYMENT_LINK))
    markup.add(types.InlineKeyboardButton(t["paid_btn"], callback_data=f"paid_{key}"))
    markup.add(types.InlineKeyboardButton(t["back_btn"], callback_data="back_to_menu"))

    bot.send_message(call.message.chat.id, text, parse_mode="HTML", reply_markup=markup)
    bot.answer_callback_query(call.id)


# ==========================================
# "To'lov qildim" bosilganda
# ==========================================

@bot.callback_query_handler(func=lambda call: call.data.startswith("paid_"))
def paid_confirmation(call):
    key = call.data.replace("paid_", "")
    lang = get_lang(call.message.chat.id) or DEFAULT_LANG
    t = TEXTS[lang]
    tariff_name = TARIFFS[lang][key]["name"]
    user = call.from_user

    if user.id in pending_users:
        pending_users[user.id]["confirmed"] = True
    remind_stop(call.message.chat.id, "obuna", "Bajarildi", f"«To'lov qildim» bosdi: {tariff_name}")

    send_sticker_safe(call.message.chat.id, "thanks_for_choosing")

    text = t["paid_confirmation"].format(name=tariff_name, admin=ADMIN_USERNAME)
    bot.send_message(call.message.chat.id, text, parse_mode="HTML")
    bot.answer_callback_query(call.id, t["paid_answer"])


# ==========================================
# Manzil, Ma'lumot (Biz haqimizda / Litsenziya)
# ==========================================

def send_location(chat_id, lang):
    send_sticker_safe(chat_id, "logo")
    bot.send_location(chat_id, OFFICE_LATITUDE, OFFICE_LONGITUDE)
    try:
        with open(OFFICE_PHOTO, "rb") as photo:
            bot.send_photo(chat_id, photo, caption=TEXTS[lang]["location_caption"], parse_mode="HTML")
    except FileNotFoundError:
        pass


def send_info_menu(chat_id, lang):
    t = TEXTS[lang]
    markup = types.InlineKeyboardMarkup(row_width=1)
    markup.add(types.InlineKeyboardButton(t["info_about_btn"], callback_data="info_about"))
    markup.add(types.InlineKeyboardButton(t["info_license_btn"], callback_data="info_license"))
    bot.send_message(chat_id, t["menu_info"], reply_markup=markup)


@bot.callback_query_handler(func=lambda call: call.data == "info_about")
def info_about(call):
    lang = get_lang(call.message.chat.id) or DEFAULT_LANG
    bot.send_message(call.message.chat.id, TEXTS[lang]["about_us"], parse_mode="HTML")
    bot.answer_callback_query(call.id)


@bot.callback_query_handler(func=lambda call: call.data == "info_license")
def info_license(call):
    lang = get_lang(call.message.chat.id) or DEFAULT_LANG
    for doc_path in LICENSE_DOCS:
        try:
            with open(doc_path, "rb") as doc:
                bot.send_document(call.message.chat.id, doc)
        except FileNotFoundError:
            print(f"Hujjat topilmadi: {doc_path}")
    bot.answer_callback_query(call.id)


# ==========================================
# Kanal tugmalari
# ==========================================

def send_free_channel(chat_id, lang):
    t = TEXTS[lang]
    markup = types.InlineKeyboardMarkup(row_width=1)
    markup.add(types.InlineKeyboardButton(t["free_channel_btn"], url=FREE_CHANNEL_LINK))
    bot.send_message(chat_id, t["free_channel_text"], reply_markup=markup)


def send_premium_channel(chat_id, lang):
    t = TEXTS[lang]
    markup = types.InlineKeyboardMarkup(row_width=1)
    markup.add(types.InlineKeyboardButton(t["premium_channel_btn"], url=CHANNEL_INVITE_LINK))
    bot.send_message(chat_id, t["premium_channel_text"], reply_markup=markup)


# ==========================================
# Menejer bilan bog'lanish (telefon)
# ==========================================

def send_manager_contact(chat_id, lang):
    send_sticker_safe(chat_id, "phone")
    phone_label = "Telefon" if lang == "uz" else "Телефон"
    phones_text = "\n".join(f"{phone_label}: {p}" for p in PHONE_NUMBERS)
    text = TEXTS[lang]["phone_reply"].format(phones=phones_text, admin=ADMIN_USERNAME)
    bot.send_message(chat_id, text, parse_mode="HTML")


# ==========================================
# Taklif va shikoyatlar
# ==========================================

def start_complaint(chat_id, lang):
    awaiting_complaint.add(chat_id)
    bot.send_message(chat_id, TEXTS[lang]["complaint_prompt"])


def forward_complaint(message, lang):
    awaiting_complaint.discard(message.chat.id)
    user = message.from_user
    if ADMIN_CHAT_ID:
        try:
            username_part = f"@{user.username}" if user.username else "username yo'q"
            info = f"📝 Yangi murojaat:\n{user.first_name} ({username_part}, id: {user.id})\n\n{message.text}"
            bot.send_message(ADMIN_CHAT_ID, info)
        except Exception as e:
            print(f"Murojaatni yuborishda xatolik: {e}")
    else:
        print(f"ADMIN_CHAT_ID sozlanmagan! Murojaat: {message.text}")
    bot.send_message(message.chat.id, TEXTS[lang]["complaint_thanks"])


# ==========================================
# Orqaga qaytish
# ==========================================

@bot.callback_query_handler(func=lambda call: call.data == "back_to_menu")
def back_to_menu(call):
    lang = get_lang(call.message.chat.id) or DEFAULT_LANG
    bot.answer_callback_query(call.id)
    send_tariffs_overview(call.message.chat.id, lang)


# ==========================================
# KUNLIK ESLATMALAR (5 kun, har kuni 11:00)
# Ro'yxat Google Sheets "ESLATMALAR" varag'ida turadi,
# eslatmalarni Apps Script o'zi yuboradi (Render qayta ishga tushsa ham yo'qolmaydi).
# ==========================================

import queue as _queue
_api_queue = _queue.Queue()


def _api_worker():
    # Bitta navbat — LIDLAR'ga yozuvlar aynan bosilgan tartibda boradi
    while True:
        action, data = _api_queue.get()
        try:
            voucher_api(action, **data)
        except Exception as e:
            print(f"Fon so'rovida xatolik ({action}): {e}")


threading.Thread(target=_api_worker, daemon=True).start()


def _api_background(action, **data):
    _api_queue.put((action, data))


def tg_name(user):
    if user is None:
        return ""
    name = " ".join(x for x in [getattr(user, "first_name", ""), getattr(user, "last_name", "")] if x)
    if getattr(user, "username", None):
        name += f" (@{user.username})"
    return name


def remind_add(chat_id, lang, turi, user=None, bosqich=""):
    """Mijoz bo'limga kirdi — LIDLAR bazasiga yozamiz va eslatma ro'yxatiga qo'shamiz."""
    _api_background("remind_add", chatId=str(chat_id), lang=lang, turi=turi, tg=tg_name(user), bosqich=bosqich)


def lead(chat_id, turi, **fields):
    """LIDLAR bazasidagi qatorni yangilaydi (bosqich, ism, telefon, vaucher...)."""
    _api_background("lead", chatId=str(chat_id), turi=turi, **fields)


def remind_stop(chat_id, turi, reason, bosqich=""):
    _api_background("remind_stop", chatId=str(chat_id), turi=turi, reason=reason, bosqich=bosqich)


@bot.callback_query_handler(func=lambda call: call.data in ("rem_vaucher", "rem_obuna"))
def reminder_open(call):
    chat_id = call.message.chat.id
    lang = get_lang(chat_id) or DEFAULT_LANG
    bot.answer_callback_query(call.id)
    if call.data == "rem_vaucher":
        send_voucher_terms(chat_id, lang, call.from_user)
    else:
        send_premium_intro(chat_id, lang, call.from_user)


@bot.callback_query_handler(func=lambda call: call.data.startswith("rem_off_"))
def reminder_off(call):
    chat_id = call.message.chat.id
    lang = get_lang(chat_id) or DEFAULT_LANG
    turi = call.data.replace("rem_off_", "")
    remind_stop(chat_id, turi, "O'chirildi")
    bot.answer_callback_query(call.id)
    try:
        bot.edit_message_reply_markup(chat_id, call.message.message_id, reply_markup=None)
    except Exception:
        pass
    bot.send_message(chat_id, TEXTS[lang]["reminders_off"])


# ==========================================
# VAUCHER BO'LIMI («Tez Natija 7»)
# Ma'lumotlar Google Sheets "Vaucherlar TN7" jadvalida saqlanadi
# (Apps Script orqali: check / reserve / activate / release)
# ==========================================

# Noto'g'ri raqam urinishlari: chat_id -> {"count": int, "blocked_until": float}
voucher_wrong = {}


def voucher_api(action, **data):
    """Google Sheets jadvaliga so'rov. Xatolikda None qaytaradi."""
    payload = {"secret": VOUCHER_API_SECRET, "action": action}
    payload.update(data)
    try:
        r = requests.post(VOUCHER_API_URL, json=payload, timeout=30)
        return r.json()
    except Exception as e:
        print(f"Vaucher API xatoligi ({action}): {e}")
        return None


def add_months(d, months):
    month = d.month - 1 + months
    year = d.year + month // 12
    month = month % 12 + 1
    leap = year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)
    days_in_month = [31, 29 if leap else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][month - 1]
    return datetime.date(year, month, min(d.day, days_in_month))


def voucher_fmt(lang, key, **extra):
    """Vaucher matnlarini umumiy qiymatlar bilan to'ldiradi."""
    values = dict(
        free_days=VOUCHER_FREE_DAYS, months=VOUCHER_LONG_MONTHS,
        act_price=VOUCHER_ACTIVATION_PRICE, gift_price=VOUCHER_GIFT_PRICE,
        admin=ADMIN_USERNAME, phones=" | ".join(PHONE_NUMBERS), prefix=VOUCHER_PREFIX,
    )
    values.update(extra)
    return TEXTS[lang][key].format(**values)


def voucher_cancel_markup(lang):
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton(TEXTS[lang]["voucher_cancel_btn"], callback_data="vch_cancel"))
    return markup


def voucher_is_blocked(chat_id):
    info = voucher_wrong.get(chat_id)
    return bool(info and info.get("blocked_until", 0) > time.time())


def voucher_add_wrong(chat_id):
    """Noto'g'ri urinishni sanaydi. Qolgan urinishlar sonini qaytaradi."""
    info = voucher_wrong.setdefault(chat_id, {"count": 0, "blocked_until": 0})
    info["count"] += 1
    left = VOUCHER_MAX_WRONG - info["count"]
    if left <= 0:
        info["count"] = 0
        info["blocked_until"] = time.time() + VOUCHER_BLOCK_SECONDS
    return max(left, 0)


def voucher_action_markup(lang):
    markup = types.InlineKeyboardMarkup(row_width=1)
    markup.add(types.InlineKeyboardButton(voucher_fmt(lang, "voucher_register_btn"), callback_data="vch_register"))
    markup.add(types.InlineKeyboardButton(voucher_fmt(lang, "voucher_gift_btn"), callback_data="vch_gift"))
    return markup


def send_voucher_terms(chat_id, lang, user=None):
    """Vaucher bo'limi: qisqa tushuntirish + Shartlar / Ro'yxatdan o'tkazish / Sovg'a tugmalari."""
    if voucher_state.get(chat_id, {}).get("step") != "waiting_admin":
        voucher_state.pop(chat_id, None)
    remind_add(chat_id, lang, "vaucher", user, "Vaucher bo'limini ochdi")
    # Shartlar bu yerda chiqmaydi — ular ro'yxatdan o'tishda, "Tanishib chiqdingizmi?" bosqichida ko'rsatiladi
    bot.send_message(chat_id, voucher_fmt(lang, "voucher_start"), parse_mode="HTML",
                     reply_markup=voucher_action_markup(lang))


@bot.callback_query_handler(func=lambda call: call.data in ("vch_register", "vch_gift"))
def voucher_start_flow(call):
    chat_id = call.message.chat.id
    lang = get_lang(chat_id) or DEFAULT_LANG
    bot.answer_callback_query(call.id)
    if voucher_is_blocked(chat_id):
        bot.send_message(chat_id, voucher_fmt(lang, "voucher_blocked"), parse_mode="HTML")
        return
    mode = "register" if call.data == "vch_register" else "gift"
    voucher_state[chat_id] = {"step": "name", "mode": mode, "lang": lang}
    lead(chat_id, "vaucher", yonalish="Sovg'a" if mode == "gift" else "Faollashtirish",
         bosqich="Ro'yxatni boshladi", tg=tg_name(call.from_user))
    key = "voucher_ask_gift_name" if mode == "gift" else "voucher_ask_name"
    bot.send_message(chat_id, TEXTS[lang][key], parse_mode="HTML",
                     reply_markup=voucher_cancel_markup(lang))


@bot.callback_query_handler(func=lambda call: call.data == "vch_cancel")
def voucher_cancel(call):
    chat_id = call.message.chat.id
    lang = get_lang(chat_id) or DEFAULT_LANG
    bot.answer_callback_query(call.id)
    if voucher_state.get(chat_id, {}).get("step") == "waiting_admin":
        return  # chek allaqachon yuborilgan — admin qaroriga qadar bekor qilinmaydi
    voucher_state.pop(chat_id, None)
    lead(chat_id, "vaucher", bosqich="❌ Bekor qildi")
    bot.send_message(chat_id, TEXTS[lang]["voucher_cancelled"], parse_mode="HTML",
                     reply_markup=get_main_reply_keyboard(lang))


@bot.callback_query_handler(func=lambda call: call.data == "vch_terms_c")
def voucher_show_terms_again(call):
    chat_id = call.message.chat.id
    lang = get_lang(chat_id) or DEFAULT_LANG
    bot.answer_callback_query(call.id)
    t = TEXTS[lang]
    # Shartlar va "Ha, roziman" tugmasi bitta xabarda — tugmalar shartlarning tagida turadi
    markup = types.InlineKeyboardMarkup(row_width=1)
    markup.add(types.InlineKeyboardButton(t["voucher_agree_btn"], callback_data="vch_agree"))
    markup.add(types.InlineKeyboardButton(t["voucher_cancel_btn"], callback_data="vch_cancel"))
    bot.send_message(chat_id, voucher_fmt(lang, "voucher_terms_only"), parse_mode="HTML", reply_markup=markup)


def clean_phone(raw):
    digits = "".join(ch for ch in (raw or "") if ch.isdigit())
    if len(digits) == 9:
        digits = "998" + digits
    if len(digits) == 12 and digits.startswith("998"):
        return "+" + digits
    return None


def voucher_ask_phone(chat_id, lang, gift=False):
    t = TEXTS[lang]
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, one_time_keyboard=True)
    markup.add(types.KeyboardButton(t["voucher_share_phone_btn"], request_contact=True))
    key = "voucher_ask_gift_phone" if gift else "voucher_ask_phone"
    bot.send_message(chat_id, t[key], parse_mode="HTML", reply_markup=markup)


def voucher_check_code(chat_id, state, user_id, digits):
    """Raqamni jadvaldan tekshiradi. To'g'ri bo'lsa True."""
    lang = state["lang"]
    t = TEXTS[lang]
    code = VOUCHER_PREFIX + digits
    bot.send_message(chat_id, t["voucher_checking"])
    res = voucher_api("check", code=code)
    if not res or not res.get("ok"):
        bot.send_message(chat_id, voucher_fmt(lang, "voucher_api_error"), parse_mode="HTML")
        return False

    status = str(res.get("status", ""))
    own_active = (state["mode"] == "gift" and status == "Aktiv"
                  and str(res.get("tgId", "")) == str(user_id))
    if status == "Bo'sh" or own_active:
        voucher_wrong.pop(chat_id, None)
        state["code"] = code
        lead(chat_id, "vaucher", vaucher=code, bosqich="Vaucher raqami to'g'ri")
        bot.send_message(chat_id, voucher_fmt(lang, "voucher_ok_code", code=code), parse_mode="HTML")
        return True

    lead(chat_id, "vaucher", bosqich=f"Noto'g'ri/band raqam: {code}")
    left = voucher_add_wrong(chat_id)
    if status == "notfound":
        key = "voucher_not_found"
    elif status in ("Ishlatildi", "Bekor"):
        key = "voucher_used"
    else:  # Aktiv (boshqa odamniki) yoki Kutilmoqda
        key = "voucher_busy"
    bot.send_message(chat_id, voucher_fmt(lang, key, code=code, left=left), parse_mode="HTML")
    if left == 0:
        voucher_state.pop(chat_id, None)
        bot.send_message(chat_id, voucher_fmt(lang, "voucher_blocked"), parse_mode="HTML",
                         reply_markup=get_main_reply_keyboard(lang))
    return False


def voucher_send_confirm(chat_id, state):
    lang = state["lang"]
    t = TEXTS[lang]
    price = VOUCHER_GIFT_PRICE if state["mode"] == "gift" else VOUCHER_ACTIVATION_PRICE
    state["price"] = price
    state["step"] = "confirm"
    gift_part = ""
    if state["mode"] == "gift":
        gift_part = voucher_fmt(lang, "voucher_gift_part", gift_name=state["gift_name"],
                                gift_phone=state["gift_phone"])
    markup = types.InlineKeyboardMarkup(row_width=1)
    markup.add(types.InlineKeyboardButton(t["voucher_agree_btn"], callback_data="vch_agree"))
    markup.add(types.InlineKeyboardButton(t["voucher_show_terms_btn"], callback_data="vch_terms_c"))
    markup.add(types.InlineKeyboardButton(t["voucher_cancel_btn"], callback_data="vch_cancel"))
    bot.send_message(chat_id, voucher_fmt(lang, "voucher_confirm", code=state["code"], name=state["name"],
                                          phone=state["phone"], gift_part=gift_part, price=price),
                     parse_mode="HTML", reply_markup=markup)


def voucher_handle_input(message, phone_from_contact=None):
    """Vaucher jarayonida kelgan matn yoki kontaktni qayta ishlaydi."""
    chat_id = message.chat.id
    state = voucher_state[chat_id]
    lang = state["lang"]
    t = TEXTS[lang]
    step = state["step"]
    text = (message.text or "").strip()

    if step == "name":
        if len(text) < 3:
            bot.send_message(chat_id, t["voucher_ask_name"], parse_mode="HTML")
            return
        state["name"] = text
        lead(chat_id, "vaucher", ism=text, bosqich="Ism yozdi")
        if state["mode"] == "gift":
            state["gift_name"] = text
        state["step"] = "phone"
        voucher_ask_phone(chat_id, lang, gift=state["mode"] == "gift")

    elif step == "phone":
        phone = clean_phone(phone_from_contact or text)
        if not phone:
            bot.send_message(chat_id, t["voucher_bad_phone"], parse_mode="HTML")
            return
        state["phone"] = phone
        lead(chat_id, "vaucher", telefon=phone, bosqich="Telefon qoldirdi")
        if state["mode"] == "gift":
            state["gift_phone"] = phone
        state["step"] = "code"
        bot.send_message(chat_id, voucher_fmt(lang, "voucher_ask_code"), parse_mode="HTML",
                         reply_markup=get_main_reply_keyboard(lang))

    elif step == "code":
        if voucher_is_blocked(chat_id):
            voucher_state.pop(chat_id, None)
            bot.send_message(chat_id, voucher_fmt(lang, "voucher_blocked"), parse_mode="HTML")
            return
        digits = text.replace(" ", "")
        if digits.upper().startswith(VOUCHER_PREFIX):
            digits = digits[len(VOUCHER_PREFIX):]
        if not (len(digits) == 3 and digits.isdigit()):
            bot.send_message(chat_id, t["voucher_bad_code"], parse_mode="HTML")
            return
        if not voucher_check_code(chat_id, state, message.from_user.id, digits):
            return
        if state["mode"] == "gift":
            state["price"] = VOUCHER_GIFT_PRICE
            voucher_send_payment(chat_id, state)
        else:
            voucher_send_confirm(chat_id, state)

    elif step == "gift_name":
        if len(text) < 3:
            bot.send_message(chat_id, t["voucher_ask_gift_name"], parse_mode="HTML")
            return
        state["gift_name"] = text
        state["step"] = "gift_phone"
        bot.send_message(chat_id, t["voucher_ask_gift_phone"], parse_mode="HTML")

    elif step == "gift_phone":
        phone = clean_phone(phone_from_contact or text)
        if not phone:
            bot.send_message(chat_id, t["voucher_bad_phone"], parse_mode="HTML")
            return
        state["gift_phone"] = phone
        voucher_send_confirm(chat_id, state)

    elif step == "confirm":
        voucher_send_confirm(chat_id, state)

    elif step == "receipt":
        bot.send_message(chat_id, t["voucher_wait_receipt"], parse_mode="HTML",
                         reply_markup=voucher_cancel_markup(lang))


@bot.callback_query_handler(func=lambda call: call.data == "vch_agree")
def voucher_agree(call):
    chat_id = call.message.chat.id
    state = voucher_state.get(chat_id)
    bot.answer_callback_query(call.id)
    if not state or state.get("step") != "confirm":
        return
    voucher_send_payment(chat_id, state)


def voucher_send_payment(chat_id, state):
    lang = state["lang"]
    t = TEXTS[lang]
    state["step"] = "receipt"
    markup = types.InlineKeyboardMarkup(row_width=1)
    markup.add(types.InlineKeyboardButton(t["voucher_pay_btn"], url=PAYMENT_LINK))
    markup.add(types.InlineKeyboardButton(t["voucher_cancel_btn"], callback_data="vch_cancel"))
    lead(chat_id, "vaucher", bosqich="💳 To'lovga o'tdi")
    key = "voucher_gift_pay_info" if state["mode"] == "gift" else "voucher_pay_info"
    bot.send_message(chat_id, voucher_fmt(lang, key, price=state["price"],
                                          name=state["name"], code=state["code"]),
                     parse_mode="HTML", reply_markup=markup)


def voucher_admin_card(state, user, title):
    username_part = f"@{user.username}" if user.username else "username yo'q"
    kind_text = (f"🎁 Sovg'a — {VOUCHER_GIFT_PRICE} so'm" if state.get("mode") == "gift"
                 else f"✅ {VOUCHER_LONG_MONTHS} oyga ro'yxat — {VOUCHER_ACTIVATION_PRICE} so'm")
    text = (
        f"{title}\n\n"
        f"🎟 Vaucher: <b>{state.get('code')}</b>\n"
        f"📅 Turi: <b>{kind_text}</b>\n\n"
        f"{'🎁 Kimga' if state.get('mode') == 'gift' else '👤'} <b>{state.get('name')}</b>\n"
        f"📱 {state.get('phone')}\n"
        f"💬 {'Yuborgan: ' if state.get('mode') == 'gift' else ''}{username_part} (id: <code>{user.id}</code>)"
    )
    return text


def notify_voucher_admins(text, markup=None, photo_id=None, document_id=None):
    for admin_id in VOUCHER_ADMIN_IDS:
        try:
            if photo_id:
                bot.send_photo(admin_id, photo_id, caption=text, parse_mode="HTML", reply_markup=markup)
            elif document_id:
                bot.send_document(admin_id, document_id, caption=text, parse_mode="HTML", reply_markup=markup)
            else:
                bot.send_message(admin_id, text, parse_mode="HTML", reply_markup=markup)
        except Exception as e:
            print(f"Adminga vaucher xabarini yuborishda xatolik ({admin_id}): {e}")


@bot.message_handler(content_types=["photo", "document"],
                     func=lambda m: voucher_state.get(m.chat.id, {}).get("step") == "receipt")
def voucher_receipt(message):
    chat_id = message.chat.id
    state = voucher_state[chat_id]
    lang = state["lang"]
    user = message.from_user
    photo_id = message.photo[-1].file_id if message.photo else None
    document_id = message.document.file_id if (not photo_id and message.document) else None

    # Vaucherni jadvalda band qilamiz (Kutilmoqda)
    res = voucher_api(
        "reserve", code=state["code"], ism=state.get("name"), telefon=state.get("phone"),
        tgId=str(user.id), tgUser=f"@{user.username}" if user.username else "",
        turi="Sovg'a" if state["mode"] == "gift" else f"{VOUCHER_LONG_MONTHS} oy",
        sovgaIsm=state.get("gift_name", ""), sovgaTel=state.get("gift_phone", ""),
    )
    if not res or not res.get("ok"):
        if res and res.get("error") == "busy":
            bot.send_message(chat_id, voucher_fmt(lang, "voucher_busy", code=state["code"], left="—"),
                             parse_mode="HTML")
            notify_voucher_admins(
                voucher_admin_card(state, user, "⚠️ <b>CHEK KELDI, LEKIN VAUCHER BAND</b> — mijoz bilan bog'laning"),
                photo_id=photo_id, document_id=document_id)
            voucher_state.pop(chat_id, None)
        else:
            bot.send_message(chat_id, voucher_fmt(lang, "voucher_api_error"), parse_mode="HTML")
        return

    state["step"] = "waiting_admin"
    remind_stop(chat_id, "vaucher", "Bajarildi", "📸 Chek yubordi")
    num = state["code"][len(VOUCHER_PREFIX):]
    mode = "g" if state["mode"] == "gift" else "r"
    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.add(
        types.InlineKeyboardButton("✅ Tasdiqlash", callback_data=f"vadm_ok_{mode}_{chat_id}_{num}"),
        types.InlineKeyboardButton("❌ Rad etish", callback_data=f"vadm_no_{mode}_{chat_id}_{num}"),
    )
    card = voucher_admin_card(state, user, "💳 <b>VAUCHER TO'LOVI — chekni tekshiring</b>")
    card += f"\n\n💰 Summa: <b>{state.get('price')} so'm</b>"
    notify_voucher_admins(card, markup, photo_id=photo_id, document_id=document_id)
    rkey = "voucher_gift_receipt_received" if state["mode"] == "gift" else "voucher_receipt_received"
    bot.send_message(chat_id, TEXTS[lang][rkey], parse_mode="HTML",
                     reply_markup=get_main_reply_keyboard(lang))


@bot.callback_query_handler(func=lambda call: call.data.startswith("vadm_"))
def voucher_admin_decision(call):
    if call.from_user.id not in VOUCHER_ADMIN_IDS:
        bot.answer_callback_query(call.id, "Ruxsat yo'q")
        return
    try:
        _, decision, mode, user_chat_id, num = call.data.split("_")
        user_chat_id = int(user_chat_id)
    except ValueError:
        bot.answer_callback_query(call.id, "Xato tugma")
        return
    code = VOUCHER_PREFIX + num
    lang = get_lang(user_chat_id) or DEFAULT_LANG

    if decision == "ok":
        today = datetime.date.today()
        until_str = add_months(today, VOUCHER_LONG_MONTHS).strftime("%d.%m.%Y")
        res = voucher_api("activate", code=code, sana=today.strftime("%d.%m.%Y"), muddat=until_str)
        if not res or not res.get("ok"):
            status = (res or {}).get("status", "jadvalga ulanib bo'lmadi")
            bot.answer_callback_query(call.id, f"Bajarilmadi: {status}. Jadvalni tekshiring.", show_alert=True)
            return
        key = "voucher_gift_done" if mode == "g" else "voucher_activated"
        st = voucher_state.get(user_chat_id) or {}
        name_line = voucher_fmt(lang, "voucher_gift_name_line", name=st["name"]) if st.get("name") else ""
        try:
            send_sticker_safe(user_chat_id, "thanks_for_choosing")
            bot.send_message(user_chat_id, voucher_fmt(lang, key, code=code, until=until_str, name_line=name_line),
                             parse_mode="HTML", reply_markup=get_main_reply_keyboard(lang))
        except Exception as e:
            print(f"Mijozga vaucher xabarini yuborishda xatolik: {e}")
        result = f"\n\n✅ TASDIQLANDI — {code}, {until_str} gacha"
        lead(user_chat_id, "vaucher", bosqich=f"✅ Faollashtirildi ({until_str} gacha)")
        bot.answer_callback_query(call.id, f"Tasdiqlandi: {code}")
    else:
        res = voucher_api("release", code=code)
        if not res or not res.get("ok"):
            status = (res or {}).get("status", "jadvalga ulanib bo'lmadi")
            bot.answer_callback_query(call.id, f"Bajarilmadi: {status}. Jadvalni tekshiring.", show_alert=True)
            return
        try:
            bot.send_message(user_chat_id, voucher_fmt(lang, "voucher_rejected"), parse_mode="HTML")
        except Exception as e:
            print(f"Mijozga rad xabarini yuborishda xatolik: {e}")
        result = "\n\n❌ RAD ETILDI"
        lead(user_chat_id, "vaucher", bosqich="❌ To'lov rad etildi")
        bot.answer_callback_query(call.id, "Rad etildi")
    voucher_state.pop(user_chat_id, None)

    # Admin xabaridagi tugmalarni olib tashlab, natijani yozib qo'yamiz
    try:
        if call.message.caption is not None:
            bot.edit_message_caption(call.message.caption + result, call.message.chat.id, call.message.message_id)
        else:
            bot.edit_message_text((call.message.text or "") + result, call.message.chat.id, call.message.message_id)
    except Exception as e:
        print(f"Admin xabarini yangilashda xatolik: {e}")


@bot.message_handler(content_types=["contact"],
                     func=lambda m: voucher_state.get(m.chat.id, {}).get("step") in ("phone", "gift_phone"))
def voucher_contact(message):
    voucher_handle_input(message, phone_from_contact=message.contact.phone_number)


# ==========================================
# BARCHA MATNLI XABARLARNI BOSHQARISH
# (menyu tugmalari, taklif/shikoyat, salom, rahmat, telefon so'rovi)
# ==========================================

PHONE_KEYWORDS = [
    "raqam", "nomer", "telefon", "bog'lanish", "boglanish",
    "aloqa", "call", "qongiroq", "qo'ng'iroq",
    "номер", "телефон", "связь", "звонок",
]
GREETING_KEYWORDS = ["salom", "assalomu", "assalom", "hello", "hi", "привет", "здравств"]
THANKS_KEYWORDS = ["rahmat", "raxmat", "tashakkur", "spasibo", "thanks", "спасибо", "благодар"]

MENU_ACTION_MAP = get_menu_action_map()


@bot.message_handler(func=lambda message: message.text and not message.text.startswith("/"))
def handle_text(message):
    chat_id = message.chat.id
    text = message.text
    lang = get_lang(chat_id) or DEFAULT_LANG

    # 1) Pastki menyu tugmalaridan biri bosilganmi?
    if text in MENU_ACTION_MAP:
        action, btn_lang = MENU_ACTION_MAP[text]
        lang = btn_lang  # tugma matni qaysi tilga tegishli bo'lsa, o'shani ishlatamiz
        # Menyu bosilsa, tugallanmagan vaucher jarayoni bekor bo'ladi
        # (to'lov/chek bosqichidagi ariza saqlanib qoladi)
        if voucher_state.get(chat_id, {}).get("step") not in ("waiting_admin", "receipt"):
            voucher_state.pop(chat_id, None)
        if action != "menu_complaint":
            awaiting_complaint.discard(chat_id)
        if action == "menu_start":
            send_main_menu(chat_id, lang)
        elif action == "menu_voucher":
            send_voucher_terms(chat_id, lang, message.from_user)
        elif action == "menu_tariffs":
            send_premium_intro(chat_id, lang, message.from_user)
        elif action == "menu_manager":
            send_manager_contact(chat_id, lang)
        elif action == "menu_info":
            send_info_menu(chat_id, lang)
        elif action == "menu_location":
            send_location(chat_id, lang)
        elif action == "menu_free_channel":
            send_free_channel(chat_id, lang)
        elif action == "menu_premium_channel":
            send_premium_channel(chat_id, lang)
        elif action == "menu_complaint":
            start_complaint(chat_id, lang)
        return

    # 1.5) Vaucher rasmiylashtirish jarayonida bo'lsa
    if chat_id in voucher_state and voucher_state[chat_id].get("step") != "waiting_admin":
        voucher_handle_input(message)
        return

    # 1.6) Vaucher raqamiga o'xshash xabar keldi, lekin jarayon yo'q (masalan, bot qayta ishga tushgan)
    stripped = text.strip().upper().replace(VOUCHER_PREFIX, "")
    if chat_id not in awaiting_complaint and len(stripped) == 3 and stripped.isdigit():
        bot.send_message(chat_id, TEXTS[lang]["voucher_restart"], parse_mode="HTML",
                         reply_markup=get_main_reply_keyboard(lang))
        return

    # 2) Taklif/shikoyat matnini kutayotgan bo'lsak - shu xabarni yo'naltiramiz
    if chat_id in awaiting_complaint:
        forward_complaint(message, lang)
        return

    # 3) Telefon so'ralganda
    if any(kw in text.lower() for kw in PHONE_KEYWORDS):
        send_manager_contact(chat_id, lang)
        return

    # 4) Salomlashish
    if any(kw in text.lower() for kw in GREETING_KEYWORDS):
        send_sticker_safe(chat_id, "va_alaykum")
        bot.send_message(chat_id, TEXTS[lang]["greeting_reply"])
        return

    # 5) Rahmat
    if any(kw in text.lower() for kw in THANKS_KEYWORDS):
        send_sticker_safe(chat_id, "thanks")
        bot.send_message(chat_id, TEXTS[lang]["thanks_reply"])
        return


# ==========================================
# Bayram kunlarida avtomatik tabriklash
# ==========================================

def load_holiday_log():
    try:
        with open(HOLIDAY_LOG_FILE, "r") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def save_holiday_log(log):
    with open(HOLIDAY_LOG_FILE, "w") as f:
        json.dump(log, f)


def check_holidays():
    while True:
        today = datetime.date.today()
        today_key = today.strftime("%m-%d")
        year_key = str(today.year)

        if today_key in HOLIDAYS:
            log = load_holiday_log()
            already_sent = log.get(today_key) == year_key

            if not already_sent:
                holiday = HOLIDAYS[today_key]
                sticker_key = holiday["sticker"]
                users = load_users()
                print(f"Bayram tabrigi yuborilmoqda: {today_key} -> {len(users)} foydalanuvchiga")
                for chat_id in users:
                    try:
                        lang = get_lang(chat_id) or DEFAULT_LANG
                        text = holiday[lang]
                        send_sticker_safe(chat_id, sticker_key)
                        bot.send_message(chat_id, text, parse_mode="HTML")
                        time.sleep(0.1)
                    except Exception as e:
                        print(f"Tabrik yuborishda xatolik ({chat_id}): {e}")

                log[today_key] = year_key
                save_holiday_log(log)

        time.sleep(3600)


# ==========================================
# Admin uchun: tasdiqlangach kanalga link yuborish
# ==========================================

@bot.message_handler(commands=["approve"])
def approve_user(message):
    try:
        target_username = message.text.split()[1]
        bot.reply_to(
            message,
            f"{target_username} uchun kanal havolasi tayyorlandi:\n{CHANNEL_INVITE_LINK}\n\n"
            f"Buni mijozga qo'lda yuboring (hozircha avtomatik yuborish yo'q)."
        )
    except IndexError:
        bot.reply_to(message, "Foydalanish: /approve @username")


# ==========================================
# Botni ishga tushirish
# ==========================================

app = Flask(__name__)


@app.route("/")
def home():
    return "Delta Tour Premium bot ishlamoqda!"


def setup_menu_button():
    """Xabar yozish joyidagi ko'k «Menu» tugmasi: /start buyrug'i."""
    try:
        bot.set_my_commands([
            types.BotCommand("start", "Botni ishga tushirish"),
            types.BotCommand("vaucher", "Vaucherni ro'yxatdan o'tkazish"),
            types.BotCommand("menejer", "Menejer bilan aloqa"),
        ])
        bot.set_my_commands([
            types.BotCommand("start", "Запустить бота"),
            types.BotCommand("vaucher", "Регистрация ваучера"),
            types.BotCommand("menejer", "Связь с менеджером"),
        ], language_code="ru")
        bot.set_chat_menu_button(menu_button=types.MenuButtonCommands("commands"))
    except Exception as e:
        print(f"Menu tugmasini sozlashda xatolik: {e}")


def run_bot():
    setup_menu_button()
    print("Bot ishga tushdi...")
    bot.infinity_polling()


if __name__ == "__main__":
    threading.Thread(target=run_bot).start()
    threading.Thread(target=check_holidays, daemon=True).start()
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
