"""
ТестЗона — Telegram Bot + Mini App
====================================

Установка:
    pip install python-telegram-bot==20.7

Запуск:
    1. Создай бота у @BotFather → получи TOKEN
    2. Загрузи miniapp.html на хостинг (GitHub Pages, Vercel, Netlify и т.д.)
       ИЛИ используй ngrok для локального тестирования:
           pip install ngrok
           ngrok http 8080
           python -m http.server 8080  (в папке с miniapp.html)
    3. Вставь URL мини-приложения в MINI_APP_URL
    4. Вставь токен бота в BOT_TOKEN
    5. python bot.py

Настройка кнопки в BotFather:
    /mybots → твой бот → Bot Settings → Menu Button
    → Set menu button URL → вставь MINI_APP_URL

Команды для BotFather (/setcommands):
    start - Открыть ТестЗону
    tests - Список тестов
    help - Помощь
"""
from flask import Flask
import threading
import json
import os
from telegram import (
    Update, InlineKeyboardButton, InlineKeyboardMarkup,
    WebAppInfo, MenuButtonWebApp, BotCommand
)
from telegram.ext import (
    Application, CommandHandler, MessageHandler,
    CallbackQueryHandler, filters, ContextTypes
)
import sqlite3
import json

conn = sqlite3.connect("quiz.db", check_same_thread=False)
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS quizzes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    title TEXT,
    questions TEXT
)
""")

conn.commit()

# ─── CONFIG ──────────────────────────────────────────────────
BOT_TOKEN = os.getenv("BOT_TOKEN")
MINI_APP_URL = "https://quizbotee.netlify.app/"
# Например: "https://yourname.github.io/testzone/" или "https://abc123.ngrok.io"

DATA_FILE = "testzone_data.json"

# ─── DATA ────────────────────────────────────────────────────
def load():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, encoding="utf-8") as f:
            return json.load(f)
    return {"tests": [], "users": {}}

def save(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def init_data():
    data = load()
    if not data["tests"]:
        data["tests"] = [
            {
                "id": "s1",
                "title": "Кто ты из архетипов Юнга?",
                "emoji": "🔮",
                "cat": "психология",
                "plays": 1240,
                "results": ["Герой ⚔️", "Маг 🔮", "Мудрец 📚", "Бунтарь ⚡"]
            },
            {
                "id": "s2",
                "title": "Какой ты тип в отношениях?",
                "emoji": "💕",
                "cat": "отношения",
                "plays": 987,
                "results": ["Надёжный партнёр 🤝", "Страстный романтик 🔥", "Независимый дух 🦋", "Глубокий мыслитель 🌙"]
            },
            {
                "id": "s3",
                "title": "Твой стиль жизни — какой он?",
                "emoji": "🌈",
                "cat": "lifestyle",
                "plays": 654,
                "results": ["Искатель приключений 🏔️", "Творческая душа 🎨", "Уютный интроверт ☕", "Социальная бабочка 🦋"]
            },
            {
                "id": "s4",
                "title": "Кто ты из персонажей Гарри Поттера?",
                "emoji": "⚡",
                "cat": "фэндом",
                "plays": 1891,
                "results": ["Гермиона 📚", "Гарри ⚡", "Рон ♟️", "Луна 🌙"]
            },
        ]
        save(data)

# ─── KEYBOARD BUILDERS ───────────────────────────────────────
def main_kb():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton(
            "🎯 Открыть ТестЗону",
            web_app=WebAppInfo(url=MINI_APP_URL)
        )],
        [
            InlineKeyboardButton("📋 Список тестов", callback_data="list_tests"),
            InlineKeyboardButton("📊 Топ тестов", callback_data="top_tests"),
        ],
        [InlineKeyboardButton("❓ Как это работает", callback_data="how_it_works")],
    ])

# ─── /start ──────────────────────────────────────────────────
async def cmd_start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    name = user.first_name if user else "друг"

    text = (
        f"✨ Привет, {name}!\n\n"
        f"*ТестЗона* — тесты «кто ты», «какой ты» и «твой тип».\n\n"
        f"🔮 Узнай свой архетип\n"
        f"💕 Разберись в отношениях\n"
        f"🌈 Открой свой стиль жизни\n"
        f"⚡ Найди своего персонажа\n\n"
        f"Нажми кнопку ниже, чтобы открыть приложение 👇"
    )
    await update.message.reply_text(text, parse_mode="Markdown", reply_markup=main_kb())

# ─── /tests ──────────────────────────────────────────────────
async def cmd_tests(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    data = load()
    tests = data["tests"][:8]
    lines = "\n".join(f"{t['emoji']} *{t['title']}* — {t['plays']} прохождений" for t in tests)
    await update.message.reply_text(
        f"📋 *Доступные тесты:*\n\n{lines}\n\n"
        f"👉 Все тесты в приложении:",
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup([[
            InlineKeyboardButton("🎯 Открыть ТестЗону", web_app=WebAppInfo(url=MINI_APP_URL))
        ]])
    )

# ─── /help ───────────────────────────────────────────────────
async def cmd_help(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🆘 *Помощь*\n\n"
        "*/start* — главное меню\n"
        "*/tests* — список тестов\n\n"
        "🎯 *Как проходить тесты*\n"
        "Открой приложение → выбери тест → отвечай на вопросы → получи результат!\n\n"
        "✏️ *Как создать тест*\n"
        "В приложении нажми «Создать» → заполни форму → опубликуй!\n\n"
        "📤 *Поделиться результатом*\n"
        "После прохождения нажми «Отправить в Telegram» — и результат пойдёт друзьям!",
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup([[
            InlineKeyboardButton("🎯 Открыть приложение", web_app=WebAppInfo(url=MINI_APP_URL))
        ]])
    )

# ─── CALLBACKS ───────────────────────────────────────────────
async def on_callback(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = load()

    if query.data == "list_tests":
        tests = data["tests"]
        lines = []
        for t in tests[:10]:
            lines.append(f"{t['emoji']} {t['title']}")
        text = "📋 *Тесты в ТестЗоне:*\n\n" + "\n".join(lines) + "\n\n_Все тесты — в приложении_"
        kb = InlineKeyboardMarkup([
            [InlineKeyboardButton("🎯 Открыть ТестЗону", web_app=WebAppInfo(url=MINI_APP_URL))],
            [InlineKeyboardButton("← Назад", callback_data="back_main")]
        ])
        await query.edit_message_text(text, parse_mode="Markdown", reply_markup=kb)

    elif query.data == "top_tests":
        tests = sorted(data["tests"], key=lambda t: t.get("plays",0), reverse=True)[:5]
        lines = [f"{i+1}. {t['emoji']} {t['title']} — {t.get('plays',0)} прохождений"
                 for i,t in enumerate(tests)]
        text = "🏆 *Топ тестов:*\n\n" + "\n".join(lines)
        kb = InlineKeyboardMarkup([
            [InlineKeyboardButton("🎯 Открыть ТестЗону", web_app=WebAppInfo(url=MINI_APP_URL))],
            [InlineKeyboardButton("← Назад", callback_data="back_main")]
        ])
        await query.edit_message_text(text, parse_mode="Markdown", reply_markup=kb)

    elif query.data == "how_it_works":
        text = (
            "🔮 *Как работают тесты?*\n\n"
            "Тесты в стиле «кто ты» — это не строгая наука, а способ узнать себя через призму разных образов.\n\n"
            "💡 *Как считается результат?*\n"
            "Каждый ответ ведёт к одному из типов. В конце побеждает тот тип, который набрал больше всего голосов.\n\n"
            "✏️ *Можно создать свой тест?*\n"
            "Да! В приложении нажми «Создать» и пройди простой конструктор.\n\n"
            "📤 *Как поделиться результатом?*\n"
            "После прохождения появится кнопка «Отправить в Telegram»."
        )
        kb = InlineKeyboardMarkup([
            [InlineKeyboardButton("🎯 Попробовать", web_app=WebAppInfo(url=MINI_APP_URL))],
            [InlineKeyboardButton("← Назад", callback_data="back_main")]
        ])
        await query.edit_message_text(text, parse_mode="Markdown", reply_markup=kb)

    elif query.data == "back_main":
        user = update.effective_user
        name = user.first_name if user else "друг"
        await query.edit_message_text(
            f"✨ Привет, {name}!\n\n*ТестЗона* — тесты «кто ты», «какой ты» и «твой тип».\n\nНажми кнопку чтобы открыть 👇",
            parse_mode="Markdown",
            reply_markup=main_kb()
        )

# ─── WEB APP DATA (когда пользователь делится результатом) ───
async def on_web_app_data(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Получаем данные из мини-приложения если нужно"""
    data_str = update.message.web_app_data.data
    try:
        payload = json.loads(data_str)
        action = payload.get("action")

        if action == "result":
            test_title = payload.get("testTitle","Тест")
            result_name = payload.get("resultName","Результат")
            result_emoji = payload.get("resultEmoji","✨")
            pct = payload.get("pct", 0)

            await update.message.reply_text(
                f"🎯 *Результат теста*\n\n"
                f"📝 {test_title}\n"
                f"Ты: *{result_emoji} {result_name}*\n"
                f"Совпадение: *{pct}%*\n\n"
                f"Поделись с друзьями!",
                parse_mode="Markdown",
                reply_markup=InlineKeyboardMarkup([[
                    InlineKeyboardButton("🎯 Пройти этот тест", web_app=WebAppInfo(url=MINI_APP_URL))
                ]])
            )

        elif action == "published":
            test_title = payload.get("title", "Тест")
            questions = payload.get("questions", [])
        
            user_id = update.effective_user.id
        
            questions_json = json.dumps(questions)
        
            cursor.execute(
                "INSERT INTO quizzes (user_id, title, questions) VALUES (?, ?, ?)",
                (user_id, test_title, questions_json)
            )

            conn.commit()

            await update.message.reply_text(
                f"🎉 Твой тест *«{test_title}»* опубликован и сохранён!",
                parse_mode="Markdown"
            )
    except Exception:
        pass

