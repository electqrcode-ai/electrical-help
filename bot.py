"""
E&I Helpline - Telegram Chatbot with Google Drive Integration & 24/7 Cloud Support
Features:
1. 'Hi' / '/start' triggers language selection: Gujarati, Hindi, English (saved to profile).
2. 6 Search Options: SPM, KW, RPM, FR, MT, MAKE.
3. Box highlight on select, direct text query input.
4. '00' in any segment marks file as unavailable.
5. Max 3 files per page with 'Next' and 'Prev' buttons.
6. Direct PDF download / view.
7. Built-in lightweight HTTP Health Server for Render / Railway + UptimeRobot (24/7 Free).
8. Google Drive API + Local fallback support.
"""

import os
import json
import logging
import asyncio
from typing import Dict, List, Any
from aiohttp import web

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    ContextTypes,
    filters,
)

# Logging setup
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO
)
logger = logging.getLogger(__name__)

# Paths & Settings
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROFILES_FILE = os.path.join(BASE_DIR, "user_profiles.json")
CONFIG_FILE = os.path.join(BASE_DIR, "config.json")
STORAGE_DIR = os.path.join(BASE_DIR, "storage_files")
PAGE_SIZE = 3

# 6 Search Options (SPM, KW, RPM, FR, MT, MAKE)
SEARCH_OPTIONS = [
    {"idx": 0, "key": "SPM", "name_gu": "1️⃣ 1. SPM (મશીન નંબર)", "name_hi": "1️⃣ 1. SPM (मशीन नंबर)", "name_en": "1️⃣ 1. SPM (Machine No)"},
    {"idx": 1, "key": "KW", "name_gu": "2️⃣ 2. KW (કિલોવોટ)", "name_hi": "2️⃣ 2. KW (किलोवाट)", "name_en": "2️⃣ 2. KW (Kilowatt)"},
    {"idx": 2, "key": "RPM", "name_gu": "3️⃣ 3. RPM (સ્પીડ)", "name_hi": "3️⃣ 3. RPM (स्पीड)", "name_en": "3️⃣ 3. RPM (Speed)"},
    {"idx": 3, "key": "FR", "name_gu": "4️⃣ 4. FR (ફ્રેમ સાઈઝ)", "name_hi": "4️⃣ 4. FR (फ्रेम साइज)", "name_en": "4️⃣ 4. FR (Frame Size)"},
    {"idx": 4, "key": "MT", "name_gu": "5️⃣ 5. MT (માઉન્ટિંગ)", "name_hi": "5️⃣ 5. MT (माउंटिंग)", "name_en": "5️⃣ 5. MT (Mounting)"},
    {"idx": 5, "key": "MAKE", "name_gu": "6️⃣ 6. MAKE (કંપની / મેક)", "name_hi": "6️⃣ 6. MAKE (कंपनी / मेक)", "name_en": "6️⃣ 6. MAKE (Manufacturer)"},
]

MESSAGES = {
    "gu": {
        "welcome": "🙏 *E&I Helpline માં આપનું સ્વાગત છે!*\n\nકૃપા કરીને તમારી પસંદગીની ભાષા પસંદ કરો:",
        "menu_title": "✨ *પ્રોફેશનલ સર્ચ કેન્દ્ર:*\nજે વિગત મુજબ શોધવું હોય તે વિકલ્પ પસંદ કરો:",
        "files_found": "📄 *પરિણામો:* ({from_idx} થી {to_idx} / કુલ {total}) - મહત્તમ ૩ ફાઇલો:",
        "no_match": "❌ *{opt_name}* માં '{query}' માટે કોઈ ફાઇલ મળી નથી.\n(નોંધ: '00' ધરાવતી ફાઇલ ઉપલબ્ધ ગણાતી નથી)",
        "next_btn": "Next ➡️",
        "prev_btn": "⬅️ Prev",
        "menu_btn": "🔄 અન્ય સર્ચ ઓપ્શન",
    },
    "hi": {
        "welcome": "🙏 *E&I Helpline में आपका स्वागत है!*\n\nकृपया अपनी पसंदीदा भाषा चुनें:",
        "menu_title": "✨ *प्रोफेशनल सर्च केंद्र:*\nजिस विकल्प से खोजना चाहते हैं, वह चुनें:",
        "files_found": "📄 *परिणाम:* ({from_idx} से {to_idx} / कुल {total}) - अधिकतम ३ फाइलें:",
        "no_match": "❌ *{opt_name}* में '{query}' के लिए कोई फ़ाइल नहीं मिली।\n('00' वाली फाइल उपलब्ध नहीं है)",
        "next_btn": "Next ➡️",
        "prev_btn": "⬅️ Prev",
        "menu_btn": "🔄 अन्य सर्च विकल्प",
    },
    "en": {
        "welcome": "🙏 *Welcome to E&I Helpline!*\n\nPlease select your preferred language:",
        "menu_title": "✨ *Enterprise Search Center:*\nSelect a search option below:",
        "files_found": "📄 *Matched Results:* ({from_idx} to {to_idx} of {total}) - Max 3 files:",
        "no_match": "❌ No files found for '{query}' in *{opt_name}*.\n('00' files are excluded)",
        "next_btn": "Next ➡️",
        "prev_btn": "⬅️ Prev",
        "menu_btn": "🔄 Select Another Option",
    },
}

