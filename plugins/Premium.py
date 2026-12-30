from pyrogram import enums

import logging
import datetime
from Script import script 
from info import ADMINS, OWNER_LNK, PREMIUM_LOGS, STAR_PREMIUM_PLANS, SUBSCRIPTION, TZ, PAYMENT_PAGE
from utils import get_seconds, temp
from database.users_chats_db import db 
import asyncio
from pyrogram import Client, filters 
from pyrogram.errors.exceptions.bad_request_400 import MessageTooLong
from pyrogram.types import (
    LinkPreviewOptions,
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    LabeledPrice,
    PreCheckoutQuery,
    WebAppInfo
)
from dreamxbotz.util.webapp import get_telegram_webapp_url

logger = logging.getLogger(__name__)


@Client.on_message(filters.command("remove_premium") & filters.user(ADMINS))
async def remove_premium(client, message):
    if len(message.command) == 2:
        user_id = int(message.command[1])
        user = await client.get_users(user_id)
        if await db.remove_premium_access(user_id):
            await message.reply_text("user removed successfully !")
            await client.send_message(
                chat_id=user_id,
                text=script.PREMIUM_END_TEXT.format(user.mention)
            )
        else:
            await message.reply_text("unable to remove user !\nare you sure, it was a premium user id ?")
    else:
        await message.reply_text("usage : /remove_premium user_id") 


@Client.on_message(filters.command("myplan"))
async def myplan(client, message):
    try:
        user = message.from_user.mention
        user_id = message.from_user.id
        data = await db.get_user(user_id)

        if data and data.get("expiry_time"):
            expiry = data.get("expiry_time")
            expiry_ist = expiry.astimezone(TZ)
            expiry_str_in_ist = expiry_ist.strftime("%d-%m-%Y | %I:%M %p")

            current_time = datetime.datetime.now(TZ)
            time_left = expiry_ist - current_time
            days = time_left.days
            if days < 0:
                time_left_str = "Expired"
            else:
                hours, remainder = divmod(time_left.seconds, 3600)
                minutes, seconds = divmod(remainder, 60)
                time_left_str = f"{days} days, {hours} hrs, {minutes} mins"

            caption = (
                f"💎 <b>Your Premium Membership</b>\n\n"
                f"<blockquote>👤 <b>User:</b> {user}\n"
                f"🆔 <b>User ID:</b> <code>{user_id}</code>\n"
                f"⏳ <b>Time Left:</b> <code>{time_left_str}</code>\n"
                f"⌛️ <b>Expires On:</b> <code>{expiry_str_in_ist}</code></blockquote>\n\n"
                f"🍿 Enjoy ad-free, direct downloads &amp; streaming on <b>Tamil Movies Download</b>!"
            )

            await message.reply_photo(
                photo=SUBSCRIPTION,
                caption=caption,
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("🔄 Extend Plan", callback_data="premium_info", style=enums.ButtonStyle.PRIMARY)],
                    [InlineKeyboardButton("🌐 Payment Page", url=PAYMENT_PAGE)]
                ])
            )
        else:
            await message.reply_photo(
                photo=SUBSCRIPTION,
                caption=(
                    f"👋 Hey {user},\n\n"
                    "<b>You don't have an active Premium plan.</b>\n"
                    "<blockquote>Unlock ad-free direct files, no verification, and high-speed Watch Online with Tamil Movies Download Premium ✨</blockquote>"
                ),
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("💎 View Premium Plans", callback_data='premium_info', style=enums.ButtonStyle.PRIMARY)],
                    [InlineKeyboardButton("🌐 Payment Page", url=PAYMENT_PAGE)]
                ])
            )
    except Exception as e:
        logger.error("myplan error: %s", e)

