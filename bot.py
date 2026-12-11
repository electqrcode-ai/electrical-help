"""
E&I Helpline - Telegram Chatbot with Google Drive Integration & 24/7 Cloud Support
Features:
1. 'Hi' / '/start' triggers search menu (Gujarati, Hindi, English profile support).
2. 8 Search Options: SPM, KW, RPM, FR, MT, MAKE, APPLICATION (7 filename segments) + ALL SEARCH FILE (priority search across all 7 segments).
3. Box highlight on select, direct text query input.
4. All files searchable by their respective segments (including '00').
5. Max 2 files per page with 'Next' and 'Prev' buttons.
6. Direct multi-format file download / view (PDF, images, docs, sheets, video).
7. Built-in lightweight HTTP Health Server for Render / Railway + UptimeRobot (24/7 Free).
8. Google Drive API + Local fallback support.
"""

import os
import io
import json
import logging
import asyncio
import hmac
import re
import hashlib
from typing import Dict, List, Any
from aiohttp import web

from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload
from google.oauth2 import service_account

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
# HTTPX logs full request URLs at INFO, and Telegram Bot API URLs contain the bot token.
# Keep routine request URLs out of Render logs while preserving warnings and errors.
logging.getLogger("httpx").setLevel(logging.WARNING)
logger = logging.getLogger(__name__)

# Paths & Settings
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROFILES_FILE = os.path.join(BASE_DIR, "user_profiles.json")
SECURITY_FILE = os.environ.get("SECURITY_FILE") or os.path.join(BASE_DIR, "security_state.json")
CONFIG_FILE = os.path.join(BASE_DIR, "config.json")
STORAGE_DIR = os.path.join(BASE_DIR, "storage_files")
PAGE_SIZE = 2

NUM_FILENAME_SEGMENTS = 7

# 8 Search Options (1-7 map to filename segments; 8 searches all segments in priority order)
SEARCH_OPTIONS = [
    {"idx": 0, "key": "SPM / SR. NO.", "name_gu": "1️⃣ 1. SPM / SR. NO.", "name_hi": "1️⃣ 1. SPM / SR. NO.", "name_en": "1️⃣ 1. SPM / SR. NO."},
    {"idx": 1, "key": "KW", "name_gu": "2️⃣ 2. KW", "name_hi": "2️⃣ 2. KW", "name_en": "2️⃣ 2. KW"},
    {"idx": 2, "key": "RPM", "name_gu": "3️⃣ 3. RPM", "name_hi": "3️⃣ 3. RPM", "name_en": "3️⃣ 3. RPM"},
    {"idx": 3, "key": "FRAME SIZE", "name_gu": "4️⃣ 4. FRAME SIZE", "name_hi": "4️⃣ 4. FRAME SIZE", "name_en": "4️⃣ 4. FRAME SIZE"},
    {"idx": 4, "key": "MOUNTING", "name_gu": "5️⃣ 5. MOUNTING", "name_hi": "5️⃣ 5. MOUNTING", "name_en": "5️⃣ 5. MOUNTING"},
    {"idx": 5, "key": "MAKE", "name_gu": "6️⃣ 6. MAKE", "name_hi": "6️⃣ 6. MAKE", "name_en": "6️⃣ 6. MAKE"},
    {"idx": 6, "key": "APPLICATION", "name_gu": "7️⃣ 7. APPLICATION", "name_hi": "7️⃣ 7. APPLICATION", "name_en": "7️⃣ 7. APPLICATION"},
    {"idx": 7, "key": "ALL SEARCH FILE", "name_gu": "8️⃣ 8. ALL SEARCH FILE", "name_hi": "8️⃣ 8. ALL SEARCH FILE", "name_en": "8️⃣ 8. ALL SEARCH FILE"},
]