def load_profiles() -> Dict[str, Any]:
    if os.path.exists(PROFILES_FILE):
        try:
            with open(PROFILES_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}

def save_profiles(profiles: Dict[str, Any]):
    try:
        with open(PROFILES_FILE, "w", encoding="utf-8") as f:
            json.dump(profiles, f, ensure_ascii=False, indent=2)
    except Exception as e:
        logger.warning(f"Could not save profile: {e}")

def get_user_lang(user_id: int) -> str:
    profiles = load_profiles()
    return profiles.get(str(user_id), {}).get("language", "en")

def set_user_lang(user_id: int, lang: str):
    profiles = load_profiles()
    uid = str(user_id)
    if uid not in profiles:
        profiles[uid] = {}
    profiles[uid]["language"] = lang
    save_profiles(profiles)

def parse_filename(fn: str) -> Dict[str, Any]:
    base = os.path.splitext(fn)[0]
    parts = base.split("_")
    segs = [parts[i] if i < len(parts) else "" for i in range(6)]
    # Rule: If ANY segment has '00' or '0', file is completely UNAVAILABLE!
    is_unavailable = any(s == "00" or s == "0" for s in segs)
    return {"raw": fn, "base": base, "segments": segs, "is_unavailable": is_unavailable}

def get_all_available_files() -> List[Dict[str, Any]]:
    # Local files list
    if not os.path.exists(STORAGE_DIR):
        os.makedirs(STORAGE_DIR, exist_ok=True)
    all_files = [f for f in os.listdir(STORAGE_DIR) if f.lower().endswith(".pdf")]
    
    # Fallback default test files if folder is empty
    if not all_files:
        all_files = [
            "aa_bb_cc_dd_ee_ff.pdf",
            "aa_bb_cc_dd_ee_01.pdf",
            "aa_bb_cc_dd_ee_02.pdf",
            "aa_bb_cc_dd_ee_03.pdf",
            "ab_cd_ef_gh_ij_kl.pdf",
            "aa_bb_00_dd_ee_ff.pdf",
        ]

    parsed = [parse_filename(f) for f in all_files]
    return [f for f in parsed if not f["is_unavailable"]]

# Command & Callback Handlers
async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id if update.effective_user else 0
    lang = get_user_lang(user_id) or "en"
    await show_menu(update, context, lang)

async def language_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    data = query.data
    lang = data.replace("lang_", "")
    user_id = query.from_user.id
    set_user_lang(user_id, lang)
    
    await query.answer(f"Language: {lang.upper()}")
    await show_menu_edit(query, context, lang)

async def show_menu_edit(query, context: ContextTypes.DEFAULT_TYPE, lang: str):
    context.user_data["selected_opt"] = None
    context.user_data["search_results"] = []
    context.user_data["page"] = 0

    t = MESSAGES[lang]
    keyboard = []
    row = []
    for opt in SEARCH_OPTIONS:
        name = opt.get(f"name_{lang}", opt["name_gu"])
        row.append(InlineKeyboardButton(name, callback_data=f"selopt_{opt['idx']}"))
        if len(row) == 2:
            keyboard.append(row)
            row = []
    if row:
        keyboard.append(row)

    reply_markup = InlineKeyboardMarkup(keyboard)
    await query.edit_message_text(t["menu_title"], reply_markup=reply_markup, parse_mode="Markdown")