@Client.on_message(filters.command("get_premium") & filters.user(ADMINS))
async def get_premium(client, message):
    if len(message.command) == 2:
        user_id = int(message.command[1])
        user = await client.get_users(user_id)
        data = await db.get_user(user_id)  
        if data and data.get("expiry_time"):
            expiry = data.get("expiry_time") 
            expiry_ist = expiry.astimezone(TZ)
            expiry_str_in_ist = expiry_ist.strftime("%d-%m-%Y\n⏱️ expiry time : %I:%M:%S %p")            
            current_time = datetime.datetime.now(TZ)
            time_left = expiry_ist - current_time
            days = time_left.days
            if days < 0:
                time_left_str = "Expired"
            else:
                hours, remainder = divmod(time_left.seconds, 3600)
                minutes, seconds = divmod(remainder, 60)
                time_left_str = f"{days} days, {hours} hours, {minutes} minutes"
            await message.reply_text(f"⚜️ premium user data :\n\n👤 user : {user.mention}\n⚡ user id : <code>{user_id}</code>\n⏰ time left : {time_left_str}\n⌛️ expiry date : {expiry_str_in_ist}")
        else:
            await message.reply_text("no premium data of this user was found in database !")
    else:
        await message.reply_text("usage : /get_premium user_id")

@Client.on_message(filters.command("add_premium") & filters.user(ADMINS))
async def give_premium_cmd_handler(client, message):
    if len(message.command) == 4:
        time_zone = datetime.datetime.now(TZ)
        current_time = time_zone.strftime("%d-%m-%Y\n⏱️ joining time : %I:%M:%S %p") 
        user_id = int(message.command[1])  
        user = await client.get_users(user_id)
        time = message.command[2]+" "+message.command[3]
        seconds = await get_seconds(time)
        if seconds > 0:
            expiry_time = datetime.datetime.now() + datetime.timedelta(seconds=seconds)
            user_data = {"id": user_id, "expiry_time": expiry_time}  
            await db.update_user(user_data) 
            data = await db.get_user(user_id)
            expiry = data.get("expiry_time")   
            expiry_str_in_ist = expiry.astimezone(TZ).strftime("%d-%m-%Y\n⏱️ expiry time : %I:%M:%S %p")         
            await message.reply_text(f"premium added successfully ✅\n\n👤 user : {user.mention}\n⚡ user id : <code>{user_id}</code>\n⏰ premium access : <code>{time}</code>\n\n⏳ joining date : {current_time}\n\n⌛️ expiry date : {expiry_str_in_ist}", link_preview_options=LinkPreviewOptions(is_disabled=True))
            await client.send_message(
                chat_id=user_id,
                text=f"👋 hey {user.mention},\nthank you for purchasing premium.\nenjoy !! ✨🎉\n\n⏰ premium access : <code>{time}</code>\n⏳ joining date : {current_time}\n\n⌛️ expiry date : {expiry_str_in_ist}", link_preview_options=LinkPreviewOptions(is_disabled=True)              
            )    
            await client.send_message(PREMIUM_LOGS, text=f"#Added_Premium\n\n👤 user : {user.mention}\n⚡ user id : <code>{user_id}</code>\n⏰ premium access : <code>{time}</code>\n\n⏳ joining date : {current_time}\n\n⌛️ expiry date : {expiry_str_in_ist}", link_preview_options=LinkPreviewOptions(is_disabled=True))
                    
        else:
            await message.reply_text(
                "❌ invalid time format ❗\n"
                "🕒 please use: <code>1 day</code>, <code>1 hour</code>, <code>1 min</code>, <code>1 month</code>, or <code>1 year</code>"
            )
    else:
        await message.reply_text(
            "📌 usage: <code>/add_premium user_id time</code>\n"
            "📅 example: <code>/add_premium 123456 1 month</code>\n"
            "🧭 accepted formats: <code>1 day</code>, <code>1 hour</code>, <code>1 min</code>, <code>1 month</code>, <code>1 year</code>"
            )