MESSAGES = {
    "gu": {
        "welcome": "🙏 *E&I Helpline માં આપનું સ્વાગત છે!*\n\nકૃપા કરીને તમારી પસંદગીની ભાષા પસંદ કરો:",
        "menu_title": "✨ *Welcome to E&I Helpline*\nSearch any motor details:",
        "files_found": "📄 *પરિણામો:* ({from_idx} થી {to_idx} / કુલ {total}) - મહત્તમ ૨ ફાઇલો:",
        "no_match": "Not available file",
        "next_btn": "Next ➡️",
        "prev_btn": "⬅️ Prev",
        "menu_btn": "🔄 અન્ય સર્ચ ઓપ્શન",
    },
    "hi": {
        "welcome": "🙏 *E&I Helpline में आपका स्वागत है!*\n\nकृपया अपनी पसंदीदा भाषा चुनें:",
        "menu_title": "✨ *Welcome to E&I Helpline*\nSearch any motor details:",
        "files_found": "📄 *परिणाम:* ({from_idx} से {to_idx} / कुल {total}) - अधिकतम २ फाइलें:",
        "no_match": "Not available file",
        "next_btn": "Next ➡️",
        "prev_btn": "⬅️ Prev",
        "menu_btn": "🔄 अन्य सर्च विकल्प",
    },
    "en": {
        "welcome": "🙏 *Welcome to E&I Helpline!*\n\nPlease select your preferred language:",
        "menu_title": "✨ *Welcome to E&I Helpline*\nSearch any motor details:",
        "files_found": "📄 *Matched Results:* ({from_idx} to {to_idx} of {total}) - Max 2 files:",
        "no_match": "Not available file",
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
    segs = [parts[i] if i < len(parts) else "" for i in range(max(NUM_FILENAME_SEGMENTS, len(parts)))]
    # All files with valid names are searchable by their respective segments
    return {"raw": fn, "base": base, "segments": segs, "is_unavailable": False}

def get_drive_service():
    api_key = os.environ.get("GOOGLE_DRIVE_API_KEY")
    if api_key:
        try:
            return build("drive", "v3", developerKey=api_key)
        except Exception as e:
            logger.error(f"Error building Drive service with API key: {e}")

    # Check for service account file if present
    sa_path = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS", os.path.join(BASE_DIR, "credentials.json"))
    if os.path.exists(sa_path):
        try:
            creds = service_account.Credentials.from_service_account_file(
                sa_path, scopes=["https://www.googleapis.com/auth/drive.readonly"]
            )
            return build("drive", "v3", credentials=creds)
        except Exception as e:
            logger.error(f"Error building Drive service with SA: {e}")
    return None

def get_drive_folder_id() -> str:
    return os.environ.get("GOOGLE_DRIVE_FOLDER_ID", "")

DRIVE_CACHE = {"files": []}

def fetch_drive_files(strict: bool = False) -> List[Dict[str, Any]]:
    """Fetch live file list from Google Drive on every search (zero cache delay)."""
    folder_id = get_drive_folder_id()
    if not folder_id:
        if strict:
            raise RuntimeError("Google Drive folder is not configured")
        return []

    service = get_drive_service()
    if not service:
        if strict:
            raise RuntimeError("Google Drive credentials are not configured")
        return []

    try:
        q = f"'{folder_id}' in parents and trashed = false"
        drive_items = []
        page_token = None
        while True:
            res = service.files().list(
                q=q,
                pageSize=1000,
                pageToken=page_token,
                fields="nextPageToken, files(id, name, webViewLink, size)"
            ).execute()
            drive_items.extend(res.get("files", []))
            page_token = res.get("nextPageToken")
            if not page_token:
                break

        parsed_files = []
        SUPPORTED_EXTENSIONS = {".pdf", ".png", ".jpg", ".jpeg", ".doc", ".docx", ".xlsx", ".xls", ".txt", ".mp4"}
        for item in drive_items:
            fn = item["name"]
            ext = os.path.splitext(fn.lower())[1]
            if ext not in SUPPORTED_EXTENSIONS:
                continue
            p = parse_filename(fn)
            p["drive_id"] = item["id"]
            p["web_link"] = item.get("webViewLink", "")
            p["is_drive"] = True
            parsed_files.append(p)
        DRIVE_CACHE["files"] = parsed_files
        logger.info(f"Successfully fetched {len(parsed_files)} live files from Google Drive.")
        return parsed_files
    except Exception as e:
        logger.error("Google Drive file listing failed (%s)", type(e).__name__)
        if strict:
            raise RuntimeError("Google Drive file listing failed") from e
        return DRIVE_CACHE["files"]

def get_all_available_files() -> List[Dict[str, Any]]:
    # 1. Google Drive files (if available)
    drive_files = fetch_drive_files()
    avail = [f for f in drive_files if not f["is_unavailable"]]
    if avail:
        return avail

    # Production must never present local or sample files as real Drive content.
    if os.environ.get("RENDER", "").lower() == "true":
        return []

    # 2. Local files list
    if not os.path.exists(STORAGE_DIR):
        os.makedirs(STORAGE_DIR, exist_ok=True)
    SUPPORTED_EXTENSIONS = {".pdf", ".png", ".jpg", ".jpeg", ".doc", ".docx", ".xlsx", ".xls", ".txt", ".mp4"}
    all_files = [f for f in os.listdir(STORAGE_DIR) if os.path.splitext(f.lower())[1] in SUPPORTED_EXTENSIONS]
    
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
def _password_record(password: str) -> Dict[str, str]:
    salt = os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 240000)
    return {"salt": salt.hex(), "hash": digest.hex()}

def _check_record(password: str, record: Dict[str, str]) -> bool:
    try:
        digest = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(record["salt"]), 240000).hex()
        return hmac.compare_digest(digest, record["hash"])
    except (KeyError, ValueError, TypeError):
        return False

