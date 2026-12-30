 
from datetime import timedelta, datetime
import pytz
import string
import random
from pyrogram import Client, filters, enums
import html
from pyrogram.types import LinkPreviewOptions, InlineKeyboardMarkup, InlineKeyboardButton
from database.users_chats_db import db
from info import ADMINS, PREMIUM_LOGS, TZ
from utils import get_seconds, temp

REDEEM_CODE = {}

def generate_code(length=10):
    letters_and_digits = string.ascii_letters + string.digits
    return ''.join(random.choice(letters_and_digits) for _ in range(length))

@Client.on_message(filters.command("add_redeem") & filters.user(ADMINS))
async def add_redeem_code(client, message):
    if len(message.command) == 3:
        try:
            time = message.command[1]
            num_codes = int(message.command[2])
        except ValueError:
            await message.reply_text("Please provide a valid number of codes to generate.")
            return

        codes = []
        for _ in range(num_codes):
            code = generate_code()
            REDEEM_CODE[code] = time
            codes.append(code)

        codes_text = "\n".join(f"• <code>/redeem {code}</code>" for code in codes)
        text = (
            f"🎁 <b>Premium Redeem Codes Generated</b>\n\n"
            f"<blockquote>🔢 <b>Total Codes:</b> {num_codes}\n"
            f"⏳ <b>Duration:</b> <code>{time}</code></blockquote>\n"
            f"<b>Codes (tap to copy command):</b>\n{codes_text}\n\n"
            f"<blockquote>📌 <b>How to Redeem:</b>\n"
            f"1. Tap a code above to copy it.\n"
            f"2. Send the copied command directly to me.</blockquote>\n"
            f"<i>🚀 Enjoy your premium access!</i>"
        )
        await message.reply_text(text, reply_markup=keyboard, link_preview_options=LinkPreviewOptions(is_disabled=True))
    else:
        await message.reply_text("<b>📌 Usage:</b>\n\n<blockquote>➤ <code>/add_redeem 1min 1</code>\n➤ <code>/add_redeem 1hour 10</code>\n➤ <code>/add_redeem 1day 5</code></blockquote>\n<code>&lt;duration&gt; &lt;number_of_codes&gt;</code>")


@Client.on_message(filters.command("redeem"))
async def redeem_code(client, message):
    user_id = message.from_user.id
    if len(message.command) == 2:
        redeem_code = message.command[1]

        if redeem_code in REDEEM_CODE:
            try:
                time = REDEEM_CODE[redeem_code]
                user = await client.get_users(user_id)
                try:
                    seconds = await get_seconds(time)
                except Exception:
                    await message.reply_text("❌ Invalid time format in this redeem code. Please contact an admin.")
                    return
                if seconds > 0:
                    data = await db.get_user(user_id)
                    current_expiry = data.get("expiry_time") if data else None
                    now_aware = datetime.now(pytz.utc)

                    if current_expiry:
                        current_expiry = current_expiry.replace(tzinfo=pytz.utc)
                    if current_expiry and current_expiry > now_aware:
                        expiry_str_in_ist = current_expiry.astimezone(TZ).strftime("%d-%m-%Y\n⏱️ Expiry Time: %I:%M:%S %p")
                        await message.reply_text(
                            f"🚫 <b>You Already Have Active Premium!</b>\n\n"
                            f"⏳ <b>Current Premium Expiry:</b> {expiry_str_in_ist}\n\n"
                            f"<i>You cannot redeem another code until your current premium access expires.</i>\n\n"
                            f"<b>Thank you for supporting Tamil Movies Download! ❤️</b>",
                            link_preview_options=LinkPreviewOptions(is_disabled=True)
                        )
                        return
                    REDEEM_CODE.pop(redeem_code, None)
                    expiry_time = now_aware + timedelta(seconds=seconds)
                    user_data = {"id": user_id, "expiry_time": expiry_time}
                    await db.update_user(user_data)

                    expiry_str_in_ist = expiry_time.astimezone(TZ).strftime("%d-%m-%Y\n⏱️ Expiry Time: %I:%M:%S %p")
                    await message.reply_text(
                        f"🎉 <b>Premium activated successfully! 🚀</b>\n\n"
                        f"👤 <b>User:</b> {user.mention}\n"
                        f"⚡ <b>User ID:</b> <code>{user_id}</code>\n"
                        f"⏳ <b>Premium Access Duration:</b> <code>{time}</code>\n"
                        f"⌛️ <b>Expiry Date:</b> {expiry_str_in_ist}",
                        link_preview_options=LinkPreviewOptions(is_disabled=True)
                    )
                    log_message = (
                        f"#Redeem_Premium 🔓\n\n"
                        f"<blockquote>👤 <b>User:</b> {user.mention}\n"
                        f"⚡ <b>User ID:</b> <code>{user_id}</code>\n"
                        f"⏳ <b>Duration:</b> <code>{time}</code>\n"
                        f"⌛️ <b>Expiry:</b> {expiry_str_in_ist}</blockquote>"
                    )
                    await client.send_message(
                        PREMIUM_LOGS,
                        text=log_message,
                        link_preview_options=LinkPreviewOptions(is_disabled=True)
                    )
                else:
                    await message.reply_text("❌ Invalid time format in this redeem code. Please contact an admin.")
            except Exception as e:
                await message.reply_text(f"❌ <b>Could not redeem code:</b> <code>{html.escape(str(e))}</code>")
        else:
            await message.reply_text("❌ <b>Invalid or expired redeem code.</b>\nPlease check the code and try again.")
    else:
        await message.reply_text("📌 <b>Usage:</b> <code>/redeem CODE</code>\n\nExample: <code>/redeem AbC123xYz9</code>")
