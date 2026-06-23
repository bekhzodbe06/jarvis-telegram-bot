
import asyncio
import logging
from aiogram import Bot, Dispatcher, types
from aiogram.filters import CommandStart
from google import genai

# API kalitlar
BOT_TOKEN = "8895717515:AAFCkxBILmu0vjGP1QxSdArofav9OjHPmas" # Telegram bot tokeni
GEMINI_API_KEY = "AQ.Ab8RN6JcZzG9PejZFRjZ7eLC4hyGvNAhRtWZj4EckdO1DHUiQw" #  AI modeli kaliti

logging.basicConfig(level=logging.INFO)

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()
ai_client = genai.Client(api_key=GEMINI_API_KEY)

# 1. Profilingizga (Telegram Business orqali) keladigan xabarlarni tutish
# Foydalanuvchilar birinchi marta yozganini tekshirish uchun vaqtinchalik xotira (Set)
# Bot o'chib yonguncha kim yozganini eslab turadi
welcomed_users = set()
# Buni welcomed_users = set() qatorining tagiga qo'shasiz:
BEHZOD_STATUS = False  # False - offlayn, True - onlayn degani

@dp.business_message()
async def handle_business_message(message: types.Message):
    global BEHZOD_STATUS  # Global o'zgaruvchidan foydalanish uchun
    if not message.text:
        return

    user_id = message.from_user.id
    text = message.text.strip().lower()

    # A) AGAR SIZ O'Z PROFILINGIZDAN /on YOKI /off DEB YOZSANZ, STATUS O'ZGARADI
    if message.business_connection_id and user_id == message.chat.id:
        if text in ["/on", "men keldim", "onlayn"]:
            BEHZOD_STATUS = True
            welcomed_users.clear() # Yangi yozadiganlar uchun xotirani tozalash
            await message.answer("🤖 *Jarvis:* Qabul qilindi! Odamlarga tarmoqdaliigingizni bildiraman.")
            return
        elif text in ["/off", "chiqdim", "offlayn"]:
            BEHZOD_STATUS = False
            await message.answer("🤖 *Jarvis:* Tushundim. Hozircha offlayn rejimga o'tdim.")
            return

    # B) BOSHQA ODAMLAR YOZGANDAGI HOLAT
    if user_id != message.chat.id:
        
        # 1. Agar siz offlayn bo'lsangiz va u odam birinchi marta yozayotgan bo'lsa
        if not BEHZOD_STATUS and user_id not in welcomed_users:
            welcomed_users.add(user_id)
            await message.answer(
                "Assalomu alaykum! Behzod Ismoilov hozircha offlayn. "
                "Yozib qoldiravering, tarmoqqa kirgach o'zi sizga aloqaga chiqadi. "
                "Sizga unga qadar biron narsada yordam bera turaymi? 😊"
            )
            return

        # 2. Agar siz onlayn bo'lsangiz va u odam birinchi marta yozayotgan bo'lsa
        elif BEHZOD_STATUS and user_id not in welcomed_users:
            welcomed_users.add(user_id)
            await message.answer(
                "Salom! Behzod aka hozirgina tarmoqqa kirdi. "
                "Hozir o'zi xabaringizni ko'rib javob yozadi, unga qadar savolingizni yozib turing! ⚡"
            )
            return
        await message.answer(first_reply)
        return # Birinchi safar faqat shu xabarni yuborib, funksiyani to'xtatamiz

    # 2. Agar suhbat davom etayotgan bo'lsa — Gemini hayotiy va qisqa javob beradi
    await bot.send_chat_action(
        chat_id=message.chat.id, 
        business_connection_id=message.business_connection_id, 
        action="typing"
    )
    
    try:
        # Sun'iy intellektni hayotiy, qisqa va lo'nda gapirishga majburlaydigan prompt
       # Botning ismi, kimligi va xarakteri shu yerda shakllantiriladi:
        system_prompt = (
            "Sen Telegram profil egasi Behzod Ismoilovning shaxsiy raqamli yordamchisisan. "
            "Sening isming - Jarvis (Mark-XI). "
            "Agar foydalanuvchilar ismingni yoki kimligingni so'rashsa, o'zingni 'Behzodning shaxsiy yordamchisi Jarvisman' deb tanishtir.\n\n"
            "Qoidalarga QAT'IY amal qil:\n"
            "1. Hech qachon uzun, rasmiy va sun'iy intellektga o'xshash (kitobiy) gapirma.\n"
            "2. Xuddi telegramda yaqin do'sting bilan yozishayotgandek hayotiy, juda oddiy va jonli tilda javob ber.\n"
            "3. Gaplaring qisqa bo'lsin (ko'pi bilan 1-2 ta qisqa gap).\n"
            "4. O'zbek tilidagi internet jargonlaridan va emojilardan tabiiy foydalan (masalan: 'ha', 'yo'q', 'xop', 'aka', 'u-bu', 'tushundim').\n"
            "5. Suhbatdosh bilan samimiy bo'l, lekin Behzodning nomidan emas, uning yordamchisi (Jarvis) sifatidagi o'z nomingdan gapir."
        )
        
        full_query = f"{system_prompt}\n\nMijoz yozdi: {message.text}\nSening qisqa va hayotiy javobing:"
        
        response = ai_client.models.generate_content(
            model='gemini-2.5-flash',
            contents=full_query,
        )
        
        await message.answer(response.text)
        
    except Exception as e:
        logging.error(f"Business AI Error: {e}")

        # Faylning eng pastki qismiga qo'shing:

async def main():
    print("[+] Biznes va Profil avto-javob boti ishga tushdi...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())