def _security_state() -> Dict[str, Any]:
    try:
        with open(SECURITY_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        initial = os.environ.get("APP_PASSWORD", "")
        state = {"password": _password_record(initial) if initial else None, "recovery": []}
        if state["password"]:
            _save_security_state(state)
        return state

def _save_security_state(state: Dict[str, Any]):
    temp_path = SECURITY_FILE + ".tmp"
    with open(temp_path, "w", encoding="utf-8") as f:
        json.dump(state, f)
    os.replace(temp_path, SECURITY_FILE)

def _current_password_ok(password: str) -> bool:
    record = _security_state().get("password")
    return bool(record and _check_record(password, record))

def _password_version() -> str:
    record = _security_state().get("password") or {}
    return f"{record.get('salt', '')}:{record.get('hash', '')}"

def _logout_all_telegram_users(application):
    for user_data in application.user_data.values():
        user_data["password_ok"] = False
        user_data.pop("password_version", None)
        user_data["security_flow"] = "login"
        for key in ("selected_opt", "search_results", "page"):
            user_data.pop(key, None)

def _admin_ids() -> set:
    return {value.strip() for value in os.environ.get("TELEGRAM_ADMIN_IDS", "").split(",") if value.strip().isdigit()}

def _is_admin(user_id: int) -> bool:
    return str(user_id) in _admin_ids()

async def require_telegram_password(update: Update, context: ContextTypes.DEFAULT_TYPE) -> bool:
    current_version = _password_version()
    if context.user_data.get("password_ok") and hmac.compare_digest(
        context.user_data.get("password_version", ""), current_version
    ):
        return True
    context.user_data["password_ok"] = False
    context.user_data["security_flow"] = "login"
    if update.callback_query:
        await update.callback_query.answer("Please sign in again", show_alert=True)
    if update.effective_message:
        await update.effective_message.reply_text("Please enter the helpline password to continue. Use /forgotpassword if you are an admin and forgot it.")
    return False

async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id if update.effective_user else 0
    if not await require_telegram_password(update, context):
        return
    lang = get_user_lang(user_id) or "en"
    await show_menu(update, context, lang)

async def language_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    if not await require_telegram_password(update, context):
        return
    data = query.data
    lang = data.replace("lang_", "")
    if lang not in MESSAGES:
        await query.answer("Invalid selection", show_alert=True)
        return
    user_id = query.from_user.id
    set_user_lang(user_id, lang)
    
    await query.answer(f"Language: {lang.upper()}")
    await show_menu_edit(query, context, lang)

def _visual_width(text: str) -> float:
    """Estimate proportional UI width of a Telegram button label (calibrated for Android Roboto Bold)."""
    cleaned = text
    for d in "0123456789":
        cleaned = cleaned.replace(f"{d}\ufe0f\u20e3", "E").replace(f"{d}\u20e3", "E")
    width = 0.0
    for ch in cleaned:
        if ch == "E" or ch == "✅":
            width += 1.45
        elif ch == "\u2800":
            width += 0.92
        elif ch in "MW":
            width += 1.15
        elif ch in "OGUNPACD":
            width += 0.90
        elif ch in "IJL":
            width += 0.36
        elif ch in ". ":
            width += 0.30
        elif ch == "/":
            width += 0.42
        elif ch.isdigit():
            width += 0.58
        else:
            width += 0.78
    return width

def _left_align_button_text(label: str, target_width: float) -> str:
    """Pad shorter Telegram inline button labels based on visual width so all rows align vertically."""
    diff = max(0.0, target_width - _visual_width(label))
    braille_count = int(diff / 0.92)
    rem = diff - (braille_count * 0.92)
    en_count = int(rem / 0.45)
    pad = ("\u2800" * braille_count) + ("\u2002" * en_count)
    # Append ZWNJ if trailing space exists so Telegram won't trim trailing whitespace
    if en_count > 0:
        pad += "\u200c"
    return label + pad

def _build_search_keyboard(lang: str, selected_idx: int = None) -> InlineKeyboardMarkup:
    base_labels = [(opt["idx"], opt.get(f"name_{lang}", opt["name_gu"])) for opt in SEARCH_OPTIONS]
    # Align unselected items tightly to the widest label (8. ALL SEARCH FILE)
    target_width = max(_visual_width(lbl) for _, lbl in base_labels) + 1.22
    keyboard = []
    for idx, base_name in base_labels:
        lbl = f"✅ {base_name}" if idx == selected_idx else f"\u2800 {base_name}"
        keyboard.append([InlineKeyboardButton(_left_align_button_text(lbl, target_width), callback_data=f"selopt_{idx}")])
    return InlineKeyboardMarkup(keyboard)

async def show_menu_edit(query, context: ContextTypes.DEFAULT_TYPE, lang: str):
    context.user_data["selected_opt"] = None
    context.user_data["search_results"] = []
    context.user_data["page"] = 0

    t = MESSAGES[lang]
    reply_markup = _build_search_keyboard(lang)
    await query.edit_message_text(t["menu_title"], reply_markup=reply_markup, parse_mode="Markdown")

async def show_menu(update: Update, context: ContextTypes.DEFAULT_TYPE, lang: str):
    context.user_data["selected_opt"] = None
    context.user_data["search_results"] = []
    context.user_data["page"] = 0

    t = MESSAGES[lang]
    reply_markup = _build_search_keyboard(lang)
    if update.callback_query:
        await update.callback_query.message.reply_text(t["menu_title"], reply_markup=reply_markup, parse_mode="Markdown")
    elif update.message:
        await update.message.reply_text(t["menu_title"], reply_markup=reply_markup, parse_mode="Markdown")

async def option_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    if not await require_telegram_password(update, context):
        return
    try:
        opt_idx = int(query.data.removeprefix("selopt_"))
    except (TypeError, ValueError):
        await query.answer("Invalid selection", show_alert=True)
        return
    if not 0 <= opt_idx < len(SEARCH_OPTIONS):
        await query.answer("Invalid selection", show_alert=True)
        return
    user_id = query.from_user.id
    lang = get_user_lang(user_id) or "en"

    context.user_data["selected_opt"] = opt_idx
    await query.answer()

    # Visually mark the selected button with ✅ in Telegram
    reply_markup = _build_search_keyboard(lang, selected_idx=opt_idx)
    await query.edit_message_text(
        MESSAGES[lang]["menu_title"],
        reply_markup=reply_markup,
        parse_mode="Markdown"
    )

def _priority_search(avail_files: List[Dict[str, Any]], clean_text: str) -> List[Dict[str, Any]]:
    """Search across all filename segments in priority order (SPM -> APPLICATION -> extra segments -> full base name)."""
    ranked = []
    for f in avail_files:
        segs = f["segments"]
        match_idx = next(
            (i for i, seg in enumerate(segs) if clean_text in seg.upper()),
            None,
        )
        if match_idx is None and clean_text in f["base"].upper():
            match_idx = len(segs)
        if match_idx is not None:
            ranked.append((match_idx, f))
    ranked.sort(key=lambda item: item[0])
    return [item[1] for item in ranked]

async def text_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text.strip()
    user_id = update.message.from_user.id
    lang = get_user_lang(user_id)
    t = MESSAGES[lang]
    lower_text = text.lower()

    if lower_text == "/forgotpassword":
        if not _is_admin(user_id):
            await update.message.reply_text("This recovery command is available to configured admins only.")
            return
        questions = _security_state().get("recovery", [])
        if len(questions) != 2:
            await update.message.reply_text("Recovery is not configured. Ask a signed-in admin to use /setuprecovery.")
            return
        context.user_data.clear()
        context.user_data["security_flow"] = "recover_1"
        await update.message.reply_text(f"Recovery question 1/2: {questions[0]['question']}")
        return

    if lower_text == "/changepassword":
        if not _is_admin(user_id):
            await update.message.reply_text("This command is available to configured admins only.")
            return
        if not context.user_data.get("password_ok"):
            context.user_data["security_flow"] = "change_old"
            await update.message.reply_text("Enter the current password.")
        else:
            context.user_data["security_flow"] = "change_new"
            await update.message.reply_text("Enter the new password (at least 10 characters).")
        return

    if lower_text == "/setuprecovery":
        if not _is_admin(user_id):
            await update.message.reply_text("This command is available to configured admins only.")
            return
        if not context.user_data.get("password_ok"):
            context.user_data["security_flow"] = "setup_old"
            await update.message.reply_text("Enter the current password to configure recovery.")
        else:
            context.user_data["security_flow"] = "setup_q1"
            await update.message.reply_text("Send your first recovery question, then its answer when prompted.")
        return

    flow = context.user_data.get("security_flow")
    if flow in {"login", "change_old", "change_new", "setup_old", "setup_q1", "setup_a1", "setup_q2", "setup_a2", "recover_1", "recover_2", "recover_new"}:
        if flow in {"login", "change_old", "setup_old"}:
            if not _current_password_ok(text):
                context.user_data["security_flow"] = "login"
                await update.message.reply_text("Incorrect password. Please try again.")
                return
            if flow == "login":
                context.user_data["password_ok"] = True
                context.user_data["password_version"] = _password_version()
                context.user_data.pop("security_flow", None)
                await update.message.reply_text("Password accepted.")
                await show_menu(update, context, lang)
            elif flow == "change_old":
                context.user_data["security_flow"] = "change_new"
                await update.message.reply_text("Enter the new password (at least 10 characters).")
            else:
                context.user_data["security_flow"] = "setup_q1"
                await update.message.reply_text("Send your first recovery question.")
            return
        if flow in {"change_new", "recover_new"}:
            if len(text) < 10:
                await update.message.reply_text("Use at least 10 characters. Try another password.")
                return
            state = _security_state()
            state["password"] = _password_record(text)
            _save_security_state(state)
            _logout_all_telegram_users(context.application)
            context.user_data.pop("security_flow", None)
            await update.message.reply_text("Password updated. All website and Telegram sessions have been signed out. Send /start and enter the new password to continue.")
            return
        state = _security_state()
        recovery = state.setdefault("recovery", [])
        if flow == "setup_q1":
            context.user_data["recovery_q1"] = text[:200]; context.user_data["security_flow"] = "setup_a1"; await update.message.reply_text("Answer for question 1:"); return
        if flow == "setup_a1":
            context.user_data["recovery_a1"] = _password_record(text.strip().casefold()); context.user_data["security_flow"] = "setup_q2"; await update.message.reply_text("Send your second recovery question."); return
        if flow == "setup_q2":
            context.user_data["recovery_q2"] = text[:200]; context.user_data["security_flow"] = "setup_a2"; await update.message.reply_text("Answer for question 2:"); return
        if flow == "setup_a2":
            state["recovery"] = [{"question": context.user_data.pop("recovery_q1"), "answer": context.user_data.pop("recovery_a1")}, {"question": context.user_data.pop("recovery_q2"), "answer": _password_record(text.strip().casefold())}]
            _save_security_state(state); context.user_data.pop("security_flow", None); await update.message.reply_text("Recovery questions saved."); return
        if flow in {"recover_1", "recover_2"}:
            index = 0 if flow == "recover_1" else 1
            if not _check_record(text.strip().casefold(), recovery[index]["answer"]):
                context.user_data.pop("security_flow", None); await update.message.reply_text("Recovery answer did not match. Start again with /forgotpassword."); return
            if index == 0:
                context.user_data["security_flow"] = "recover_2"; await update.message.reply_text(f"Recovery question 2/2: {recovery[1]['question']}")
            else:
                context.user_data["security_flow"] = "recover_new"; await update.message.reply_text("Answers accepted. Enter the new password (at least 10 characters).")
            return

    if not await require_telegram_password(update, context):
        return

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

    if opt_idx is not None and opt_idx < NUM_FILENAME_SEGMENTS:
        matches = [
            f for f in avail_files
            if clean_text in (f["segments"][opt_idx] if opt_idx < len(f["segments"]) else "").upper()
        ]
    else:
        matches = _priority_search(avail_files, clean_text)

    if not matches:
        keyboard = [[InlineKeyboardButton(t["menu_btn"], callback_data="show_menu")]]
        await update.message.reply_text(
            "Not available file",
            reply_markup=InlineKeyboardMarkup(keyboard),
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
    if not await require_telegram_password(update, context):
        return
    data = query.data
    user_id = query.from_user.id
    lang = get_user_lang(user_id)

    if data == "page_prev":
        context.user_data["page"] = max(0, context.user_data.get("page", 0) - 1)
    elif data == "page_next":
        max_page = max(0, (len(context.user_data.get("search_results", [])) - 1) // PAGE_SIZE)
        context.user_data["page"] = min(max_page, context.user_data.get("page", 0) + 1)
    elif data == "show_menu":
        await query.answer()
        await show_menu(update, context, lang)
        return
    else:
        await query.answer("Invalid selection", show_alert=True)
        return

    await query.answer()
    await send_paginated_results(query.message, context, lang)

def _get_file_icon(filename: str) -> str:
    ext = os.path.splitext(filename.lower())[1]
    icons = {
        ".pdf": "📄", ".png": "🖼️", ".jpg": "🖼️", ".jpeg": "🖼️",
        ".doc": "📝", ".docx": "📝", ".xlsx": "📊", ".xls": "📊",
        ".txt": "📃", ".mp4": "🎬",
    }
    return icons.get(ext, "📁")

async def file_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    if not await require_telegram_password(update, context):
        return
    filename = query.data.removeprefix("getfile_")
    allowed_names = {f.get("raw") for f in context.user_data.get("search_results", [])}
    if not filename or filename not in allowed_names or os.path.basename(filename) != filename:
        await query.answer("Invalid file selection", show_alert=True)
        return
    await query.answer()
    storage_root = os.path.realpath(STORAGE_DIR)
    filepath = os.path.realpath(os.path.join(storage_root, filename))
    if os.path.commonpath([storage_root, filepath]) != storage_root:
        await query.message.reply_text("Not available file")
        return
    icon = _get_file_icon(filename)

    if os.path.exists(filepath):
        with open(filepath, "rb") as doc:
            await query.message.reply_document(document=doc, filename=filename)
        return

    # Check if file exists in Google Drive
    all_files = get_all_available_files()
    matched = next((f for f in all_files if f["raw"] == filename), None)
    if matched and matched.get("is_drive") and matched.get("drive_id"):
        service = get_drive_service()
        if service:
            try:
                progress_msg = await query.message.reply_text(f"⏳ Downloading '{filename}'...")
                request = service.files().get_media(fileId=matched["drive_id"])
                fh = io.BytesIO()
                downloader = MediaIoBaseDownload(fh, request)
                done = False
                while not done:
                    status, done = downloader.next_chunk()
                fh.seek(0)
                await query.message.reply_document(
                    document=fh,
                    filename=filename
                )
                await progress_msg.delete()
                return
            except Exception as e:
                logger.error(f"Google Drive download failed: {e}")
                if matched.get("web_link"):
                    await query.message.reply_text(f"{icon} *{filename}*\n\n🔗 [Click here to download]({matched['web_link']})", parse_mode="Markdown")
                    return

    await query.message.reply_text("Not available file")

# Built-in Lightweight Healthcheck Web Server (Keeps Cloud Hosting Alive 24/7)
async def health_check(request):
    return web.json_response({
        "status": "online",
        "service": "E&I Helpline Enterprise Telegram Bot",
        "version": "2.0",
        "uptime": "active"
    })

async def browser_home(request):
    if not _valid_site_cookie(request):
        return web.Response(text=_login_page(), content_type="text/html", headers={"Cache-Control": "no-store"})
    return web.FileResponse(
        os.path.join(BASE_DIR, "index.html"),
        headers={"Cache-Control": "no-cache"},
    )

async def browser_drive_files(request):
    if not _valid_site_cookie(request):
        raise web.HTTPUnauthorized()
    try:
        drive_files = await asyncio.to_thread(fetch_drive_files, True)
    except Exception as e:
        logger.warning("Browser Drive list unavailable (%s)", type(e).__name__)
        return web.json_response(
            {"error": "Drive file list is temporarily unavailable", "files": [], "source": "error"},
            status=503,
            headers={"Cache-Control": "no-store"},
        )

    files = []
    for item in drive_files:
        link = item.get("web_link") or (
            f"https://drive.google.com/uc?id={item['drive_id']}&export=download"
            if item.get("drive_id") else ""
        )
        files.append({"name": item["raw"], "webLink": link})

    return web.json_response(
        {"files": files, "source": "drive"},
        headers={"Cache-Control": "no-store"},
    )

def _site_cookie_signature(issued: str, record: Dict[str, str]) -> str:
    key = hashlib.sha256((record.get("salt", "") + record.get("hash", "")).encode()).digest()
    return hmac.new(key, issued.encode(), hashlib.sha256).hexdigest()

def _valid_site_cookie(request) -> bool:
    record = _security_state().get("password")
    if not record:
        return False
    try:
        issued, signature = request.cookies.get("site_access", "").split(".", 1)
        timestamp = int(issued)
        return 0 <= timestamp and abs(int(__import__("time").time()) - timestamp) <= 43200 and hmac.compare_digest(signature, _site_cookie_signature(issued, record))
    except (ValueError, TypeError):
        return False

def _login_page():
    return """<!doctype html><html><head><meta name='viewport' content='width=device-width,initial-scale=1'><title>E&I Helpline Login</title><style>body{margin:0;min-height:100vh;display:grid;place-items:center;background:#0f172a;color:#e2e8f0;font:16px Arial}.box{width:min(360px,calc(100% - 48px));padding:28px;border:1px solid #334155;border-radius:18px;background:#172033;box-shadow:0 20px 60px #0008}h1{font-size:22px}input,button{box-sizing:border-box;width:100%;padding:13px;border-radius:10px;margin-top:12px}input{background:#0f172a;color:white;border:1px solid #475569}button{background:#0ea5e9;color:#00111a;border:0;font-weight:bold;cursor:pointer}#error{color:#fca5a5;min-height:20px}</style></head><body><form class='box' method='post' action='/api/login'><h1>🔒 E&amp;I Helpline</h1><p>Enter the shared password to continue.</p><input name='password' type='password' autocomplete='current-password' required autofocus><button>Unlock</button><p id='error'></p></form></body></html>"""

async def browser_login(request):
    data = await request.post()
    password = data.get("password", "")
    record = _security_state().get("password")
    if not record:
        return web.Response(text="Website password is not configured. Set APP_PASSWORD in the service environment.", status=503)
    if not _check_record(password, record):
        return web.Response(text=_login_page().replace("<p id='error'></p>", "<p id='error'>Incorrect password</p>"), status=401, content_type="text/html", headers={"Cache-Control": "no-store"})
    issued = str(int(__import__("time").time()))
    response = web.HTTPSeeOther(location="/")
    response.set_cookie("site_access", issued + "." + _site_cookie_signature(issued, record),
                        httponly=True, secure=request.secure or bool(os.environ.get("RENDER")), samesite="Strict", max_age=43200, path="/")
    return response

async def telegram_webhook(request):
    expected_secret = request.app["telegram_webhook_secret"]
    received_secret = request.headers.get("X-Telegram-Bot-Api-Secret-Token", "")
    if not hmac.compare_digest(received_secret, expected_secret):
        raise web.HTTPUnauthorized()

    try:
        payload = await request.json()
        update = Update.de_json(payload, request.app["telegram_app"].bot)
    except (ValueError, TypeError):
        raise web.HTTPBadRequest(text="Invalid Telegram update")

    await request.app["telegram_app"].update_queue.put(update)
    return web.Response(text="ok")

async def start_web_server(port: int, telegram_app=None, webhook_secret=None):
    app = web.Application()
    if telegram_app and webhook_secret:
        app["telegram_app"] = telegram_app
        app["telegram_webhook_secret"] = webhook_secret
        app.router.add_post("/telegram/webhook", telegram_webhook)
    app.router.add_get("/", browser_home)
    app.router.add_get("/index.html", browser_home)
    app.router.add_get("/api/files", browser_drive_files)
    app.router.add_post("/api/login", browser_login)
    app.router.add_get("/health", health_check)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()
    logger.info(f"Health server running on port {port}")

async def run_bot_and_server():
    # Secrets must be provided through the deployment environment.
    token = os.environ.get("TELEGRAM_BOT_TOKEN")
    webhook_secret = os.environ.get("TELEGRAM_WEBHOOK_SECRET", "")
    external_url = os.environ.get("TELEGRAM_WEBHOOK_URL") or os.environ.get("RENDER_EXTERNAL_URL", "")
    webhook_url = f"{external_url.rstrip('/')}/telegram/webhook" if external_url else ""
    port = int(os.environ.get("PORT", 8080))

    if not token or token == "YOUR_TELEGRAM_BOT_TOKEN_HERE":
        logger.error("TELEGRAM_BOT_TOKEN is missing; configure it as an environment variable.")
        await start_web_server(port)
        while True:
            await asyncio.sleep(3600)
        return

    if (not re.fullmatch(r"[A-Za-z0-9_-]{1,256}", webhook_secret)
            or not webhook_url.startswith("https://")):
        logger.error("Telegram webhook configuration is incomplete or invalid; check webhook secret and HTTPS URL.")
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
    tg_app.add_handler(MessageHandler(filters.TEXT, text_handler))

    logger.info("E&I Helpline Bot is starting webhook mode...")
    async with tg_app:
        await tg_app.start()
        await start_web_server(port, tg_app, webhook_secret)
        await tg_app.bot.set_webhook(
            url=webhook_url,
            secret_token=webhook_secret,
            allowed_updates=["message", "callback_query"],
        )
        while True:
            await asyncio.sleep(3600)

def main():
    try:
        asyncio.run(run_bot_and_server())
    except (KeyboardInterrupt, SystemExit):
        logger.info("Bot stopped.")

if __name__ == "__main__":
    main()
