import re
import sqlite3
import telebot
from telebot import types

# ================= НАСТРОЙКИ =================
BOT_TOKEN = os.getenv("9264168718:AAEc0yFbs6SV7J1n4ncMAt-6jt_2aGgGCEM")
# Укажите Telegram ID тех, кому разрешен доступ (через запятую)
ALLOWED_USERS = {123456789, 987654321, 1339351763, 1587266809}

# Все 92 сервера Black Russia
DEFAULT_SERVERS = (
    "01. RED", "02. GREEN", "03. BLUE", "04. YELLOW", "05. ORANGE",
    "06. PURPLE", "07. LIME", "08. PINK", "09. CHERRY", "10. BLACK",
    "11. INDIGO", "12. WHITE", "13. MAGENTA", "14. CRIMSON", "15. GOLD",
    "16. AZURE", "17. PLATINUM", "18. AQUA", "19. GRAY", "20. ICE",
    "21. CHILLI", "22. CHOCO", "23. MOSCOW", "24. SPB", "25. UFA",
    "26. SOCHI", "27. KAZAN", "28. SAMARA", "29. ROSTOV", "30. ANAPA",
    "31. EKB", "32. KRASNODAR", "33. ARZAMAS", "34. NOVOSIBIRSK", "35. GROZNY",
    "36. SARATOV", "37. OMSK", "38. IRKUTSK", "39. VOLGOGRAD", "40. VORONEZH",
    "41. BELGOROD", "42. MAKHACHKALA", "43. VLADIKAVKAZ", "44. VLADIVOSTOK", "45. KALININGRAD",
    "46. CHELYABINSK", "47. KRASNOYARSK", "48. CHEBOKSARY", "49. KHABAROVSK", "50. PERM",
    "51. TULA", "52. RYAZAN", "53. MURMANSK", "54. PENZA", "55. KURSK",
    "56. ARKHANGELSK", "57. ORENBURG", "58. KIROV", "59. KEMEROVO", "60. TYUMEN",
    "61. TOLYATTI", "62. IVANOVO", "63. STAVROPOL", "64. SMOLENSK", "65. PSKOV",
    "66. BRYANSK", "67. OREL", "68. YAROSLAVL", "69. BARNAUL", "70. LIPETSK",
    "71. ULYANOVSK", "72. YAKUTSK", "73. TAMBOV", "74. BRATSK", "75. ASTRAKHAN",
    "76. CHITA", "77. KOSTROMA", "78. VLADIMIR", "79. KALUGA", "80. N.NOVGOROD",
    "81. TAGANROG", "82. VOLOGDA", "83. TVER", "84. TOMSK", "85. IZHEVSK",
    "86. SURGUT", "87. PODOLSK", "88. MAGADAN", "89. CHEREPOVETS", "90. NORILSK",
    "91. ASTANA", "92. TASHKENT",
)
# =============================================

bot = telebot.TeleBot(BOT_TOKEN)
user_temp = {}


# --- КАЛЬКУЛЯТОР ВИРТОВ ---
def parse_virts(text: str) -> float:
    s = text.lower().replace(" ", "").replace(",", ".")
    match = re.search(r"(\d+(?:\.\d+)?)", s)
    if not match:
        return 0.0
    num = float(match.group(1))
    rest = s[match.end():]

    if rest.startswith(("ккк", "kkk", "млрд", "b")):
        return num * 1_000_000_000
    if rest.startswith(("кк", "kk", "млн", "m")):
        return num * 1_000_000
    if rest.startswith(("к", "k", "тыс")):
        return num * 1_000
    return num


def format_virts(amount: float) -> str:
    if amount <= 0:
        return "0"
    if amount >= 1_000_000_000:
        val = round(amount / 1_000_000_000, 3)
        return f"{val:g}ккк ({int(amount):,})".replace(",", " ")
    if amount >= 1_000_000:
        val = round(amount / 1_000_000, 2)
        return f"{val:g}кк ({int(amount):,})".replace(",", " ")
    if amount >= 1_000:
        val = round(amount / 1_000, 1)
        return f"{val:g}к ({int(amount):,})".replace(",", " ")
    return f"{int(amount):,}".replace(",", " ")


