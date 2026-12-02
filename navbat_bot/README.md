# 🛂 Chegara navbat boti (cgr.qoldau.kz)

Mijozlar Telegram bot orqali Qozog'iston chegarasidan o'tish uchun elektron navbatga ariza beradi.
Navbat **cgr.qoldau.kz** saytida operator akkaunti orqali olinadi: avtomatik (brauzer robot) yoki operator qo'lda.

## Imkoniyatlar

**Mijoz uchun** (3 tilda: 🇺🇿 o'zbekcha, 🇷🇺 ruscha, 🇰🇿 qozoqcha — birinchi kirishda tanlanadi, «🌐 Til» tugmasi bilan o'zgartiriladi)
- 🚗 Navbat olish: punkt → yo'nalish → transport → davlat raqami → tirkama → haydovchi → telefon → sana → tasdiqlash → 💳 to'lov
- 📋 Arizalarim: holatini ko'rish, bekor qilish
- 🎉 Navbat olinganda xabar, talon va skrinshot keladi
- 📞 Operatorga savol yozish (operator reply qilib javob beradi)

**Admin (operator) uchun**: `/admin` yoki «⚙️ Admin panel»
- Har bir yangi ariza tugmalar bilan keladi: 🤖 Avto-band qilish / ✅ Navbat olindi / 👨‍💼 Qo'lda olaman / ❌ Rad etish
- «✅ Navbat olindi» bosilgach talon matni, skrinshoti yoki PDF yuboriladi va u mijozga yetib boradi
- 🧾 Kartaga o'tkazma cheklari «✅ To'lov tushdi / ❌ To'lov topilmadi» tugmalari bilan keladi
- 💵 To'lovlar va tushum: bugun / shu oy / jami, qaytarilishi kerak bo'lgan summa, oxirgi to'lovlar
  va barcha to'lovlar ro'yxati Excel (CSV) faylda
- Kutilayotgan arizalar, statistika, sayt sessiyasini tekshirish, 💰 hamyon balansi (skrinshot)
- `/broadcast`: barcha mijozlarga xabar yuborish

## O'rnatish

```bash
cd navbat_bot
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
playwright install chromium
cp .env.example .env      # ichini to'ldiring: BOT_TOKEN, ADMIN_IDS ...
python -m bot.main
```

Docker: `docker build -t navbat-bot . && docker run -d --env-file .env -v $(pwd)/data:/app/data navbat-bot`

Bot shu ko'rinishda **darhol ishlaydi**: arizalarni yig'adi, operator saytda navbatni qo'lda oladi va bot orqali mijozga yuboradi.

## ✏️ Nimani qayerdan o'zgartirish mumkin

| Nimani | Qaysi fayl | Izoh |
|---|---|---|
| Token, adminlar, narxlar, karta raqami, Click/Payme tokeni, operator telefoni | `.env` | Notepad bilan oching |
| Bot matnlari (uz/ru/kk) | `bot/i18n.py` | `{name}`, `{id}` kabi qavsli so'zlarga tegmang |
| Chegara punktlari ro'yxati | `bot/config.py` → `CHECKPOINTS` | |
| Saytda avto-band qilish qadamlari | `qoldau_scenario.json` | |

Har qanday o'zgarishdan keyin botni qayta ishga tushiring (qora oynani yopib, `start.bat` ni qayta bosing).

## 💳 Mijozdan to'lov olish