@Client.on_message(filters.command("premium_users") & filters.user(ADMINS))
async def premium_user(client, message):
    aa = await message.reply_text("<i>fetching...</i>")
    new = " premium users list :\n\n"
    user_count = 1
    users = await db.get_all_premium_user_data()
    async for data in users:
        expiry = data.get("expiry_time")
        if not expiry:
            continue
        expiry_ist = expiry.astimezone(TZ)
        expiry_str_in_ist = expiry_ist.strftime("%d-%m-%Y\n⏱️ expiry time : %I:%M:%S %p")            
        current_time = datetime.datetime.now(TZ)
        time_left = expiry_ist - current_time
        days = time_left.days
        if days < 0:
            time_left_str = "Expired"
        else:
            hours, remainder = divmod(time_left.seconds, 3600)
            minutes, seconds = divmod(remainder, 60)
            time_left_str = f"{days} days, {hours} hours, {minutes} minutes"
        
        try:
            user_obj = await client.get_users(data['id'])
            mention = user_obj.mention
        except Exception:
            mention = f"<a href='tg://user?id={data['id']}'>User</a>"
            
        new += f"{user_count}. {mention}\n👤 user id : {data['id']}\n⏳ expiry date : {expiry_str_in_ist}\n⏰ time left : {time_left_str}\n"
        user_count += 1
    try:    
        await aa.edit_text(new)
    except MessageTooLong:
        with open('usersplan.txt', 'w+') as outfile:
            outfile.write(new)
        await message.reply_document('usersplan.txt', caption="Paid Users:")


@Client.on_message(filters.command("plan"))
async def plan(client, message):
    user_id = message.from_user.id
    users = message.from_user.mention
    log_message = (
        f"💳 <b>#Plan_Checked</b>\n\n"
        f"👤 <b>User:</b> {users}\n🆔 <b>ID:</b> <code>{user_id}</code>"
    )
    btn = [
        [InlineKeyboardButton('💎 Buy Premium (Bot Menu)', callback_data='buy_info', style=enums.ButtonStyle.PRIMARY)],
    ]
    _pay_webapp_url = get_telegram_webapp_url("activate-plan")
    if _pay_webapp_url:
        btn.append([InlineKeyboardButton('🌐 Activate Plan (WebApp)', web_app=WebAppInfo(url=_pay_webapp_url), style=enums.ButtonStyle.SUCCESS)])
    btn.extend([
        [InlineKeyboardButton('🎁 Refer & Earn', callback_data='reffff'),
         InlineKeyboardButton('🆓 Free Trial', callback_data='give_trial')],
        [InlineKeyboardButton('💳 Payment Page', url=PAYMENT_PAGE)],
        [InlineKeyboardButton('✖️ Close', callback_data='close_data', style=enums.ButtonStyle.DANGER)]
    ])
    try:
        msg = await message.reply_photo(
            photo=SUBSCRIPTION,
            caption=script.BPREMIUM_TXT,
            reply_markup=InlineKeyboardMarkup(btn)
        )
    except Exception:
        msg = await message.reply_text(
            text=script.BPREMIUM_TXT,
            reply_markup=InlineKeyboardMarkup(btn)
        )
    try:
        await client.send_message(PREMIUM_LOGS, log_message)
    except Exception:
        pass
    await asyncio.sleep(300)
    try:
        await msg.delete()
        await message.delete()
    except Exception:
        pass


# Telegram Star Payment Method 👇
# Credit - @BeingXAnonymous