# ─── INLINE SHARING (поделиться результатом inline) ──────────
async def on_inline(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Позволяет отправлять результат в чаты через @bot_name"""
    from telegram import InlineQueryResultArticle, InputTextMessageContent
    query = update.inline_query.query

    if not query:
        return

    result = [
        InlineQueryResultArticle(
            id="share_result",
            title="Поделиться результатом",
            description=query[:100],
            input_message_content=InputTextMessageContent(
                message_text=f"🧠 *ТестЗона*\n\n{query}",
                parse_mode="Markdown"
            ),
            reply_markup=InlineKeyboardMarkup([[
                InlineKeyboardButton(
                    "🎯 Пройти этот тест",
                    web_app=WebAppInfo(url=MINI_APP_URL)
                )
            ]])
        )
    ]
    await update.inline_query.answer(result, cache_time=0)

# ─── SETUP & RUN ─────────────────────────────────────────────
async def post_init(app):
    """Устанавливаем команды и кнопку меню"""
    await app.bot.set_my_commands([
        BotCommand("start", "Открыть ТестЗону"),
        BotCommand("tests", "Список тестов"),
        BotCommand("help", "Помощь"),
    ])
    # Кнопка меню открывает мини-приложение напрямую
    try:
        await app.bot.set_chat_menu_button(
            menu_button=MenuButtonWebApp(
                text="🎯 ТестЗона",
                web_app=WebAppInfo(url=MINI_APP_URL)
            )
        )
        print("✅ Кнопка меню установлена")
    except Exception as e:
        print(f"⚠️ Не удалось установить кнопку меню: {e}")

def main():
    if BOT_TOKEN == "ВСТАВЬ_ТОКЕН_БОТА_СЮДА":
        print("❌ Вставь токен бота в переменную BOT_TOKEN!")
        return
    if MINI_APP_URL == "ВСТАВЬ_URL_МИНИ_ПРИЛОЖЕНИЯ_СЮДА":
        print("❌ Вставь URL мини-приложения в MINI_APP_URL!")
        return

    init_data()
    print("🤖 ТестЗона бот запускается...")
    print(f"📱 Mini App URL: {MINI_APP_URL}")

    app = (
        Application.builder()
        .token(BOT_TOKEN)
        .post_init(post_init)
        .build()
    )

    from telegram.ext import InlineQueryHandler
    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("tests", cmd_tests))
    app.add_handler(CommandHandler("help", cmd_help))
    app.add_handler(CallbackQueryHandler(on_callback))
    app.add_handler(MessageHandler(filters.StatusUpdate.WEB_APP_DATA, on_web_app_data))
    app.add_handler(InlineQueryHandler(on_inline))

    print("✅ Бот запущен! Ctrl+C для остановки.")
    app.run_polling(allowed_updates=Update.ALL_TYPES)

app = Flask('')

@app.route('/')
def home():
    return "I'm alive"

def run():
    app.run(host='0.0.0.0', port=10000)

def keep_alive():
    t = threading.Thread(target=run)
    t.start()

if __name__ == "__main__":
    keep_alive()
    main()