Narx transport turiga qarab `.env` da belgilanadi (`PRICE_TRUCK`, `PRICE_CAR`, `PRICE_BUS`, so'mda).
Narx `0` bo'lsa, shu transport uchun to'lov so'ralmaydi. Ariza **to'lovdan keyingina** operatorga yuboriladi.

Ikki usul bor. Biri yoki ikkalasini yoqish mumkin:

| Usul | Qanday ishlaydi | Yoqish |
|---|---|---|
| **Click / Payme** | Mijoz Telegram ichida karta bilan to'laydi, bot to'lovni avtomatik tasdiqlaydi | @BotFather → botingiz → *Payments* → Click yoki Payme → olingan tokenni `PAYMENT_PROVIDER_TOKEN` ga yozing |
| **Kartaga o'tkazma** | Mijoz kartangizga pul o'tkazib, chek skrinshotini yuboradi, operator tugma bilan tasdiqlaydi | `CARD_NUMBER` va `CARD_HOLDER` ni yozing |

- Avval BotFather bergan **test** token bilan sinab ko'ring (test kartalar bilan, haqiqiy pul yechilmaydi).
- Click/Payme ulanishi uchun ular bilan shartnoma (merchant akkaunt) kerak bo'ladi.
- To'langan ariza rad etilsa yoki mijoz uni bekor qilsa, bot adminga 💸 «pulni qaytaring» deb xabar beradi.
  Pulni qaytarish Click/Payme kabineti yoki karta orqali qo'lda qilinadi.
- Ikki marta to'lov yoki eskirgan summa bloklanadi: Telegram to'lovdan oldin ariza holati va narxi tekshiriladi.

## Saytda avtomatik navbat olishni yoqish

1. **Saytga kirish (bir marta):**
   ```bash
   python -m bot.qoldau.login
   ```
   Brauzer ochiladi. cgr.qoldau.kz ga odatdagidek kiring, keyin terminalda Enter bosing.
   Sessiya `data/qoldau_session.json` ga saqlanadi. Server ekransiz bo'lsa, buni o'z kompyuteringizda qiling
   va faylni serverga ko'chiring. Sessiya tugasa, bot adminlarga 🔐 xabar yuboradi: shu qadamni qaytaring.

2. **Saytdagi tugma va maydonlarni yozib olish:**
   ```bash
   python -m bot.qoldau.record
   ```
   Saytda bitta navbatni qo'lda oling. Ochilgan Inspector har bir bosish uchun selektorni ko'rsatadi.

3. **`qoldau_scenario.json` ni to'ldiring.** `booking.steps` ichidagi namunaviy selektorlarni
   (`select[name='checkpoint']` va h.k.) haqiqiylari bilan almashtiring, so'ng `"configured": true` qiling.
   `{plate}`, `{date}`, `{checkpoint_name}` kabi o'zgaruvchilar ariza ma'lumotlari bilan to'ldiriladi.
   `CHECKPOINTS` dagi nomlar (`bot/config.py`) saytdagi ro'yxat bilan bir xil bo'lishi kerak.

4. Admin panelda arizadagi «🤖 Avto-band qilish» tugmasi bilan sinab ko'ring.
   Hammasi ishlasa, `.env` da `AUTO_BOOK=1` qiling: bot yangi arizalarni har 30 soniyada o'zi band qiladi.
   3 ta urinishdan keyin ham bo'lmasa, ariza skrinshot bilan operatorga o'tadi.

## Tuzilma

```
bot/
  main.py            ishga tushirish
  config.py          sozlamalar, punktlar ro'yxati
  i18n.py            barcha matnlar 3 tilda
  middleware.py      foydalanuvchi tilini aniqlash
  db.py              SQLite (foydalanuvchilar, arizalar)
  handlers/client.py mijoz menyusi va ariza jarayoni
  handlers/admin.py  admin panel, ariza amallari
  handlers/support.py savollarni operatorga yuborish
  handlers/payment.py to'lov (Click/Payme, kartaga o'tkazma)
  worker.py          avto-band qilish fon jarayoni
  qoldau/client.py   sayt bilan ishlovchi brauzer robot
  qoldau/login.py    sessiyani saqlash
  qoldau/record.py   selektorlarni yozib olish
qoldau_scenario.json saytdagi qadamlar (kod o'zgartirmasdan sozlanadi)
```

## Muhim
- Saytning foydalanish shartlari va qonunchilikka rioya qiling. Hamyondan to'lov sizning akkauntingizdan yechiladi.
- `.env` va `data/` (sessiya cookie'lari) ni hech kimga bermang. Ular git'ga qo'shilmaydi.