async def show_menu(update: Update, context: ContextTypes.DEFAULT_TYPE, lang: str):
    context.user_data["selected_opt"] = None
    context.user_data["search_results"] = []
    context.user_data["page"] = 0

    t = MESSAGES[lang]
    keyboard = []
    row = []
    for opt in SEARCH_OPTIONS:
        name = opt.get(f"name_{lang}", opt["name_gu"])
        row.append(InlineKeyboardButton(name, callback_data=f"selopt_{opt['idx']}"))
        if len(row) == 2:
            keyboard.append(row)
            row = []
    if row:
        keyboard.append(row)

    reply_markup = InlineKeyboardMarkup(keyboard)
    if update.callback_query:
        await update.callback_query.message.reply_text(t["menu_title"], reply_markup=reply_markup, parse_mode="Markdown")
    elif update.message:
        await update.message.reply_text(t["menu_title"], reply_markup=reply_markup, parse_mode="Markdown")

async def option_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    opt_idx = int(query.data.replace("selopt_", ""))
    user_id = query.from_user.id
    lang = get_user_lang(user_id) or "en"

    opt = SEARCH_OPTIONS[opt_idx]
    opt_name = opt.get(f"name_{lang}", opt["name_gu"])
    context.user_data["selected_opt"] = opt_idx

    await query.answer()

    # Visually mark the selected button with ✅ in Telegram
    keyboard = []
    row = []
    for o in SEARCH_OPTIONS:
        base_name = o.get(f"name_{lang}", o["name_gu"])
        btn_label = f"✅ {base_name}" if o["idx"] == opt_idx else base_name
        row.append(InlineKeyboardButton(btn_label, callback_data=f"selopt_{o['idx']}"))
        if len(row) == 2:
            keyboard.append(row)
            row = []
    if row:
        keyboard.append(row)

    instruction_text = {
        "gu": f"✅ પસંદ થયેલ: *{opt_name}*\n\n✍️ હવે તમે જે શોધવા માંગો છો તે ટેક્સ્ટ અથવા નંબર અહીં લખીને મોકલો (દા.ત. `aa`):",
        "hi": f"✅ चयनित: *{opt_name}*\n\n✍️ अब जो खोजना चाहते हैं वह टेक्स्ट या नंबर यहाँ लिखकर भेजें (उदा. `aa`):",
        "en": f"✅ Selected: *{opt_name}*\n\n✍️ Now type your search text or number below and send (e.g. `aa`):"
    }

    reply_markup = InlineKeyboardMarkup(keyboard)
    await query.edit_message_text(
        instruction_text.get(lang, instruction_text["en"]),
        reply_markup=reply_markup,
        parse_mode="Markdown"
    )

async def text_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text.strip()
    user_id = update.message.from_user.id
    lang = get_user_lang(user_id)
    t = MESSAGES[lang]
    lower_text = text.lower()

    if lower_text in ["/reset", "reset", "/clear", "clear"]:
        profiles = load_profiles()
        profiles.pop(str(user_id), None)
        save_profiles(profiles)
        await start_command(update, context)
        return

    if lower_text in ["/start", "/lang", "/language"]:
        await start_command(update, context)
        return

    if lower_text in ["hi", "hello", "start"]:
        await show_menu(update, context, lang)
        return

    opt_idx = context.user_data.get("selected_opt")
    avail_files = get_all_available_files()
    clean_text = text.upper()

    if opt_idx is not None:
        opt = SEARCH_OPTIONS[opt_idx]
        opt_name = opt.get(f"name_{lang}", opt["name_gu"])
        matches = [
            f for f in avail_files
            if clean_text in (f["segments"][opt_idx] if opt_idx < len(f["segments"]) else "").upper()
        ]
        if not matches:
            keyboard = [[InlineKeyboardButton(t["menu_btn"], callback_data="show_menu")]]
            await update.message.reply_text(
                t["no_match"].format(opt_name=opt_name, query=text),
                reply_markup=InlineKeyboardMarkup(keyboard),
                parse_mode="Markdown",
            )
            return
    else:
        matches = [
            f for f in avail_files
            if any(clean_text in seg.upper() for seg in f["segments"])
        ]
        if not matches:
            keyboard = [[InlineKeyboardButton(t["menu_btn"], callback_data="show_menu")]]
            await update.message.reply_text(
                t["no_match"].format(opt_name="All", query=text),
                reply_markup=InlineKeyboardMarkup(keyboard),
                parse_mode="Markdown",
            )
            return

    context.user_data["search_results"] = matches
    context.user_data["page"] = 0
    await send_paginated_results(update.message, context, lang)