# --- РАБОТА С БАЗОЙ ДАННЫХ (SQLite) ---
def init_db():
    conn = sqlite3.connect("accounts.db")
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS servers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS accounts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            server_id INTEGER NOT NULL,
            nickname TEXT NOT NULL,
            virts TEXT NOT NULL,
            password TEXT NOT NULL,
            note TEXT DEFAULT 'Нет приписки',
            FOREIGN KEY (server_id) REFERENCES servers (id) ON DELETE CASCADE
        )
    """)
    for srv in DEFAULT_SERVERS:
        cur.execute("INSERT OR IGNORE INTO servers (name) VALUES (?)", (srv,))
    conn.commit()
    conn.close()


def db_query(query, params=(), fetchone=False, fetchall=False):
    conn = sqlite3.connect("accounts.db")
    conn.execute("PRAGMA foreign_keys = ON")
    cur = conn.cursor()
    cur.execute(query, params)
    res = None
    if fetchone:
        res = cur.fetchone()
    elif fetchall:
        res = cur.fetchall()
    conn.commit()
    conn.close()
    return res


def is_allowed(user_id):
    return user_id in ALLOWED_USERS


# --- КЛАВИАТУРЫ ---
def main_menu_kb():
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True)
    kb.add(types.KeyboardButton("📦 Выбрать сервер"), types.KeyboardButton("📊 Общий баланс"))
    kb.add(types.KeyboardButton("➕ Добавить аккаунт"), types.KeyboardButton("⚙️ Серверы"))
    return kb


def cancel_kb():
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True)
    kb.add(types.KeyboardButton("❌ Отмена"))
    return kb


def build_servers_kb(prefix: str):
    servers = db_query("SELECT id, name FROM servers ORDER BY name", fetchall=True)
    kb = types.InlineKeyboardMarkup(row_width=3)
    buttons = [
        types.InlineKeyboardButton(srv_name, callback_data=f"{prefix}_{srv_id}")
        for srv_id, srv_name in servers
    ]
    kb.add(*buttons)
    return kb, len(servers)


def check_cancel(message):
    if message.text == "❌ Отмена":
        user_temp.pop(message.from_user.id, None)
        bot.send_message(message.chat.id, "Действие отменено.", reply_markup=main_menu_kb())
        return True
    return False


# --- ГЛАВНОЕ МЕНЮ ---
@bot.message_handler(commands=["start"])
def cmd_start(message):
    if not is_allowed(message.from_user.id):
        return bot.send_message(message.chat.id, "⛔ Доступ запрещён.")
    bot.clear_step_handler_by_chat_id(message.chat.id)
    bot.send_message(
        message.chat.id,
        "👋 База аккаунтов Black Russia готова к работе. Выберите действие:",
        reply_markup=main_menu_kb(),
    )


@bot.message_handler(func=lambda m: m.text == "❌ Отмена")
def cancel_btn(message):
    if not is_allowed(message.from_user.id):
        return
    bot.clear_step_handler_by_chat_id(message.chat.id)
    user_temp.pop(message.from_user.id, None)
    bot.send_message(message.chat.id, "Действие отменено.", reply_markup=main_menu_kb())


# --- ОБЩИЙ КАЛЬКУЛЯТОР ПО ВСЕМ СЕРВЕРАМ ---
@bot.message_handler(func=lambda m: m.text == "📊 Общий баланс")
def total_balance_all(message):
    if not is_allowed(message.from_user.id):
        return
    rows = db_query(
        """
        SELECT s.name, a.virts
        FROM accounts a
        JOIN servers s ON a.server_id = s.id
        ORDER BY s.name
        """,
        fetchall=True,
    )
    if not rows:
        return bot.send_message(message.chat.id, "📊 В базе пока нет ни одного аккаунта.")

    by_server = {}
    counts = {}
    grand_total = 0.0

    for srv_name, virts_str in rows:
        val = parse_virts(virts_str)
        by_server[srv_name] = by_server.get(srv_name, 0.0) + val
        counts[srv_name] = counts.get(srv_name, 0) + 1
        grand_total += val

    lines = ["📊 *Сводка виртов по серверам:*\n"]
    for srv_name, total in by_server.items():
        lines.append(f"🖥 *{srv_name}* ({counts[srv_name]} акк.) — `{format_virts(total)}`")

    lines.append(f"\n💰 *Всего по всем серверам:* `{format_virts(grand_total)}`")
    bot.send_message(message.chat.id, "\n".join(lines), parse_mode="Markdown")


# --- ПРОСМОТР СЕРВЕРОВ И АККАУНТОВ ---
@bot.message_handler(func=lambda m: m.text == "📦 Выбрать сервер")
def choose_server(message):
    if not is_allowed(message.from_user.id):
        return
    kb, count = build_servers_kb("srv_view")
    if count == 0:
        return bot.send_message(message.chat.id, "Список серверов пуст. Добавьте сервер через «⚙️ Серверы».")
    bot.send_message(message.chat.id, "Выберите сервер:", reply_markup=kb)


def send_server_accounts(chat_id, message_id, srv_id):
    srv = db_query("SELECT name FROM servers WHERE id = ?", (srv_id,), fetchone=True)
    if not srv:
        return
    (srv_name,) = srv

    accounts = db_query(
        "SELECT id, nickname, virts FROM accounts WHERE server_id = ? ORDER BY nickname",
        (srv_id,),
        fetchall=True,
    )

    total_virts = sum(parse_virts(virts) for _, _, virts in accounts)

    kb = types.InlineKeyboardMarkup()
    for acc_id, nick, virts in accounts:
        kb.add(types.InlineKeyboardButton(f"👤 {nick} — {virts}", callback_data=f"acc_view_{acc_id}"))

    kb.add(types.InlineKeyboardButton("➕ Добавить сюда аккаунт", callback_data=f"acc_add_to_{srv_id}"))
    kb.add(types.InlineKeyboardButton("🔙 Назад к серверам", callback_data="back_to_srvs"))

    if accounts:
        text = (
            f"🖥 Сервер: *{srv_name}*\n"
            f"👥 Аккаунтов: *{len(accounts)}*\n"
            f"💰 Общий баланс сервера: `{format_virts(total_virts)}`"
        )
    else:
        text = f"🖥 Сервер: *{srv_name}*\nНа этом сервере пока нет аккаунтов."

    bot.edit_message_text(text, chat_id, message_id, parse_mode="Markdown", reply_markup=kb)


# --- ДОБАВЛЕНИЕ АККАУНТА (ПОШАГОВО) ---
@bot.message_handler(func=lambda m: m.text == "➕ Добавить аккаунт")
def add_account_start(message):
    if not is_allowed(message.from_user.id):
        return
    kb, count = build_servers_kb("acc_add_to")
    if count == 0:
        return bot.send_message(message.chat.id, "Сначала добавьте сервер в разделе «⚙️ Серверы».")
    bot.send_message(message.chat.id, "На какой сервер добавляем аккаунт?", reply_markup=kb)


def step_add_nick(message):
    if check_cancel(message):
        return
    user_temp[message.from_user.id]["nickname"] = message.text.strip()
    msg = bot.send_message(
        message.chat.id,
        "Введите *количество виртов* (например: `10кк`, `5.5 млн` или `12 500 000`):",
        parse_mode="Markdown",
    )
    bot.register_next_step_handler(msg, step_add_virts)


def step_add_virts(message):
    if check_cancel(message):
        return
    user_temp[message.from_user.id]["virts"] = message.text.strip()
    msg = bot.send_message(message.chat.id, "Введите *пароль* от аккаунта:", parse_mode="Markdown")
    bot.register_next_step_handler(msg, step_add_pass)


def step_add_pass(message):
    if check_cancel(message):
        return
    user_temp[message.from_user.id]["password"] = message.text.strip()
    msg = bot.send_message(
        message.chat.id,
        "Введите *приписку* (например: другой пароль от почты, привязка) или отправьте `-`, если без приписки:",
        parse_mode="Markdown",
    )
    bot.register_next_step_handler(msg, step_add_finish)


def step_add_finish(message):
    if check_cancel(message):
        return
    note = message.text.strip()
    if note == "-":
        note = "Нет приписки"
    data = user_temp.pop(message.from_user.id)
    db_query(
        "INSERT INTO accounts (server_id, nickname, virts, password, note) VALUES (?, ?, ?, ?, ?)",
        (data["server_id"], data["nickname"], data["virts"], data["password"], note),
    )
    bot.send_message(
        message.chat.id,
        f"✅ Аккаунт *{data['nickname']}* ({data['virts']}) добавлен в базу!",
        parse_mode="Markdown",
        reply_markup=main_menu_kb(),
    )

    # --- РЕДАКТИРОВАНИЕ ПОЛЕЙ АККАУНТА ---


def step_edit_field(message, field_name, acc_id):
    if check_cancel(message):
        return
    db_query(f"UPDATE accounts SET {field_name} = ? WHERE id = ?", (message.text.strip(), acc_id))
    bot.send_message(message.chat.id, "✅ Данные аккаунта обновлены!", reply_markup=main_menu_kb())

    # --- УПРАВЛЕНИЕ СЕРВЕРАМИ ---


@bot.message_handler(func=lambda m: m.text == "⚙️ Серверы")
def manage_servers(message):
    if not is_allowed(message.from_user.id):
        return
    kb = types.InlineKeyboardMarkup()
    kb.add(types.InlineKeyboardButton("➕ Добавить новый сервер", callback_data="srv_add"))
    kb.add(types.InlineKeyboardButton("🗑 Удалить сервер", callback_data="srv_del_menu"))
    bot.send_message(message.chat.id, "Управление списком серверов:", reply_markup=kb)


def step_add_server(message):
    if check_cancel(message):
        return
    name = message.text.strip()
    try:
        db_query("INSERT INTO servers (name) VALUES (?)", (name,))
        bot.send_message(
            message.chat.id,
            f"✅ Сервер *{name}* добавлен!",
            parse_mode="Markdown",
            reply_markup=main_menu_kb(),
        )
    except sqlite3.IntegrityError:
        bot.send_message(message.chat.id, "⚠️ Такой сервер уже существует.", reply_markup=main_menu_kb())


# --- ОБРАБОТКА ВСЕХ INLINE-КНОПОК ---
@bot.callback_query_handler(func=lambda call: True)
def callbacks(call):
    if not is_allowed(call.from_user.id):
        return bot.answer_callback_query(call.id, "⛔ Доступ запрещён.")

    data = call.data
    chat_id = call.message.chat.id
    msg_id = call.message.message_id

    if data.startswith("srv_view_"):
        parts = data.split("_")
        send_server_accounts(chat_id, msg_id, int(parts[-1]))

    elif data == "back_to_srvs":
        kb, _ = build_servers_kb("srv_view")
        bot.edit_message_text("Выберите сервер:", chat_id, msg_id, reply_markup=kb)

    elif data.startswith("acc_view_"):
        parts = data.split("_")
        acc = db_query(
            """
            SELECT a.id, a.nickname, a.virts, a.password, a.note, s.name, s.id
            FROM accounts a JOIN servers s ON a.server_id = s.id
            WHERE a.id = ?
            """,
            (int(parts[-1]),),
            fetchone=True,
        )
        if not acc:
            return bot.answer_callback_query(call.id, "Аккаунт уже удалён", show_alert=True)

        acc_id, nick, virts, password, note, srv_name, srv_id = acc
        text = (
            f"🖥 *Сервер:* {srv_name}\n"
            f"👤 *Ник:* `{nick}`\n"
            f"💰 *Вирты:* `{virts}`\n"
            f"🔑 *Пароль:* `{password}`\n"
            f"📝 *Приписка:* {note}"
        )
        kb = types.InlineKeyboardMarkup()
        kb.row(
            types.InlineKeyboardButton("💰 Изменить вирты", callback_data=f"edit_virts_{acc_id}"),
            types.InlineKeyboardButton("🔑 Пароль", callback_data=f"edit_pass_{acc_id}"),
        )
        kb.row(
            types.InlineKeyboardButton("📝 Приписка", callback_data=f"edit_note_{acc_id}"),
            types.InlineKeyboardButton("🗑 Удалить акк", callback_data=f"del_acc_{acc_id}"),
        )
        kb.add(types.InlineKeyboardButton("🔙 Назад к списку", callback_data=f"srv_view_{srv_id}"))
        bot.edit_message_text(text, chat_id, msg_id, parse_mode="Markdown", reply_markup=kb)

    elif data.startswith("edit_"):
        parts = data.split("_")
        field_map = {
            "virts": ("virts", "новое количество виртов"),
            "pass": ("password", "новый пароль"),
            "note": ("note", "новую приписку"),
        }
        field_db, prompt_text = field_map.get(parts[1])
        msg = bot.send_message(chat_id, f"Введите {prompt_text}:", reply_markup=cancel_kb())
        bot.register_next_step_handler(msg, step_edit_field, field_db, int(parts[-1]))

    elif data.startswith("del_acc_"):
        parts = data.split("_")
        acc_id = int(parts[-1])
        kb = types.InlineKeyboardMarkup()
        kb.row(
            types.InlineKeyboardButton("✅ Да, удалить", callback_data=f"del_confirm_{acc_id}"),
            types.InlineKeyboardButton("❌ Отмена", callback_data=f"acc_view_{acc_id}"),
        )
        bot.edit_message_text("Точно удалить этот аккаунт из базы?", chat_id, msg_id, reply_markup=kb)

    elif data.startswith("del_confirm_"):
        parts = data.split("_")
        acc_id = int(parts[-1])
        acc = db_query("SELECT server_id FROM accounts WHERE id = ?", (acc_id,), fetchone=True)
        db_query("DELETE FROM accounts WHERE id = ?", (acc_id,))
        bot.answer_callback_query(call.id, "🗑 Аккаунт удалён!", show_alert=True)
        if acc:
            (srv_id,) = acc
            send_server_accounts(chat_id, msg_id, srv_id)

    elif data.startswith("acc_add_to_"):
        parts = data.split("_")
        user_temp[call.from_user.id] = {"server_id": int(parts[-1])}
        msg = bot.send_message(chat_id, "Введите *ник* аккаунта:", parse_mode="Markdown", reply_markup=cancel_kb())
        bot.register_next_step_handler(msg, step_add_nick)

    elif data == "srv_add":
        msg = bot.send_message(
            chat_id,
            "Введите название нового сервера (например: `93. NEW`):",
            parse_mode="Markdown",
            reply_markup=cancel_kb(),
        )
        bot.register_next_step_handler(msg, step_add_server)

    elif data == "srv_del_menu":
        kb, _ = build_servers_kb("srv_del")
        bot.edit_message_text("Нажмите на сервер, который нужно удалить:", chat_id, msg_id, reply_markup=kb)

    elif data.startswith("srv_del_"):
        parts = data.split("_")
        db_query("DELETE FROM servers WHERE id = ?", (int(parts[-1]),))
        bot.answer_callback_query(call.id, "Сервер удалён", show_alert=True)
        bot.delete_message(chat_id, msg_id)

    bot.answer_callback_query(call.id)


# --- ЗАПУСК ---
if __name__ == "__main__":
    init_db()
    bot.remove_webhook()
    print("Бот запущен...")
    bot.infinity_polling(skip_pending=True)