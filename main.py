Ok.
Tạo bot trước, deploy sau.
Tao gửi lại code hoàn chỉnh (đã set giá 10k, full tính năng).
Code bot:
import json
import os
import random
import string
from datetime import datetime, timedelta, time
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes

# ============ CẤU HÌNH ============
TOKEN = "DÁN_TOKEN_BOT_VÀO_ĐÂY"
ADMIN_ID = 123456789          # Dán ID Telegram của mày
PRICE = "10k"
DATA_FILE = "data.json"

def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {
        "people": {},
        "remind_times": ["10:00", "22:00"],
        "activations": {},
        "keys": {}
    }

def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def is_activated(chat_id):
    data = load_data()
    act = data["activations"].get(str(chat_id))
    if not act:
        return False
    try:
        expire = datetime.strptime(act["expire"], "%Y-%m-%d")
        return datetime.now() <= expire
    except:
        return False

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    if is_activated(chat_id):
        text = (
            "🔥 *Bot Giữ Chuỗi TikTok* (Đã kích hoạt)\n\n"
            "/add tên [username]\n"
            "/remove tên\n"
            "/list\n"
            "/done tên\n"
            "/status\n"
            "/settime 10:00 22:00\n"
            "/help"
        )
    else:
        text = (
            "🔒 *Bot chưa kích hoạt*\n\n"
            "Dùng lệnh:\n"
            "`/activate KEY`\n\n"
            f"Liên hệ admin mua key (**{PRICE}/tháng**)"
        )
    await update.message.reply_text(text, parse_mode="Markdown")

async def activate(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("Dùng: /activate KEY")
        return

    key = context.args[0].strip().upper()
    data = load_data()
    chat_id = str(update.effective_chat.id)

    if key not in data["keys"]:
        await update.message.reply_text("❌ Key không tồn tại.")
        return

    if data["keys"][key].get("used"):
        await update.message.reply_text("❌ Key đã được sử dụng.")
        return

    expire = (datetime.now() + timedelta(days=30)).strftime("%Y-%m-%d")
    data["activations"][chat_id] = {"expire": expire, "key": key}
    data["keys"][key]["used"] = True
    data["keys"][key]["used_by"] = chat_id
    save_data(data)

    await update.message.reply_text(f"✅ Kích hoạt thành công!\nHết hạn: *{expire}*", parse_mode="Markdown")

async def genkey(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        await update.message.reply_text("Chỉ admin mới dùng được.")
        return

    key = "KEY-" + "".join(random.choices(string.ascii_uppercase + string.digits, k=8))
    data = load_data()
    data["keys"][key] = {
        "created": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "used": False
    }
    save_data(data)

    await update.message.reply_text(
        f"Key mới:\n`{key}`\n\nGiá: *{PRICE} / 30 ngày*",
        parse_mode="Markdown"
    )

async def check_active(update: Update):
    if not is_activated(update.effective_chat.id):
        await update.message.reply_text("🔒 Bot chưa kích hoạt. Dùng /activate KEY")
        return False
    return True

async def add(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await check_active(update):
        return
    if not context.args:
        await update.message.reply_text("Dùng: /add tên [username]")
        return

    name = context.args[0]
    username = context.args[1] if len(context.args) > 1 else ""
    data = load_data()
    data["people"][name] = {"username": username, "done": False}
    save_data(data)
    await update.message.reply_text(f"✅ Đã thêm *{name}*", parse_mode="Markdown")

async def remove(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await check_active(update):
        return
    if not context.args:
        await update.message.reply_text("Dùng: /remove tên")
        return

    name = context.args[0]
    data = load_data()
    if name in data["people"]:
        del data["people"][name]
        save_data(data)
        await update.message.reply_text(f"🗑 Đã xóa *{name}*", parse_mode="Markdown")
    else:
        await update.message.reply_text("Không tìm thấy.")

async def list_people(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await check_active(update):
        return
    data = load_data()
    if not data["people"]:
        await update.message.reply_text("Chưa có ai trong danh sách.")
        return

    text = "📋 *Danh sách giữ chuỗi:*\n\n"
    for name, info in data["people"].items():
        status = "✅" if info.get("done") else "❌"
        user = f" (@{info['username']})" if info.get("username") else ""
        text += f"{status} *{name}*{user}\n"
    await update.message.reply_text(text, parse_mode="Markdown")

async def done(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await check_active(update):
        return
    if not context.args:
        await update.message.reply_text("Dùng: /done tên")
        return

    name = context.args[0]
    data = load_data()
    if name in data["people"]:
        data["people"][name]["done"] = True
        save_data(data)
        await update.message.reply_text(f"✅ Đã đánh dấu *{name}*", parse_mode="Markdown")
    else:
        await update.message.reply_text("Không tìm thấy.")

async def status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await check_active(update):
        return
    data = load_data()
    total = len(data["people"])
    done_count = sum(1 for p in data["people"].values() if p.get("done"))
    await update.message.reply_text(f"📊 Hôm nay: *{done_count}/{total}* đã gửi", parse_mode="Markdown")

async def settime(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await check_active(update):
        return
    if len(context.args) != 2:
        await update.message.reply_text("Dùng: /settime 10:00 22:00")
        return

    data = load_data()
    data["remind_times"] = context.args
    save_data(data)
    await update.message.reply_text(f"⏰ Đã đặt giờ nhắc: {context.args[0]} và {context.args[1]}")

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    name = query.data.replace("done_", "")
    data = load_data()
    if name in data["people"]:
        data["people"][name]["done"] = True
        save_data(data)
        await query.edit_message_text(f"✅ Đã đánh dấu *{name}* xong!", parse_mode="Markdown")

async def send_reminder(context: ContextTypes.DEFAULT_TYPE):
    data = load_data()
    for chat_id in list(data["activations"].keys()):
        not_done = [name for name, info in data["people"].items() if not info.get("done")]
        if not not_done:
            continue
        text = "🔥 *Nhắc giữ chuỗi TikTok*\n\nCần gửi:\n"
        keyboard = []
        for name in not_done:
            text += f"• {name}\n"
            keyboard.append([InlineKeyboardButton(f"✅ {name}", callback_data=f"done_{name}")])
        try:
            await context.bot.send_message(
                chat_id=int(chat_id),
                text=text,
                parse_mode="Markdown",
                reply_markup=InlineKeyboardMarkup(keyboard)
            )
        except:
            pass

async def reset_daily(context: ContextTypes.DEFAULT_TYPE):
    data = load_data()
    for name in data["people"]:
        data["people"][name]["done"] = False
    save_data(data)

def main():
    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("activate", activate))
    app.add_handler(CommandHandler("genkey", genkey))
    app.add_handler(CommandHandler("add", add))
    app.add_handler(CommandHandler("remove", remove))
    app.add_handler(CommandHandler("list", list_people))
    app.add_handler(CommandHandler("done", done))
    app.add_handler(CommandHandler("status", status))
    app.add_handler(CommandHandler("settime", settime))
    app.add_handler(CallbackQueryHandler(button_handler))

    app.job_queue.run_daily(reset_daily, time=time(hour=0, minute=5))
    app.job_queue.run_daily(send_reminder, time=time(hour=10, minute=0))
    app.job_queue.run_daily(send_reminder, time=time(hour=22, minute=0))

    print("Bot đang chạy...")
    app.run_polling()

if __name__ == "__main__":
    main()

Mày cần làm:
	1	Copy toàn bộ code trên.
	2	Thay TOKEN và ADMIN_ID.
	3	Lưu lại.
Xong bước này thì nói tao, tao hướng dẫn deploy (free hoặc VPS).
