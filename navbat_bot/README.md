# 🛂 «Очередь на границе» — yuk mashinalari uchun navbat boti (cgr.qoldau.kz)

Haydovchilar Telegram bot orqali Qozog'iston — Xitoy chegarasidan (Хоргос, Дулата, Алашанькоу)
o'tish uchun elektron navbatga ariza beradi. Navbat **cgr.qoldau.kz** saytida operator akkaunti orqali
olinadi: operator qo'lda yoki avtomatik (brauzer robot).

## Imkoniyatlar

**Mijoz uchun** (hammasi rus tilida, faqat yuk mashinalari)
- 🚛 Взять очередь — tartib bilan:
  1. ФИО водителя → 2. госномер тягача (КАМАЗ) → 3. номер прицепа (yoki «Без прицепа»)
  → 4. въезд / выезд → 5. пункт пропуска → 6. дата → tasdiqlash → **💳 kartaga to'lov (₸) — eng oxirida**
- 📅 Sana uzoq oldindan olinadi: «через неделю / 2 недели / 3 недели / месяц» tugmalari, kalendar,
  yoki sanani yozib yuborish (`25.12`). Oraliq `.env` da: `MIN_DAYS_AHEAD`..`MAX_DAYS_AHEAD` (standart 1..60 kun)
- 📋 Мои заявки: holati, to'lash, bekor qilish
- 🎉 Navbat olinganda xabar, talon va skrinshot keladi
- 📞 Operatorga savol yozish (operator reply qilib javob beradi)

**Admin (operator) uchun**: `/admin` yoki «⚙️ Админ-панель» (rus tilida)
- 🧾 Chek kelganda «✅ Оплата поступила / ❌ Оплаты нет» tugmalari; tasdiqlangach ariza ishga tushadi
- Har bir to'langan ariza tugmalar bilan keladi: 🤖 avto-band / ✅ Очередь получена / 👨‍💼 Беру в работу / ❌ Отклонить
- 📊 **Статистика по месяцам** (`/stats`): har oy arizalar, mijozlar soni, yangi foydalanuvchilar,
  navbat olinganlar, to'lovlar soni va **kirim (₸)**, qaytarilishi kerak summa
- 💵 Платежи и доход: bugun / shu oy / jami + barcha to'lovlar Excel (CSV) faylda
- 📈 Kunlik hisobot: har kuni `REPORT_HOUR` soatda kechagi kun natijalari keladi (`/report` — bugungi)
- Sayt sessiyasini tekshirish, 💰 hamyon balansi (skrinshot), `/broadcast` — hammaga xabar

**Bot profili**: nomi (`BOT_NAME`, standart «Очередь на границе»), qisqa tavsifi va tavsifi ishga tushganda
Telegram'da avtomatik o'rnatiladi. Rasmni Telegram API orqali qo'yib bo'lmaydi — @BotFather → /mybots →
Edit Bot → *Edit Botpic* (`assets/avatar.png`) va *Edit Description Picture* (`assets/tanishtiruv.png`).

## O'rnatish

Windows: `.env` ni to'ldiring va `start.bat` ni bosing (batafsil — `OQING.txt`).

```bash
cd navbat_bot
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env      # ichini to'ldiring: BOT_TOKEN, ADMIN_IDS, PRICE, CARD_NUMBER ...
python -m bot.main
```

## ♾ 24/7 ishlatish (o'chmasdan)

| Qayerda | Qanday | Izoh |
|---|---|---|
| **VPS server (tavsiya)** | Papkani serverga ko'chirib: `sudo bash deploy/install.sh` | systemd xizmati `navbat-bot`: server qayta yoqilsa ham, xato bilan to'xtasa ham 10 soniyada qayta ishga tushadi |
| Windows kompyuter | `avtostart.bat` ni bir marta bosing | Kompyuter yoqilganda bot o'zi ochiladi; `start.bat` xatoda o'zi qayta yonadi. Kompyuter uxlamasligi kerak |
| Docker | `docker build -t navbat-bot . && docker run -d --restart=always --env-file .env -v $(pwd)/data:/app/data navbat-bot` | |

