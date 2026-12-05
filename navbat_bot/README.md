# 🛂 «Очередь на границе» — yuk mashinalari uchun navbat boti (cgr.qoldau.kz)

Haydovchilar Telegram bot orqali Qozog'iston — Xitoy chegarasidan (Хоргос, Дулата, Алашанькоу)
o'tish uchun elektron navbatga ariza beradi. Navbat **cgr.qoldau.kz** saytida operator akkaunti orqali
olinadi: operator qo'lda yoki avtomatik (brauzer robot).

## Imkoniyatlar

**Mijoz uchun** (hammasi rus tilida, faqat yuk mashinalari)
- 🚛 Взять очередь — tartib bilan:
  1. ФИО водителя → 2. госномер тягача (КАМАЗ) → 3. номер прицепа (yoki «Без прицепа»)
  → 4. въезд / выезд → 5. пункт пропуска → 6. дата → tasdiqlash → **💳 kartaga to'lov (₸) — eng oxirida**
- 📅 **Sana — faqat saytda joy bor kunlar** (sayt ulangan bo'lsa): 6-qadamda bot saytdan bo'sh kunlarni oladi
  va ularni tugma qilib ko'rsatadi (`✅ 10.12 (Чт) · 4` — 4 ta joy). Sanani qo'lda yozib bo'lmaydi.
  Sayt ulanmagan yoki vaqtincha ishlamasa — «shu sanagacha o'tishim kerak» rejimi: «В течение недели /
  2 / 3 недель / месяца» tugmalari yoki kalendar, bot oraliqdagi birinchi bo'sh kunni qidiradi.
  Oraliq `.env` da: `MIN_DAYS_AHEAD`..`MAX_DAYS_AHEAD` (standart 1..60 kun)
- 📅 **Свободные даты** — har kim yo'nalish va punktni tanlab, hozir saytda qaysi kunlarda nechta joy borligini
  ko'radi (🔄 yangilash). Joy bo'lmasa «🔔 Сообщить, когда появятся» — joy chiqishi bilan bot xabar yuboradi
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

1. **Saytni o'rgatish (bir marta):** `saytni_organish.bat` (yoki `python -m bot.qoldau.explore`).
   Brauzer ochiladi (kompyuterdagi Chrome/Edge, bo'lmasa Chromium o'zi o'rnatiladi). Operator:
   - saytga kiradi (login / ЭЦП) — sessiya `data/qoldau_session.json` ga saqlanadi, bot shu bilan kiradi;
   - bo'sh joy **yo'q** sanani tanlab ko'radi («мест нет» yozuvi yozib olinishi uchun);
   - bo'sh joy **bor** sanaga navbatni oxirigacha oladi;
   - brauzerni yopadi → `saytni_organish_natija.zip` hosil bo'ladi (har bir bosish, maydon,
     sahifa HTML + skrinshot, saytning XHR javoblari; parollar yozilmaydi).
2. Shu ZIP asosida `qoldau_scenario.json` → `booking.steps` yoziladi va `"configured": true` qilinadi.
   Asosiy actionlar: `goto`, `click`, `fill`, `type`, `select`, `wait_for`, `expect`, `extract`,
   **`no_slots_if`** (shu element chiqsa — tanlangan sanaga joy yo'q).
3. Admin panelda arizadagi «🤖» tugmasi bilan sinab ko'ring. Hammasi ishlasa `.env` da `AUTO_BOOK=1` qiling:
   bot to'langan arizalarni har 30 soniyada o'zi band qiladi.

**Qidiruv:** mijoz sana emas, **«shu sanagacha o'tishim kerak»** degan oxirgi kunni tanlaydi. Bot eng yaqin
ruxsat etilgan kundan (`MIN_DAYS_AHEAD`) shu sanagacha har bir kunni ssenariy bilan tekshiradi (`{date}` —
tekshirilayotgan kun, `{deadline}` — oxirgi kun), birinchi bo'sh kunga navbat oladi va mijozga
«📅 Очередь оформлена на 09.12.2026» deb yuboradi.

**Bo'sh kunlarni ko'rsatish (`availability`):** `qoldau_scenario.json` → `availability` bo'limi
(`"configured": true` bo'lganda yoqiladi). Ikki usul: `"mode": "api"` — saytning ichki JSON so'rovi
(`url`, `per_day` yoki `items_path` / `date_field` / `free_field`), yoki `"mode": "steps"` — har bir kun uchun
brauzer qadamlari + `no_slots_if`. Natija xotirada saqlanadi va fonda har 10 daqiqada barcha punkt × yo'nalish
bo'yicha yangilanadi (`bot/availability.py`). Mijoz tanlagan kun band qilishgacha egallanib qolsa — ariza
«нет мест» holatiga o'tadi va mijozga yangilangan bo'sh kunlar ro'yxati taklif qilinadi.

**Joy bo'lmasa:** ariza «📅 Пока нет мест до этой даты» holatiga o'tadi, mijozga bir marta xabar va
«📅 Выбрать другую дату» tugmasi boradi (to'lov saqlanadi). `AUTO_BOOK=1` bo'lsa bot har 30 daqiqada
jimgina qayta qidiradi va joy chiqishi bilan oladi. Sessiya tugasa, bot adminlarga 🔐 xabar yuboradi — `saytni_organish.bat` bilan qayta kiring.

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
  availability.py    saytdagi bo'sh kunlar: kesh, fon yangilanishi, «xabar bering» obunasi
  qoldau/client.py   sayt bilan ishlovchi brauzer robot
  qoldau/explore.py  saytni o'rgatish: qadamlarni yozib olish + sessiyani saqlash
  qoldau/login.py    faqat sessiyani saqlash
  qoldau/record.py   Playwright codegen (selektorlarni ko'rish)
qoldau_scenario.json saytdagi qadamlar (kod o'zgartirmasdan sozlanadi)
deploy/install.sh    VPS serverga 24/7 o'rnatish (systemd)
avtostart.bat        Windows: kompyuter yoqilganda avtomatik ishga tushirish
uxlamaslik.bat       Windows: zaryadkada kompyuter uxlamasin
saytni_organish.bat  Windows: saytni o'rgatish (qarang yuqorida)
assets/              bot rasmlari (avatar.png, tanishtiruv.png)
```

## Muhim
- Saytning foydalanish shartlari va qonunchilikka rioya qiling. Hamyondan to'lov sizning akkauntingizdan yechiladi.
- `.env` va `data/` (sessiya cookie'lari) ni hech kimga bermang. Ular git'ga qo'shilmaydi.