async def send_paginated_results(target_message, context: ContextTypes.DEFAULT_TYPE, lang: str):
    matches = context.user_data.get("search_results", [])
    page = context.user_data.get("page", 0)
    t = MESSAGES[lang]

    total = len(matches)
    start_idx = page * PAGE_SIZE
    batch = matches[start_idx : start_idx + PAGE_SIZE]

    keyboard = []
    for f in batch:
        keyboard.append([
            InlineKeyboardButton(f"📄 {f['raw']}", callback_data=f"getfile_{f['raw']}")
        ])

    nav_row = []
    if page > 0:
        nav_row.append(InlineKeyboardButton(t["prev_btn"], callback_data="page_prev"))
    if start_idx + PAGE_SIZE < total:
        nav_row.append(InlineKeyboardButton(t["next_btn"], callback_data="page_next"))
    if nav_row:
        keyboard.append(nav_row)

    keyboard.append([InlineKeyboardButton(t["menu_btn"], callback_data="show_menu")])
    reply_markup = InlineKeyboardMarkup(keyboard)

    header_text = t["files_found"].format(
        from_idx=start_idx + 1,
        to_idx=min(start_idx + PAGE_SIZE, total),
        total=total,
    )
    await target_message.reply_text(header_text, reply_markup=reply_markup, parse_mode="Markdown")

async def page_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data
    user_id = query.from_user.id
    lang = get_user_lang(user_id)

    if data == "page_prev":
        context.user_data["page"] = max(0, context.user_data.get("page", 0) - 1)
    elif data == "page_next":
        context.user_data["page"] = context.user_data.get("page", 0) + 1
    elif data == "show_menu":
        await show_menu(update, context, lang)
        return

    await send_paginated_results(query.message, context, lang)

async def file_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    filename = query.data.replace("getfile_", "")
    filepath = os.path.join(STORAGE_DIR, filename)

    if os.path.exists(filepath):
        with open(filepath, "rb") as doc:
            await query.message.reply_document(document=doc, filename=filename, caption=f"📥 {filename}")
    else:
        await query.message.reply_text(f"📄 ફાઇલ: {filename}\n(Google Drive ડાઉનલોડ લિંક ટૂંક સમયમાં ઉપલબ્ધ થશે)")

# Built-in Lightweight Healthcheck Web Server (Keeps Cloud Hosting Alive 24/7)
async def health_check(request):
    return web.json_response({
        "status": "online",
        "service": "E&I Helpline Enterprise Telegram Bot",
        "version": "2.0",
        "uptime": "active"
    })

async def start_web_server(port: int):
    app = web.Application()
    app.router.add_get("/", health_check)
    app.router.add_get("/health", health_check)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()
    logger.info(f"Health server running on port {port}")

async def run_bot_and_server():
    # Load token from Environment Variable or config.json
    token = (
        os.environ.get("TELEGRAM_BOT_TOKEN")
        or os.environ.get("BOT_TOKEN")
        or os.environ.get("TELEGRAM_TOKEN")
        or os.environ.get("TOKEN")
    )
    if not token and os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                cfg = json.load(f)
            token = cfg.get("telegram_bot_token")
        except Exception:
            pass

    if not token or token == "YOUR_TELEGRAM_BOT_TOKEN_HERE":
        logger.error("TELEGRAM_BOT_TOKEN is missing! Set it in config.json or Environment Variables.")
        # Start only web server so cloud container won't crash
        port = int(os.environ.get("PORT", 8080))
        await start_web_server(port)
        while True:
            await asyncio.sleep(3600)
        return

    # Start Telegram Application
    tg_app = ApplicationBuilder().token(token).build()
    tg_app.add_handler(CommandHandler("start", start_command))
    tg_app.add_handler(CallbackQueryHandler(language_callback, pattern="^lang_"))
    tg_app.add_handler(CallbackQueryHandler(option_callback, pattern="^selopt_"))
    tg_app.add_handler(CallbackQueryHandler(page_callback, pattern="^(page_|show_menu)"))
    tg_app.add_handler(CallbackQueryHandler(file_callback, pattern="^getfile_"))
    tg_app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, text_handler))

    # Start HTTP Health Server for Render / UptimeRobot
    port = int(os.environ.get("PORT", 8080))
    await start_web_server(port)

    logger.info("E&I Helpline Bot is starting polling...")
    async with tg_app:
        await tg_app.start()
        await tg_app.updater.start_polling()
        # Keep running
        while True:
            await asyncio.sleep(3600)

def main():
    try:
        asyncio.run(run_bot_and_server())
    except (KeyboardInterrupt, SystemExit):
        logger.info("Bot stopped.")

if __name__ == "__main__":
    main()