Server buyruqlari: `sudo systemctl status navbat-bot`, `sudo journalctl -u navbat-bot -f`,
`sudo systemctl restart navbat-bot` (`.env` o'zgarganda). Bitta token bilan bot faqat bitta joyda ishlashi kerak.

## ✏️ Nimani qayerdan o'zgartirish mumkin

| Nimani | Qaysi fayl | Izoh |
|---|---|---|
| Token, adminlar, narx (₸), karta, sana oralig'i, hisobot soati, bot nomi | `.env` | Notepad bilan oching |
| Bot matnlari (rus tilida) | `bot/i18n.py` | `{name}`, `{id}` kabi qavsli so'zlarga tegmang |
| Chegara punktlari ro'yxati | `bot/config.py` → `CHECKPOINTS` | saytdagi nomlari — `CHECKPOINT_SITE_NAMES` |
| Saytda avto-band qilish qadamlari | `qoldau_scenario.json` | |

Har qanday o'zgarishdan keyin botni qayta ishga tushiring.

## 💳 To'lov (qozoq tengesi, ₸)

- `.env`: `PRICE=15000` (bitta yuk mashinasi uchun), `CARD_NUMBER`, `CARD_HOLDER`, `CARD_BANK`.
- Mijoz ariza ma'lumotlarini tasdiqlagach, **oxirgi qadamda** karta raqami chiqadi. Mijoz pul o'tkazib,
  chek skrinshotini yuboradi → admin «✅ Оплата поступила» bosadi → ariza ishga tushadi.
- `PRICE=0` yoki `CARD_NUMBER` bo'sh bo'lsa — to'lov so'ralmaydi.
- To'langan ariza rad etilsa yoki mijoz bekor qilsa, bot adminga 💸 «верните деньги» deb eslatadi.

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
   `{plate}` (tyagach), `{trailer}` (pritsep), `{driver_name}`, `{date}`, `{direction_ru}`, `{checkpoint_name}`
   kabi o'zgaruvchilar ariza ma'lumotlari bilan to'ldiriladi. `{checkpoint_name}` — saytdagi nom
   (`CHECKPOINT_SITE_NAMES`, `bot/config.py`): saytdagi ro'yxat bilan solishtirib tuzating.

4. Admin panelda arizadagi «🤖 Avto-band qilish» tugmasi bilan sinab ko'ring.
   Hammasi ishlasa, `.env` da `AUTO_BOOK=1` qiling: bot yangi arizalarni har 30 soniyada o'zi band qiladi.
   3 ta urinishdan keyin ham bo'lmasa, ariza skrinshot bilan operatorga o'tadi.

## Tuzilma

```
bot/
  main.py            ishga tushirish
  config.py          sozlamalar, punktlar ro'yxati
  i18n.py            barcha matnlar (rus tilida)
  db.py              SQLite (foydalanuvchilar, arizalar, oylik statistika)
  handlers/client.py mijoz menyusi va ariza jarayoni
  handlers/admin.py  admin panel, statistika, kunlik hisobot
  handlers/support.py savollarni operatorga yuborish
  handlers/payment.py to'lov (kartaga o'tkazma + chek)
  worker.py          avto-band qilish fon jarayoni
  qoldau/client.py   sayt bilan ishlovchi brauzer robot
  qoldau/login.py    sessiyani saqlash
  qoldau/record.py   selektorlarni yozib olish
qoldau_scenario.json saytdagi qadamlar (kod o'zgartirmasdan sozlanadi)
deploy/install.sh    VPS serverga 24/7 o'rnatish (systemd)
avtostart.bat        Windows: kompyuter yoqilganda avtomatik ishga tushirish
assets/              bot rasmlari (avatar.png, tanishtiruv.png)
```

## Muhim
- Saytning foydalanish shartlari va qonunchilikka rioya qiling. Hamyondan to'lov sizning akkauntingizdan yechiladi.
- `.env` va `data/` (sessiya cookie'lari) ni hech kimga bermang. Ular git'ga qo'shilmaydi.
