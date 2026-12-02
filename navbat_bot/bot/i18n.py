"""Botning mijozlarga ko'rinadigan BARCHA matnlari — 3 tilda.

Matnni o'zgartirish uchun shu fayldagi kerakli qatorni tahrirlang va botni qayta ishga tushiring.
  uz — o'zbekcha, ru — ruscha, kk — qozoqcha
{name}, {id}, {price} kabi qavsli so'zlarga TEGMANG — ular avtomatik to'ldiriladi.
"""

LANGS = {"uz": "🇺🇿 O'zbekcha", "ru": "🇷🇺 Русский", "kk": "🇰🇿 Қазақша"}
DEFAULT_LANG = "uz"

TEXTS: dict[str, dict] = {
    # ---------- Til tanlash ----------
    "lang_pick": {
        "uz": "🌐 Tilni tanlang / Выберите язык / Тілді таңдаңыз:",
        "ru": "🌐 Tilni tanlang / Выберите язык / Тілді таңдаңыз:",
        "kk": "🌐 Tilni tanlang / Выберите язык / Тілді таңдаңыз:",
    },
    "lang_set": {"uz": "✅ Til: O'zbekcha", "ru": "✅ Язык: Русский", "kk": "✅ Тіл: Қазақша"},

    # ---------- Bosh menyu ----------
    "welcome": {
        "uz": "Assalomu alaykum, <b>{name}</b>! 👋\n\n"
              "Bu bot orqali Qozog'iston chegarasidan o'tish uchun <b>elektron navbat</b> olishingiz mumkin.\n\n"
              "Kerakli bo'limni tanlang 👇",
        "ru": "Здравствуйте, <b>{name}</b>! 👋\n\n"
              "Через этого бота можно получить <b>электронную очередь</b> на пересечение границы Казахстана.\n\n"
              "Выберите нужный раздел 👇",
        "kk": "Сәлеметсіз бе, <b>{name}</b>! 👋\n\n"
              "Бұл бот арқылы Қазақстан шекарасынан өту үшін <b>электрондық кезек</b> алуға болады.\n\n"
              "Қажетті бөлімді таңдаңыз 👇",
    },
    "help": {
        "uz": "<b>ℹ️ Qanday ishlaydi?</b>\n\n"
              "1️⃣ «🚗 Navbat olish» tugmasini bosing\n"
              "2️⃣ Chegara punkti, yo'nalish, transport va sanani tanlang\n"
              "3️⃣ Davlat raqami va haydovchi ma'lumotlarini kiriting\n"
              "4️⃣ Arizani tasdiqlang va xizmat haqini to'lang 💳\n"
              "5️⃣ Navbat olingach, bot sizga xabar beradi ✅\n\n"
              "Arizangiz holatini «📋 Mening arizalarim» bo'limida ko'rasiz.",
        "ru": "<b>ℹ️ Как это работает?</b>\n\n"
              "1️⃣ Нажмите «🚗 Взять очередь»\n"
              "2️⃣ Выберите пункт пропуска, направление, транспорт и дату\n"
              "3️⃣ Введите госномер и данные водителя\n"
              "4️⃣ Подтвердите заявку и оплатите услугу 💳\n"
              "5️⃣ Когда очередь будет получена, бот пришлёт уведомление ✅\n\n"
              "Статус заявки смотрите в разделе «📋 Мои заявки».",
        "kk": "<b>ℹ️ Бұл қалай жұмыс істейді?</b>\n\n"
              "1️⃣ «🚗 Кезек алу» батырмасын басыңыз\n"
              "2️⃣ Өткізу пунктін, бағытты, көлікті және күнді таңдаңыз\n"
              "3️⃣ Мемлекеттік нөмірді және жүргізуші деректерін енгізіңіз\n"
              "4️⃣ Өтінімді растап, қызмет ақысын төлеңіз 💳\n"
              "5️⃣ Кезек алынғанда бот хабарлайды ✅\n\n"
              "Өтінім мәртебесін «📋 Менің өтінімдерім» бөлімінен көресіз.",
    },

    # ---------- Tugmalar ----------
    "btn_book": {"uz": "🚗 Navbat olish", "ru": "🚗 Взять очередь", "kk": "🚗 Кезек алу"},
    "btn_my": {"uz": "📋 Mening arizalarim", "ru": "📋 Мои заявки", "kk": "📋 Менің өтінімдерім"},
    "btn_help": {"uz": "ℹ️ Yordam", "ru": "ℹ️ Помощь", "kk": "ℹ️ Көмек"},
    "btn_operator": {"uz": "📞 Operator", "ru": "📞 Оператор", "kk": "📞 Оператор"},
    "btn_lang": {"uz": "🌐 Til", "ru": "🌐 Язык", "kk": "🌐 Тіл"},
    "btn_cancel": {"uz": "❌ Bekor qilish", "ru": "❌ Отмена", "kk": "❌ Бас тарту"},
    "btn_skip": {"uz": "⏭ O'tkazib yuborish", "ru": "⏭ Пропустить", "kk": "⏭ Өткізіп жіберу"},
    "btn_send_phone": {"uz": "📱 Raqamni yuborish", "ru": "📱 Отправить номер", "kk": "📱 Нөмірді жіберу"},
    "btn_confirm": {"uz": "✅ Tasdiqlash", "ru": "✅ Подтвердить", "kk": "✅ Растау"},
    "btn_restart": {"uz": "✏️ Qaytadan", "ru": "✏️ Заново", "kk": "✏️ Қайтадан"},
    "btn_cancel_request": {"uz": "🚫 Arizani bekor qilish", "ru": "🚫 Отменить заявку", "kk": "🚫 Өтінімнен бас тарту"},
    "btn_pay_online": {"uz": "💳 Click / Payme orqali to'lash", "ru": "💳 Оплатить через Click / Payme",
                       "kk": "💳 Click / Payme арқылы төлеу"},
    "btn_pay_card": {"uz": "🏦 Kartaga o'tkazma (chek bilan)", "ru": "🏦 Перевод на карту (с чеком)",
                     "kk": "🏦 Картаға аудару (чекпен)"},

    # ---------- Transport va yo'nalish ----------
    "veh_truck": {"uz": "🚛 Yuk mashinasi", "ru": "🚛 Грузовой автомобиль", "kk": "🚛 Жүк көлігі"},
    "veh_car": {"uz": "🚗 Yengil avtomobil", "ru": "🚗 Легковой автомобиль", "kk": "🚗 Жеңіл автокөлік"},
    "veh_bus": {"uz": "🚌 Avtobus", "ru": "🚌 Автобус", "kk": "🚌 Автобус"},
    "dir_in": {"uz": "⬅️ Qozog'istonga kirish", "ru": "⬅️ Въезд в Казахстан", "kk": "⬅️ Қазақстанға кіру"},
    "dir_out": {"uz": "➡️ Qozog'istondan chiqish", "ru": "➡️ Выезд из Казахстана", "kk": "➡️ Қазақстаннан шығу"},
    "weekdays": {
        "uz": ["Du", "Se", "Cho", "Pa", "Ju", "Sha", "Ya"],
        "ru": ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"],
        "kk": ["Дс", "Сс", "Ср", "Бс", "Жм", "Сб", "Жс"],
    },

    # ---------- Ariza holatlari ----------
    "st_unpaid": {"uz": "💳 To'lov kutilmoqda", "ru": "💳 Ожидает оплаты", "kk": "💳 Төлем күтілуде"},
    "st_payment_check": {"uz": "🧾 To'lov tekshirilmoqda", "ru": "🧾 Оплата проверяется", "kk": "🧾 Төлем тексерілуде"},
    "st_new": {"uz": "🆕 Yangi", "ru": "🆕 Новая", "kk": "🆕 Жаңа"},
    "st_processing": {"uz": "⏳ Jarayonda", "ru": "⏳ В обработке", "kk": "⏳ Өңделуде"},
    "st_manual": {"uz": "👨‍💼 Operator ko'rib chiqmoqda", "ru": "👨‍💼 Рассматривает оператор",
                  "kk": "👨‍💼 Оператор қарастыруда"},
    "st_done": {"uz": "✅ Navbat olindi", "ru": "✅ Очередь получена", "kk": "✅ Кезек алынды"},
    "st_rejected": {"uz": "❌ Rad etildi", "ru": "❌ Отклонена", "kk": "❌ Қабылданбады"},
    "st_cancelled": {"uz": "🚫 Bekor qilindi", "ru": "🚫 Отменена", "kk": "🚫 Бас тартылды"},

    # ---------- Ariza kartochkasi ----------
    "card_title": {"uz": "📄 Ariza №{id}", "ru": "📄 Заявка №{id}", "kk": "📄 Өтінім №{id}"},
    "card_status": {"uz": "Holati", "ru": "Статус", "kk": "Мәртебесі"},
    "card_checkpoint": {"uz": "🛂 Punkt", "ru": "🛂 Пункт", "kk": "🛂 Пункт"},
    "card_direction": {"uz": "🧭 Yo'nalish", "ru": "🧭 Направление", "kk": "🧭 Бағыт"},
    "card_vehicle": {"uz": "🚘 Transport", "ru": "🚘 Транспорт", "kk": "🚘 Көлік"},
    "card_plate": {"uz": "🔢 Davlat raqami", "ru": "🔢 Госномер", "kk": "🔢 Мемлекеттік нөмір"},
    "card_trailer": {"uz": "🔗 Tirkama", "ru": "🔗 Прицеп", "kk": "🔗 Тіркеме"},
    "card_driver": {"uz": "👤 Haydovchi", "ru": "👤 Водитель", "kk": "👤 Жүргізуші"},
    "card_phone": {"uz": "📞 Telefon", "ru": "📞 Телефон", "kk": "📞 Телефон"},
    "card_date": {"uz": "📅 Sana", "ru": "📅 Дата", "kk": "📅 Күні"},
    "card_price": {"uz": "💰 Narx", "ru": "💰 Стоимость", "kk": "💰 Құны"},
    "card_paid": {"uz": "✅ to'langan", "ru": "✅ оплачено", "kk": "✅ төленді"},
    "card_unpaid": {"uz": "❌ to'lanmagan", "ru": "❌ не оплачено", "kk": "❌ төленбеген"},
    "card_result": {"uz": "📝 Natija", "ru": "📝 Результат", "kk": "📝 Нәтиже"},
    "currency": {"uz": "so'm", "ru": "сум", "kk": "сум"},

    # ---------- Navbat olish bosqichlari ----------
    "book_started": {
        "uz": "Navbat olish boshlandi. Istalgan payt bekor qilishingiz mumkin.",
        "ru": "Оформление очереди началось. Отменить можно в любой момент.",
        "kk": "Кезек рәсімдеу басталды. Кез келген уақытта бас тартуға болады.",
    },
    "ask_checkpoint": {
        "uz": "🛂 <b>1/8.</b> Chegara o'tish punktini tanlang:",
        "ru": "🛂 <b>1/8.</b> Выберите пункт пропуска:",
        "kk": "🛂 <b>1/8.</b> Шекаралық өткізу пунктін таңдаңыз:",
    },
    "ask_direction": {
        "uz": "🧭 <b>2/8.</b> Yo'nalishni tanlang:",
        "ru": "🧭 <b>2/8.</b> Выберите направление:",
        "kk": "🧭 <b>2/8.</b> Бағытты таңдаңыз:",
    },
    "ask_vehicle": {
        "uz": "🚘 <b>3/8.</b> Transport turini tanlang:",
        "ru": "🚘 <b>3/8.</b> Выберите тип транспорта:",
        "kk": "🚘 <b>3/8.</b> Көлік түрін таңдаңыз:",
    },
    "ask_plate": {
        "uz": "🔢 <b>4/8.</b> Avtomobil davlat raqamini kiriting\n(masalan: <code>01A123BC</code>):",
        "ru": "🔢 <b>4/8.</b> Введите госномер автомобиля\n(например: <code>01A123BC</code>):",
        "kk": "🔢 <b>4/8.</b> Көліктің мемлекеттік нөмірін енгізіңіз\n(мысалы: <code>01A123BC</code>):",
    },
    "bad_plate": {
        "uz": "⚠️ Raqam noto'g'ri. Faqat lotin harflari va raqamlar, 5–12 belgi. Qaytadan kiriting:",
        "ru": "⚠️ Неверный номер. Только латинские буквы и цифры, 5–12 символов. Введите ещё раз:",
        "kk": "⚠️ Нөмір қате. Тек латын әріптері мен сандар, 5–12 таңба. Қайта енгізіңіз:",
    },
    "ask_trailer": {
        "uz": "🔗 <b>5/8.</b> Tirkama (pritsep) raqamini kiriting yoki o'tkazib yuboring:",
        "ru": "🔗 <b>5/8.</b> Введите номер прицепа или пропустите:",
        "kk": "🔗 <b>5/8.</b> Тіркеме нөмірін енгізіңіз немесе өткізіп жіберіңіз:",
    },
    "bad_trailer": {
        "uz": "⚠️ Tirkama raqami noto'g'ri. Qaytadan kiriting yoki o'tkazib yuboring:",
        "ru": "⚠️ Неверный номер прицепа. Введите ещё раз или пропустите:",
        "kk": "⚠️ Тіркеме нөмірі қате. Қайта енгізіңіз немесе өткізіп жіберіңіз:",
    },
    "ask_driver": {
        "uz": "👤 <b>6/8.</b> Haydovchining to'liq ism-familiyasini kiriting\n(pasportdagidek):",
        "ru": "👤 <b>6/8.</b> Введите ФИО водителя полностью\n(как в паспорте):",
        "kk": "👤 <b>6/8.</b> Жүргізушінің толық аты-жөнін енгізіңіз\n(төлқұжаттағыдай):",
    },
    "bad_driver": {
        "uz": "⚠️ Iltimos, ism va familiyani to'liq kiriting:",
        "ru": "⚠️ Пожалуйста, введите имя и фамилию полностью:",
        "kk": "⚠️ Аты мен тегін толық енгізіңіз:",
    },
    "ask_phone": {
        "uz": "📞 <b>7/8.</b> Telefon raqamingizni yuboring (tugmani bosing yoki yozing):",
        "ru": "📞 <b>7/8.</b> Отправьте номер телефона (нажмите кнопку или напишите):",
        "kk": "📞 <b>7/8.</b> Телефон нөміріңізді жіберіңіз (батырманы басыңыз немесе жазыңыз):",
    },
    "bad_phone": {
        "uz": "⚠️ Telefon raqam noto'g'ri. Masalan: <code>+998901234567</code>",
        "ru": "⚠️ Неверный номер телефона. Например: <code>+77011234567</code>",
        "kk": "⚠️ Телефон нөмірі қате. Мысалы: <code>+77011234567</code>",
    },
    "almost_done": {"uz": "Deyarli tayyor ✅", "ru": "Почти готово ✅", "kk": "Дерлік дайын ✅"},
    "ask_date": {
        "uz": "📅 <b>8/8.</b> Chegaradan o'tish sanasini tanlang:",
        "ru": "📅 <b>8/8.</b> Выберите дату пересечения границы:",
        "kk": "📅 <b>8/8.</b> Шекарадан өту күнін таңдаңыз:",
    },
    "confirm_q": {"uz": "Ma'lumotlar to'g'rimi?", "ru": "Данные верны?", "kk": "Деректер дұрыс па?"},
    "cancelled": {"uz": "Bekor qilindi.", "ru": "Отменено.", "kk": "Бас тартылды."},
    "request_cancelled": {"uz": "Ariza bekor qilindi.", "ru": "Заявка отменена.", "kk": "Өтінімнен бас тартылды."},
    "request_created": {
        "uz": "📝 Ariza <b>№{id}</b> yaratildi.",
        "ru": "📝 Заявка <b>№{id}</b> создана.",
        "kk": "📝 Өтінім <b>№{id}</b> жасалды.",
    },
    "request_accepted": {
        "uz": "✅ Arizangiz qabul qilindi! Raqami: <b>№{id}</b>\nNavbat olinishi bilan sizga xabar beramiz.",
        "ru": "✅ Ваша заявка принята! Номер: <b>№{id}</b>\nКак только очередь будет получена, мы сообщим.",
        "kk": "✅ Өтініміңіз қабылданды! Нөмірі: <b>№{id}</b>\nКезек алынған соң хабарлаймыз.",
    },
    "stale_button": {
        "uz": "Bu tugma eskirgan. «🚗 Navbat olish» ni qaytadan bosing.",
        "ru": "Кнопка устарела. Нажмите «🚗 Взять очередь» заново.",
        "kk": "Бұл батырма ескірген. «🚗 Кезек алу» батырмасын қайта басыңыз.",
    },
    "no_requests": {
        "uz": "Sizda hali arizalar yo'q. «🚗 Navbat olish» tugmasini bosing.",
        "ru": "У вас пока нет заявок. Нажмите «🚗 Взять очередь».",
        "kk": "Сізде әзірге өтінім жоқ. «🚗 Кезек алу» батырмасын басыңыз.",
    },
    "cannot_cancel": {
        "uz": "Bu arizani bekor qilib bo'lmaydi",
        "ru": "Эту заявку нельзя отменить",
        "kk": "Бұл өтінімнен бас тарту мүмкін емес",
    },
    "cancelled_refund": {
        "uz": "Ariza bekor qilindi. Pulni qaytarish bo'yicha operator bog'lanadi.",
        "ru": "Заявка отменена. Оператор свяжется с вами по возврату денег.",
        "kk": "Өтінімнен бас тартылды. Ақшаны қайтару бойынша оператор хабарласады.",
    },

    # ---------- Operator ----------
    "operator_info": {
        "uz": "📞 Operator bilan bog'lanish:\n",
        "ru": "📞 Связь с оператором:\n",
        "kk": "📞 Оператормен байланыс:\n",
    },
    "operator_phone": {"uz": "Telefon: <b>{phone}</b>\n", "ru": "Телефон: <b>{phone}</b>\n", "kk": "Телефон: <b>{phone}</b>\n"},
    "operator_write": {
        "uz": "\nYoki savolingizni shu yerga yozing — operatorga yetkaziladi.",
        "ru": "\nИли напишите вопрос сюда — он будет передан оператору.",
        "kk": "\nНемесе сұрағыңызды осында жазыңыз — операторға жеткізіледі.",
    },
    "question_sent": {
        "uz": "✅ Savolingiz operatorga yuborildi. Tez orada javob beramiz.",
        "ru": "✅ Ваш вопрос отправлен оператору. Скоро ответим.",
        "kk": "✅ Сұрағыңыз операторға жіберілді. Жақын арада жауап береміз.",
    },
    "operator_reply": {"uz": "💬 <b>Operator javobi:</b>", "ru": "💬 <b>Ответ оператора:</b>", "kk": "💬 <b>Оператордың жауабы:</b>"},

    # ---------- Holat o'zgarganda mijozga xabar ----------
    "ns_processing": {
        "uz": "⏳ Arizangiz bo'yicha navbat olinmoqda...",
        "ru": "⏳ По вашей заявке оформляется очередь...",
        "kk": "⏳ Өтініміңіз бойынша кезек рәсімделуде...",
    },
    "ns_manual": {
        "uz": "👨‍💼 Arizangiz operatorga topshirildi, tez orada navbat olinadi.",
        "ru": "👨‍💼 Заявка передана оператору, очередь скоро будет оформлена.",
        "kk": "👨‍💼 Өтінім операторға берілді, кезек жақын арада рәсімделеді.",
    },
    "ns_done": {
        "uz": "🎉 <b>Navbat muvaffaqiyatli olindi!</b>",
        "ru": "🎉 <b>Очередь успешно получена!</b>",
        "kk": "🎉 <b>Кезек сәтті алынды!</b>",
    },
    "ns_rejected": {
        "uz": "😔 Afsuski, arizangiz rad etildi.",
        "ru": "😔 К сожалению, ваша заявка отклонена.",
        "kk": "😔 Өкінішке қарай, өтініміңіз қабылданбады.",
    },
    "ns_default": {"uz": "Ariza holati o'zgardi", "ru": "Статус заявки изменён", "kk": "Өтінім мәртебесі өзгерді"},
    "photo_caption": {"uz": "Ariza №{id}", "ru": "Заявка №{id}", "kk": "Өтінім №{id}"},

    # ---------- To'lov ----------
    "pay_ask": {
        "uz": "💰 Xizmat narxi: <b>{price}</b>\n\nAriza to'lovdan keyin operatorga yuboriladi. To'lov usulini tanlang 👇",
        "ru": "💰 Стоимость услуги: <b>{price}</b>\n\nЗаявка будет передана оператору после оплаты. Выберите способ оплаты 👇",
        "kk": "💰 Қызмет құны: <b>{price}</b>\n\nӨтінім төлемнен кейін операторға жіберіледі. Төлем тәсілін таңдаңыз 👇",
    },
    "pay_not_found": {"uz": "Ariza topilmadi", "ru": "Заявка не найдена", "kk": "Өтінім табылмады"},
    "pay_not_needed": {
        "uz": "Bu ariza uchun to'lov kerak emas yoki allaqachon yuborilgan",
        "ru": "Оплата по этой заявке не требуется или уже отправлена",
        "kk": "Бұл өтінім үшін төлем қажет емес немесе бұрын жіберілген",
    },
    "pay_online_off": {
        "uz": "Onlayn to'lov hozircha o'chirilgan",
        "ru": "Онлайн-оплата временно отключена",
        "kk": "Онлайн төлем уақытша өшірілген",
    },
    "invoice_title": {
        "uz": "Chegara navbati — ariza №{id}",
        "ru": "Очередь на границе — заявка №{id}",
        "kk": "Шекара кезегі — өтінім №{id}",
    },
    "invoice_desc": {
        "uz": "{checkpoint}, {date}, raqam {plate}. Elektron navbat olish xizmati.",
        "ru": "{checkpoint}, {date}, номер {plate}. Услуга получения электронной очереди.",
        "kk": "{checkpoint}, {date}, нөмір {plate}. Электрондық кезек алу қызметі.",
    },
    "invoice_label": {"uz": "Navbat olish xizmati", "ru": "Услуга получения очереди", "kk": "Кезек алу қызметі"},
    "pc_bad": {"uz": "Noto'g'ri to'lov", "ru": "Неверный платёж", "kk": "Қате төлем"},
    "pc_closed": {
        "uz": "Ariza bekor qilingan yoki allaqachon to'langan",
        "ru": "Заявка отменена или уже оплачена",
        "kk": "Өтінімнен бас тартылған немесе бұрын төленген",
    },
    "pc_price": {
        "uz": "Narx o'zgargan, arizani qaytadan oching",
        "ru": "Цена изменилась, откройте заявку заново",
        "kk": "Баға өзгерді, өтінімді қайта ашыңыз",
    },
    "paid_ok": {
        "uz": "✅ To'lov qabul qilindi! Ariza <b>№{id}</b> operatorga yuborildi.\nNavbat olinishi bilan xabar beramiz.",
        "ru": "✅ Оплата принята! Заявка <b>№{id}</b> передана оператору.\nСообщим, как только очередь будет получена.",
        "kk": "✅ Төлем қабылданды! Өтінім <b>№{id}</b> операторға жіберілді.\nКезек алынғанда хабарлаймыз.",
    },
    "paid_mismatch": {
        "uz": "To'lov qabul qilindi. Operator tez orada bog'lanadi.",
        "ru": "Оплата принята. Оператор скоро свяжется с вами.",
        "kk": "Төлем қабылданды. Оператор жақын арада хабарласады.",
    },
    "card_instr": {
        "uz": "🏦 Quyidagi kartaga <b>{price}</b> o'tkazing:\n\n💳 <code>{card}</code>\n",
        "ru": "🏦 Переведите <b>{price}</b> на карту:\n\n💳 <code>{card}</code>\n",
        "kk": "🏦 Мына картаға <b>{price}</b> аударыңыз:\n\n💳 <code>{card}</code>\n",
    },
    "card_instr_tail": {
        "uz": "\nIzohga ariza raqamini yozing: <b>№{id}</b>\n\nTo'lovdan so'ng <b>chek skrinshotini</b> shu yerga yuboring 📸",
        "ru": "\nВ комментарии укажите номер заявки: <b>№{id}</b>\n\nПосле оплаты отправьте сюда <b>скриншот чека</b> 📸",
        "kk": "\nТүсініктемеге өтінім нөмірін жазыңыз: <b>№{id}</b>\n\nТөлегеннен кейін <b>чектің скриншотын</b> осында жіберіңіз 📸",
    },
    "receipt_not_accepted": {
        "uz": "Bu ariza uchun chek qabul qilinmaydi.",
        "ru": "Чек по этой заявке не принимается.",
        "kk": "Бұл өтінім бойынша чек қабылданбайды.",
    },
    "receipt_ok": {
        "uz": "🧾 Chek qabul qilindi! Operator to'lovni tekshirib, arizani ishga oladi.",
        "ru": "🧾 Чек принят! Оператор проверит оплату и возьмёт заявку в работу.",
        "kk": "🧾 Чек қабылданды! Оператор төлемді тексеріп, өтінімді жұмысқа алады.",
    },
    "receipt_wrong": {
        "uz": "📸 Iltimos, chekni <b>rasm</b> yoki <b>fayl</b> ko'rinishida yuboring (yoki «❌ Bekor qilish»).",
        "ru": "📸 Пожалуйста, отправьте чек <b>фото</b> или <b>файлом</b> (или «❌ Отмена»).",
        "kk": "📸 Чекті <b>сурет</b> немесе <b>файл</b> түрінде жіберіңіз (немесе «❌ Бас тарту»).",
    },
    "pay_confirmed": {
        "uz": "✅ To'lovingiz tasdiqlandi! Ariza <b>№{id}</b> ishga olindi.\nNavbat olinishi bilan xabar beramiz.",
        "ru": "✅ Оплата подтверждена! Заявка <b>№{id}</b> взята в работу.\nСообщим, как только очередь будет получена.",
        "kk": "✅ Төлеміңіз расталды! Өтінім <b>№{id}</b> жұмысқа алынды.\nКезек алынғанда хабарлаймыз.",
    },
    "pay_not_received": {
        "uz": "⚠️ Ariza №{id} bo'yicha to'lov topilmadi. Summani va kartani tekshirib, "
              "qaytadan to'lang yoki «📞 Operator» bilan bog'laning.",
        "ru": "⚠️ Оплата по заявке №{id} не найдена. Проверьте сумму и карту, "
              "оплатите повторно или напишите «📞 Оператору».",
        "kk": "⚠️ Өтінім №{id} бойынша төлем табылмады. Сома мен картаны тексеріп, "
              "қайта төлеңіз немесе «📞 Операторға» жазыңыз.",
    },
}


def t(lang: str | None, key: str, **kw) -> str:
    """Kerakli tildagi matnni qaytaradi. Tarjima bo'lmasa — o'zbekchasi."""
    entry = TEXTS[key]
    text = entry.get(lang or DEFAULT_LANG) or entry[DEFAULT_LANG]
    return text.format(**kw) if kw else text


def variants(*keys: str) -> set[str]:
    """Tugma matnining barcha tillardagi variantlari (qaysi tilda bosilsa ham tanish uchun)."""
    return {v for k in keys for v in TEXTS[k].values()}


def guess_lang(code: str | None) -> str:
    """Telegram ilovasi tiliga qarab taxminiy til (foydalanuvchi hali tanlamagan bo'lsa)."""
    code = (code or "").lower()
    if code.startswith("ru"):
        return "ru"
    if code.startswith("kk"):
        return "kk"
    return DEFAULT_LANG