@Client.on_callback_query(filters.regex(r"buy_\d+"))
async def premium_button(client, callback_query: CallbackQuery):
    try:
        amount = int(callback_query.data.split("_")[1])
        if amount in STAR_PREMIUM_PLANS:
            try:
                buttons = [[
                    InlineKeyboardButton(f"⭐ Pay {amount} Stars", pay=True, style=enums.ButtonStyle.PRIMARY)
                ], [
                    InlineKeyboardButton("✖️ Close", callback_data="close_data", style=enums.ButtonStyle.DANGER)
                ]]
                reply_markup = InlineKeyboardMarkup(buttons)
                await client.send_invoice(
                    chat_id=callback_query.message.chat.id,
                    title="Tamil Movies Download Premium",
                    description=f"Pay {amount} Stars to get Premium access for {STAR_PREMIUM_PLANS[amount]} on Tamil Movies Download",
                    payload=f"dreamxpremium_{amount}",
                    currency="XTR",
                    prices=[
                        LabeledPrice(
                            label="Premium Subscription", 
                            amount=amount
                        ) 
                    ],
                    reply_markup=reply_markup
                )
                await callback_query.answer()
            except Exception as e:
                logger.error("Error sending invoice: %s", e)
                await callback_query.answer("🚫 Error Processing Your Payment. Try again.", show_alert=True)
        else:
            await callback_query.answer("⚠️ Invalid Premium Package.", show_alert=True)
    except Exception as e:
        logger.error("Error In buy_: %s", e)
 
@Client.on_pre_checkout_query()
async def pre_checkout_handler(client, query: PreCheckoutQuery):
    try:
        if query.payload.startswith("dreamxpremium_"):
            await query.answer(ok=True)
        else:
            await query.answer(ok=False, error_message="⚠️ Invalid Purchase Type.")
    except Exception as e:
        logger.error("Pre-checkout error: %s", e)
        await query.answer(ok=False, error_message="🚫 Unexpected Error Occurred.")

@Client.on_message(filters.successful_payment)
async def successful_premium_payment(client, message):
    try:
        amount = int(message.successful_payment.total_amount)
        user_id = message.from_user.id
        time_zone = datetime.datetime.now(TZ)
        current_time = time_zone.strftime("%d-%m-%Y | %I:%M:%S %p") 
        if amount in STAR_PREMIUM_PLANS:
            time = STAR_PREMIUM_PLANS[amount]
            seconds = await get_seconds(time)
            if seconds > 0:
                expiry_time = datetime.datetime.now() + datetime.timedelta(seconds=seconds)
                user_data = {"id": user_id, "expiry_time": expiry_time}
                await db.update_user(user_data)
                data = await db.get_user(user_id)
                expiry = data.get("expiry_time")
                expiry_str_in_ist = expiry.astimezone(TZ).strftime("%d-%m-%Y | %I:%M:%S %p")    
                await message.reply(text=f"🎉 <b>Premium Activated via Telegram Stars!</b>\n\n⏰ <b>Duration:</b> <code>{time}</code>\n⌛️ <b>Expires On:</b> <code>{expiry_str_in_ist}</code>\n\nThank you for supporting <b>Tamil Movies Download</b>! 💛", link_preview_options=LinkPreviewOptions(is_disabled=True))                
                await client.send_message(PREMIUM_LOGS, text=f"#Purchase_Premium_With_Star\n\n👤 user - {message.from_user.mention}\n\n⚡ user id - <code>{user_id}</code>\n\n🚫 star pay - {amount}⭐\n\n⏰ premium access - {time}\n\n⌛️ joining date - {current_time}\n\n⌛️ expiry date - {expiry_str_in_ist}", link_preview_options=LinkPreviewOptions(is_disabled=True))
            else:
                await message.reply("⚠️ Invalid Premium Time.")
        else:
            await message.reply("⚠️ Invalid Premium Package.")
    except Exception as e:
        logger.error("Error Processing Premium Payment: %s", e)
        await message.reply("✅ Thank You For Your Payment! (Error Logging Details)")


# WebApp Payment Slip Verification 👇

