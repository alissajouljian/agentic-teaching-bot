import logging, os, sys
from pathlib import Path
from dotenv import load_dotenv
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.constants import ChatAction, ParseMode
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, ConversationHandler, filters, ContextTypes
from agents.orchestrator import SessionData, State, TeachingAssistantOrchestrator
from tools.email_tool import format_preview, send_email
from tools.slides import parse_bytes

load_dotenv()
logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"))
logger = logging.getLogger(__name__)

(A_DUR, A_AUD, A_LANG, A_EMAIL) = range(4)
orch = TeachingAssistantOrchestrator()

def _sess(ctx):
    if "s" not in ctx.user_data: ctx.user_data["s"] = SessionData()
    return ctx.user_data["s"]

async def start(u, c):
    await u.message.reply_text("Bot started. Upload PDF/PPTX then /plan.")

async def help_cmd(u, c):
    await u.message.reply_text("/plan - Start process\n/status - Check state\n/send - Email draft")

async def status(u, c):
    await u.message.reply_text(_sess(c).status_report())

async def handle_doc(u, c):
    d = u.message.document
    f = await d.get_file()
    b = await f.download_as_bytearray()
    _sess(c).slides = parse_bytes(bytes(b), d.file_name)
    await u.message.reply_text(f"File {d.file_name} ready.")

async def plan_start(u, c):
    if not _sess(c).slides:
        await u.message.reply_text("Upload slides first.")
        return ConversationHandler.END
    kb = [[InlineKeyboardButton("60m", callback_data="d_60"), InlineKeyboardButton("90m", callback_data="d_90")]]
    await u.message.reply_text("Duration?", reply_markup=InlineKeyboardMarkup(kb))
    return A_DUR

async def got_dur(u, c):
    q = u.callback_query
    await q.answer()
    c.user_data["d"] = q.data.split('_')[1]
    kb = [[InlineKeyboardButton("Students", callback_data="a_students")]]
    await q.edit_message_text("Audience?", reply_markup=InlineKeyboardMarkup(kb))
    return A_AUD

async def got_aud(u, c):
    q = u.callback_query
    await q.answer()
    c.user_data["a"] = q.data.split('_')[1]
    await q.edit_message_text("Language?")
    return A_LANG

async def got_lang(u, c):
    c.user_data["l"] = u.message.text
    await u.message.reply_text("Email?")
    return A_EMAIL

async def got_email(u, c):
    s = _sess(c)
    s.duration, s.audience, s.language, s.recipient_email = c.user_data["d"], c.user_data["a"], c.user_data["l"], u.message.text
    await u.message.reply_text("Running pipeline...")
    await orch.run_full_pipeline(s, lambda m: u.message.reply_text(m))
    await u.message.reply_text(orch.build_preview(s), parse_mode=ParseMode.MARKDOWN)
    kb = [[InlineKeyboardButton("Send", callback_data="confirm")]]
    await u.message.reply_text("Confirm send?", reply_markup=InlineKeyboardMarkup(kb))
    return ConversationHandler.END

async def confirm_send(u, c):
    q = u.callback_query
    await q.answer()
    s = _sess(c)
    await send_email(s.recipient_email, s.email_subject, s.email_body)
    await q.edit_message_text("Sent!")

async def error_handler(u, c):
    logger.error("Error:", exc_info=c.error)
    if isinstance(u, Update) and u.effective_message:
        await u.effective_message.reply_text("❌ An error occurred. Check logs.")

def main():
    app = Application.builder().token(os.getenv("TELEGRAM_BOT_TOKEN")).build()
    conv = ConversationHandler(
        entry_points=[CommandHandler("plan", plan_start)],
        states={
            A_DUR: [CallbackQueryHandler(got_dur)],
            A_AUD: [CallbackQueryHandler(got_aud)],
            A_LANG: [MessageHandler(filters.TEXT & ~filters.COMMAND, got_lang)],
            A_EMAIL: [MessageHandler(filters.TEXT & ~filters.COMMAND, got_email)],
        },
        fallbacks=[]
    )
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("status", status))
    app.add_handler(conv)
    app.add_handler(MessageHandler(filters.Document.ALL, handle_doc))
    app.add_handler(CallbackQueryHandler(confirm_send, pattern="^confirm$"))
    app.add_error_handler(error_handler)
    app.run_polling()

if __name__ == "__main__": main()
