import sqlite3
import time
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
from telegram import Update

# 🔑 এডমিন আইডি ও বট টোকেন
ADMIN_ID = 5991854507
BOT_TOKEN = "8131611007:AAHAXge-ftf-yk22MB6nlwysBK3gyZ1k5as"

# ডাটাবেস কানেকশন
conn = sqlite3.connect("users.db", check_same_thread=False)
c = conn.cursor()
c.execute("CREATE TABLE IF NOT EXISTS users (user_id INTEGER UNIQUE)")
conn.commit()

# /start -> ইউজার সেভ হবে
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    c.execute("INSERT OR IGNORE INTO users (user_id) VALUES (?)", (user_id,))
    conn.commit()
    await update.message.reply_text("✅ ধন্যবাদ! আপনি আমাদের বট শুরু করেছেন 🚀")

# /stop -> ইউজার রিমুভ হবে
async def stop(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    c.execute("DELETE FROM users WHERE user_id=?", (user_id,))
    conn.commit()
    await update.message.reply_text("❌ আপনি আমাদের নোটিফিকেশন থেকে আনসাবস্ক্রাইব করেছেন।")

# /id -> ইউজার নিজের আইডি দেখবে
async def myid(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(f"আপনার আইডি: {update.effective_user.id}")

# /broadcast -> সব ইউজারকে মেসেজ (শুধু এডমিন)
async def broadcast(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        await update.message.reply_text("❌ আপনার অনুমতি নেই।")
        return

    if not context.args:
        await update.message.reply_text("Usage: /broadcast আপনার মেসেজ")
        return

    message = " ".join(context.args)
    c.execute("SELECT user_id FROM users")
    users = c.fetchall()

    await update.message.reply_text(f"📢 ব্রডকাস্ট শুরু! {len(users)} ইউজারের কাছে পাঠানো হবে।")

    sent_count = 0
    for user in users:
        user_id = user[0]
        try:
            await context.bot.send_message(chat_id=user_id, text=message)
            sent_count += 1
            time.sleep(2)
            if sent_count % 25 == 0:
                time.sleep(60)
        except Exception as e:
            print(f"❌ Failed to send message to {user_id}: {e}")

    await update.message.reply_text("✅ ব্রডকাস্ট শেষ!")

# ছবি/ভিডিও ব্রডকাস্ট (শুধু এডমিন)
async def broadcast_media(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        await update.message.reply_text("❌ আপনার অনুমতি নেই।")
        return

    file = None
    caption = update.message.caption if update.message.caption else ""

    if update.message.photo:
        file = update.message.photo[-1].file_id
        file_type = "photo"
    elif update.message.video:
        file = update.message.video.file_id
        file_type = "video"
    else:
        await update.message.reply_text("⚠️ শুধু ছবি বা ভিডিও ব্রডকাস্ট করা যাবে।")
        return

    c.execute("SELECT user_id FROM users")
    users = c.fetchall()
    await update.message.reply_text(f"📤 মিডিয়া ব্রডকাস্ট শুরু! {len(users)} ইউজারের কাছে পাঠানো হবে।")

    sent_count = 0
    for user in users:
        user_id = user[0]
        try:
            if file_type == "photo":
                await context.bot.send_photo(chat_id=user_id, photo=file, caption=caption)
            elif file_type == "video":
                await context.bot.send_video(chat_id=user_id, video=file, caption=caption)
            sent_count += 1
            time.sleep(2)
            if sent_count % 25 == 0:
                time.sleep(60)
        except Exception as e:
            print(f"❌ Failed to send media to {user_id}: {e}")

    await update.message.reply_text("✅ মিডিয়া ব্রডকাস্ট শেষ!")

# /pm USER_ID message -> নির্দিষ্ট ইউজারকে মেসেজ (শুধু এডমিন)
async def pm(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        await update.message.reply_text("❌ আপনার অনুমতি নেই।")
        return

    if len(context.args) < 2:
        await update.message.reply_text("Usage: /pm USER_ID আপনার মেসেজ")
        return

    try:
        user_id = int(context.args[0])
        message = " ".join(context.args[1:])
        await context.bot.send_message(chat_id=user_id, text=message)
        await update.message.reply_text("✅ মেসেজ পাঠানো হয়েছে।")
    except Exception as e:
        await update.message.reply_text(f"❌ পাঠানো যায়নি: {e}")

# /allusers -> সব ইউজারের ID দেখাবে (শুধু এডমিন)
async def all_users(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        await update.message.reply_text("❌ আপনার অনুমতি নেই।")
        return

    c.execute("SELECT user_id FROM users")
    users = c.fetchall()
    if not users:
        await update.message.reply_text("⚠️ কোন ইউজার পাওয়া যায়নি।")
        return

    user_list = "\n".join(str(user[0]) for user in users)
    
    CHUNK_SIZE = 4000
    for i in range(0, len(user_list), CHUNK_SIZE):
        await update.message.reply_text(user_list[i:i+CHUNK_SIZE])

# মেইন ফাংশন
def main():
    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("stop", stop))
    app.add_handler(CommandHandler("id", myid))
    app.add_handler(CommandHandler("broadcast", broadcast))
    app.add_handler(CommandHandler("pm", pm))
    app.add_handler(CommandHandler("allusers", all_users))
    app.add_handler(MessageHandler(filters.PHOTO | filters.VIDEO, broadcast_media))

    app.run_polling()

if __name__ == "__main__":
    main()