@Client.on_callback_query(filters.regex(r"^(accept|reject)_payment-"))
async def payment_slip_decision(client, query: CallbackQuery):
    if query.from_user.id not in ADMINS:
        return await query.answer("❌ Only admins can verify payments.", show_alert=True)

    try:
        parts = query.data.split("-")
        action = parts[0]
        user_id = int(parts[1])
        days = int(parts[2])
    except Exception:
        return await query.answer("⚠️ Invalid payment data.", show_alert=True)

    old_caption = query.message.caption or query.message.text or ""

    if action == "accept_payment":
        try:
            now = datetime.datetime.now()
            data = await db.get_user(user_id)
            current_expiry = data.get("expiry_time") if data else None
            if isinstance(current_expiry, datetime.datetime):
                if current_expiry.tzinfo is not None:
                    current_expiry = current_expiry.astimezone().replace(tzinfo=None)
                if current_expiry > now:
                    now = current_expiry
            expiry_time = now + datetime.timedelta(days=days)
            await db.update_user({"id": user_id, "expiry_time": expiry_time})

            current_time = datetime.datetime.now(TZ).strftime("%d-%m-%Y\n⏱️ joining time : %I:%M:%S %p")
            expiry_str_in_ist = expiry_time.astimezone(TZ).strftime("%d-%m-%Y\n⏱️ expiry time : %I:%M:%S %p")
            duration_str = f"{days} days"

            try:
                await query.message.edit_caption(
                    caption=f"{old_caption}\n\n✅ <b>Approved by</b> {query.from_user.mention}\n⏰ <b>Added:</b> <code>{duration_str}</code>",
                    reply_markup=None,
                )
            except Exception as e:
                logger.info("Could not edit payment slip message: %s", e)

            await query.answer("✅ Premium activated!", show_alert=True)

            user = await client.get_users(user_id)
            user_mention = user.mention if user else f"<a href='tg://user?id={user_id}'>User</a>"
            try:
                await client.send_message(
                    chat_id=user_id,
                    text=(
                        f"🎉 <b>Premium Activated — Tamil Movies Download!</b>\n\n"
                        f"Hey {user_mention}, your payment has been verified! 💎\n\n"
                        f"<blockquote>⏰ <b>Premium Added:</b> <code>{duration_str}</code>\n"
                        f"📅 <b>Activated On:</b> {current_time}\n"
                        f"⌛️ <b>Expires On:</b> {expiry_str_in_ist}</blockquote>\n\n"
                        f"Enjoy ad-free downloads &amp; streaming! Check /myplan anytime."
                    ),
                    link_preview_options=LinkPreviewOptions(is_disabled=True),
                )
            except Exception as e:
                logger.info("Could not notify user %s about premium activation: %s", user_id, e)

            if PREMIUM_LOGS and PREMIUM_LOGS != -100:
                try:
                    await client.send_message(
                        PREMIUM_LOGS,
                        text=(
                            f"#Added_Premium #WebApp_Payment\n\n"
                            f"👤 user : {user_mention}\n"
                            f"⚡ user id : <code>{user_id}</code>\n"
                            f"⏰ premium access : <code>{duration_str}</code>\n"
                            f"👮 admin : {query.from_user.mention}\n\n"
                            f"⏳ joining date : {current_time}\n\n"
                            f"⌛️ expiry date : {expiry_str_in_ist}"
                        ),
                        link_preview_options=LinkPreviewOptions(is_disabled=True),
                    )
                except Exception as e:
                    logger.info("Could not log premium activation to PREMIUM_LOGS: %s", e)
        except Exception as e:
            logger.error("Error activating WebApp payment premium: %s", e)
            await query.answer("❌ Failed to activate premium. Check bot logs.", show_alert=True)
    else:
        await query.answer("❌ Payment rejected.", show_alert=True)
        try:
            await query.message.edit_caption(
                caption=f"{old_caption}\n\n❌ <b>Rejected by</b> {query.from_user.mention}",
                reply_markup=None,
            )
        except Exception as e:
            logger.info("Could not edit rejected payment slip message: %s", e)
        try:
            await client.send_message(
                chat_id=user_id,
                text=(
                    "❌ <b>Payment Verification Failed</b>\n\n"
                    "<blockquote>Your payment screenshot could not be verified by our team.</blockquote>\n"
                    f"If you think this is a mistake, please contact us with proof of payment: <a href=\"{OWNER_LNK}\">Tamil Movies Download</a>"
                ),
            )
        except Exception as e:
            logger.info("Could not notify user %s about payment rejection: %s", user_id, e)


