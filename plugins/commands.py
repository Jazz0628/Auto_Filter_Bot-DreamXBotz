import os
import re
import base64
import logging
import random
import asyncio
import string
import sys
from .pmfilter import auto_filter 
from Script import script
from datetime import datetime, timedelta
from database.refer import referdb
from database.config_db import mdb
from pyrogram.types import LinkPreviewOptions, InlineKeyboardButton, InlineKeyboardMarkup, Message, ReplyKeyboardMarkup, CopyTextButton, WebAppInfo
from dreamxbotz.util.webapp import get_telegram_webapp_url
from pyrogram import Client, filters, enums, StopPropagation
from pyrogram.errors import FloodWait, MediaEmpty, UserNotParticipant, ChannelInvalid, PeerIdInvalid, UserIsBlocked, InputUserDeactivated
from database.ia_filterdb import Media, Media2, get_file_details, unpack_new_file_id, get_bad_files, save_file, backfill_audio_fields
from dreamxbotz.util.audio import get_doc_audio, build_delivery_caption
from database.users_chats_db import db
from info import (
    LOG_CHANNEL, IMDB_TEMPLATE, IS_VERIFY, TUTORIAL, TUTORIAL_2, TUTORIAL_3, EMOJI_MODE, REACTIONS,
    VERIFY_IMG, TWO_VERIFY_GAP, UPDATE_CHNL_LNK, PICS, PICS_URL, ADMINS, SUBSCRIPTION, OWNER_LNK , 
    OWNER_UPI_ID, QR_CODE, AUTH_CHANNELS, AUTH_REQ_CHANNELS, FSUB_PICS, THREE_VERIFY_GAP, CUSTOM_FILE_CAPTION,
    COVERX, PROTECT_CONTENT, DELETE_TIME, PREMIUM_STREAM_MODE, STREAM_MODE, SUPPORT_CHAT_ID, REQST_CHANNEL,
    LOG_CHANNEL, SHORTENER_API, SHORTENER_API2, SHORTENER_API3, SHORTENER_WEBSITE, SHORTENER_WEBSITE2, SHORTENER_WEBSITE3,
    TZ, PAYMENT_PAGE
)
from utils import get_settings, save_group_settings, is_subscribed, is_req_subscribed, get_size, get_shortlink, is_check_admin, temp, get_readable_time, get_time, generate_settings_text, clean_filename, get_random_mix_id

logger = logging.getLogger(__name__)

BATCH_FILES = {}
REQUEST_INVITE_LINK_CACHE: dict[int, str] = {}


@Client.on_message(filters.command("start") & filters.incoming)
async def start(client, message):
    try:
        if EMOJI_MODE:
            try:
                asyncio.create_task(message.react(emoji=random.choice(REACTIONS), big=True))
            except Exception:
                asyncio.create_task(message.react(emoji="⚡️"))
                pass
        m = message
        if len(m.command) == 2 and m.command[1].startswith(('notcopy', 'sendall')):
            _, userid, verify_id, file_id = m.command[1].split("_", 3)
            user_id = int(userid)
            grp_id = temp.VERIFICATIONS.get(user_id, 0)
            settings = await get_settings(grp_id)         
            verify_id_info = await db.get_verify_id_info(user_id, verify_id)
            if not verify_id_info or verify_id_info["verified"]:
                return await message.reply(script.LINK_EXPIRED_TXT)  

            if await db.user_verified(user_id):
                key = "third_time_verified"
            else:
                key = "second_time_verified" if await db.is_user_verified(user_id) else "last_verified"
            current_time = datetime.now(tz=TZ)
            await db.update_notcopy_user(user_id, {key:current_time})
            await db.update_verify_id_info(user_id, verify_id, {"verified":True})
            if key == "third_time_verified": 
                num = 3 
            else: 
                num =  2 if key == "second_time_verified" else 1 
            if key == "third_time_verified": 
                msg = script.THIRDT_VERIFY_COMPLETE_TEXT
            else:
                msg = script.SECOND_VERIFY_COMPLETE_TEXT if key == "second_time_verified" else script.VERIFY_COMPLETE_TEXT
            if message.command[1].startswith('sendall'):
                verifiedfiles = f"https://telegram.me/{temp.U_NAME}?start=allfiles_{grp_id}_{file_id}"
            else:
                verifiedfiles = f"https://telegram.me/{temp.U_NAME}?start=file_{grp_id}_{file_id}"
            await client.send_message(settings['log'], script.VERIFIED_LOG_TEXT.format(m.from_user.mention, user_id, datetime.now(TZ).strftime('%d %B %Y'), num))
            btn = [[
                InlineKeyboardButton("✅ click here to get file ✅", url=verifiedfiles),
            ]]
            reply_markup = InlineKeyboardMarkup(btn)
            dlt=await m.reply_photo(
                photo=(VERIFY_IMG),
                caption=msg.format(message.from_user.mention, get_readable_time(TWO_VERIFY_GAP)),
                reply_markup=reply_markup,
                parse_mode=enums.ParseMode.HTML
            )

            await asyncio.sleep(300)
            await dlt.delete()
            return         
        if message.chat.type in [enums.ChatType.GROUP, enums.ChatType.SUPERGROUP]:
            buttons = [[
                        InlineKeyboardButton('➕ Add Me to Your Group', url=f'https://t.me/{temp.U_NAME}?startgroup=true', style=enums.ButtonStyle.SUCCESS)
                    ],[
                        InlineKeyboardButton('📢 Tamil Movies Download', url=UPDATE_CHNL_LNK)
                    ]]
            _webapp_url = get_telegram_webapp_url()
            if _webapp_url:
                buttons.insert(1, [InlineKeyboardButton('🎬 Open Mini WebApp', web_app=WebAppInfo(url=_webapp_url), style=enums.ButtonStyle.PRIMARY)])
            reply_markup = InlineKeyboardMarkup(buttons)
            await message.reply(script.GSTART_TXT.format(message.from_user.mention if message.from_user else message.chat.title, temp.U_NAME, temp.B_NAME), reply_markup=reply_markup, link_preview_options=LinkPreviewOptions(is_disabled=True))

            await asyncio.sleep(2) 
            if not await db.get_chat(message.chat.id):
                total=await client.get_chat_members_count(message.chat.id)
                await client.send_message(LOG_CHANNEL, script.LOG_TEXT_G.format(message.chat.title, message.chat.id, total, "Unknown"))       
                await db.add_chat(message.chat.id, message.chat.title)
            return 
        if not await db.is_user_exist(message.from_user.id):
            await db.add_user(message.from_user.id, message.from_user.first_name)
            await client.send_message(LOG_CHANNEL, script.LOG_TEXT_P.format(message.from_user.id, message.from_user.mention))
        if len(message.command) != 2:
            buttons = [
                [InlineKeyboardButton('➕ Add Me to Your Group', url=f'https://t.me/{temp.U_NAME}?startgroup=true', style=enums.ButtonStyle.SUCCESS)],
                [InlineKeyboardButton('📖 How to Use', callback_data='help'),
                 InlineKeyboardButton('ℹ️ About', callback_data='about')],
                [InlineKeyboardButton('💎 Premium Plans', callback_data='premium_info', style=enums.ButtonStyle.PRIMARY),
                 InlineKeyboardButton('🔥 Trending', callback_data='topsearch')],
                [InlineKeyboardButton('📢 Official Channel', url=UPDATE_CHNL_LNK),
                 InlineKeyboardButton('💳 Payment Page', url=PAYMENT_PAGE)],
            ]
            _webapp_url = get_telegram_webapp_url()
            if _webapp_url:
                buttons.insert(1, [InlineKeyboardButton('🎬 Open Mini WebApp', web_app=WebAppInfo(url=_webapp_url), style=enums.ButtonStyle.PRIMARY)])
            reply_markup = InlineKeyboardMarkup(buttons)
            current_time = datetime.now(TZ)
            curr_time = current_time.hour        
            if curr_time < 12:
                gtxt = "Good Morning 🌅" 
            elif curr_time < 17:
                gtxt = "Good Afternoon ☀️" 
            elif curr_time < 21:
                gtxt = "Good Evening 🌆"
            else:
                gtxt = "Good Night 🌙"
            if len(PICS) == 1:
                PIC = PICS[0]
            else:
                try:      
                    PIC = random.choice(PICS)
                except Exception:
                    PIC = random.choice(PICS)
            try:
                await message.reply_photo(
                    photo=PIC,
                    caption=script.START_TXT.format(message.from_user.mention, gtxt, temp.U_NAME, temp.B_NAME),
                    reply_markup=reply_markup,
                    parse_mode=enums.ParseMode.HTML
                )
            except Exception:
                await message.reply_text(
                    text=script.START_TXT.format(message.from_user.mention, gtxt, temp.U_NAME, temp.B_NAME),
                    reply_markup=reply_markup,
                    parse_mode=enums.ParseMode.HTML
                )
            return

        if len(message.command) == 2 and message.command[1] in ["subscribe", "error", "okay", "help"]:
            buttons = [
                [InlineKeyboardButton('➕ Add Me to Your Group', url=f'https://t.me/{temp.U_NAME}?startgroup=true', style=enums.ButtonStyle.SUCCESS)],
                [InlineKeyboardButton('📖 How to Use', callback_data='help'),
                 InlineKeyboardButton('ℹ️ About', callback_data='about')],
                [InlineKeyboardButton('💎 Premium Plans', callback_data='premium_info', style=enums.ButtonStyle.PRIMARY),
                 InlineKeyboardButton('🔥 Trending', callback_data='topsearch')],
                [InlineKeyboardButton('📢 Official Channel', url=UPDATE_CHNL_LNK),
                 InlineKeyboardButton('💳 Payment Page', url=PAYMENT_PAGE)],
            ]
            _webapp_url = get_telegram_webapp_url()
            if _webapp_url:
                buttons.insert(1, [InlineKeyboardButton('🎬 Open Mini WebApp', web_app=WebAppInfo(url=_webapp_url), style=enums.ButtonStyle.PRIMARY)])
            reply_markup = InlineKeyboardMarkup(buttons)
            current_time = datetime.now(TZ)
            curr_time = current_time.hour        
            if curr_time < 12:
                gtxt = "Good Morning 🌅" 
            elif curr_time < 17:
                gtxt = "Good Afternoon ☀️" 
            elif curr_time < 21:
                gtxt = "Good Evening 🌆"
            else:
                gtxt = "Good Night 🌙"
            if len(PICS) == 1:
                PIC = PICS[0]
            else:
                try:
                    PIC = random.choice(PICS)
                except Exception:
                    PIC = random.choice(PICS)
            try:
                await message.reply_photo(
                    photo=PIC,
                    caption=script.START_TXT.format(message.from_user.mention, gtxt, temp.U_NAME, temp.B_NAME),
                    reply_markup=reply_markup,
                    parse_mode=enums.ParseMode.HTML
                )
            except Exception:
                await message.reply_text(
                    text=script.START_TXT.format(message.from_user.mention, gtxt, temp.U_NAME, temp.B_NAME),
                    reply_markup=reply_markup,
                    parse_mode=enums.ParseMode.HTML
                )
            return
        if message.command[1].startswith("reff_"):
            try:
                user_id = int(message.command[1].split("_")[1])
            except ValueError:
                await message.reply_text("<b>‼️ invalid refer!</b>")
                return
            if user_id == message.from_user.id:
                await message.reply_text(script.REFER_SELF_ALRT)
                return
            if referdb.is_user_in_list(message.from_user.id):
                await message.reply_text(script.REFER_ALREADY_ALRT)
                return
            if await db.is_user_exist(message.from_user.id): 
                await message.reply_text(script.REFER_ALREADY_JOINED_ALRT)
                return 
            try:
                uss = await client.get_users(user_id)
            except Exception:
                return 	    
            referdb.add_user(message.from_user.id)
            fromuse = referdb.get_refer_points(user_id) + 10
            if fromuse == 100:
                referdb.add_refer_points(user_id, 0) 
                await message.reply_text(script.REFER_INVITED_ALRT.format(uss.mention))		    
                await client.send_message(chat_id=user_id, text=script.REFER_CONGRATS_ALRT.format(message.from_user.mention)) 	
                seconds = 2592000
                if seconds > 0:
                    expiry_time = datetime.now() + timedelta(seconds=seconds)
                    user_data = {"id": user_id, "expiry_time": expiry_time}  # Using "id" instead of "user_id"  
                    await db.update_user(user_data)  # Use the update_user method to update or insert user data		    
                    await client.send_message(
                        chat_id=user_id,
                        text=f"<b>Hey {uss.mention}\n\nYou got 1 month premium subscription by inviting 10 users ❗</b>",
                        link_preview_options=LinkPreviewOptions(is_disabled=True)              
                    )
                for admin in ADMINS:
                    await client.send_message(chat_id=admin, text=f"Success fully task completed by this user:\n\nuser Name: {uss.mention}\n\nUser id: {uss.id}!")	
            else:
                referdb.add_refer_points(user_id, fromuse)
                await message.reply_text(script.REFER_INVITED_ALRT.format(uss.mention))
                await client.send_message(user_id, script.REFER_CONGRATS_ALRT.format(message.from_user.mention))
            return

        if len(message.command) == 2 and message.command[1] in ["premium"]:
            buttons = [
                [InlineKeyboardButton('📋 Copy UPI ID', copy_text=CopyTextButton(text=OWNER_UPI_ID), style=enums.ButtonStyle.PRIMARY)],
                [InlineKeyboardButton('📤 Send Payment Screenshot', url=OWNER_LNK)],
                [InlineKeyboardButton('🌐 Open Payment Page', url=PAYMENT_PAGE)],
                [InlineKeyboardButton('✖️ Close', callback_data='close_data', style=enums.ButtonStyle.DANGER)],
            ]
            _pay_webapp_url = get_telegram_webapp_url("activate-plan")
            if _pay_webapp_url:
                buttons.insert(0, [InlineKeyboardButton('💳 Activate Plan (WebApp)', web_app=WebAppInfo(url=_pay_webapp_url), style=enums.ButtonStyle.SUCCESS)])
            reply_markup = InlineKeyboardMarkup(buttons)
            await message.reply_photo(
                photo=(SUBSCRIPTION),
                caption=script.PREPLANS_TXT.format(message.from_user.mention, OWNER_UPI_ID, QR_CODE),
                reply_markup=reply_markup,
                parse_mode=enums.ParseMode.HTML
            )
            return  

        if len(message.command) == 2 and message.command[1].startswith('getfile'):
            movies = message.command[1].split("-", 1)[1] 
            movie = movies.replace('-',' ')
            message.text = movie 
            await auto_filter(client, message)
            raise StopPropagation

        data = message.command[1]
        try:
            _, grp_id, file_id = data.split("_", 2)
            grp_id = int(grp_id)
        except Exception:
            grp_id = 0
            file_id = data

        decoded_file_id = file_id
        if not data.startswith("allfiles"):
            try:
                raw = base64.urlsafe_b64decode(file_id + "=" * (-len(file_id) % 4))
                sep = raw.find(b"_")
                if sep != -1:
                    decoded_file_id = raw[sep + 1:].decode("latin1")
            except Exception:
                pass

        file_details_task = asyncio.create_task(get_file_details(decoded_file_id))
        if not await db.has_premium_access(message.from_user.id): 
            try:
                btn = []
                chat = grp_id
                settings      = await get_settings(chat)
                fsub_channels = list(dict.fromkeys((settings.get('fsub', []) if settings else [])+ AUTH_CHANNELS)) 

                if fsub_channels and AUTH_REQ_CHANNELS:
                    res1, res2 = await asyncio.gather(
                        is_subscribed(client, message.from_user.id, fsub_channels),
                        is_req_subscribed(client, message.from_user.id, AUTH_REQ_CHANNELS)
                    )
                    btn += res1 + res2
                elif fsub_channels:
                    btn += await is_subscribed(client, message.from_user.id, fsub_channels)
                elif AUTH_REQ_CHANNELS:
                    btn += await is_req_subscribed(client, message.from_user.id, AUTH_REQ_CHANNELS)
                if btn:
                    if len(message.command) > 1 and "_" in message.command[1]:
                        kk, file_id = message.command[1].split("_", 1)
                        btn.append([
                            InlineKeyboardButton("♻️ try again ♻️", callback_data=f"checksub#{kk}#{file_id}")
                        ])
                    reply_markup = InlineKeyboardMarkup(btn)
                    photo = random.choice(FSUB_PICS) if FSUB_PICS else "https://graph.org/file/7478ff3eac37f4329c3d8.jpg"
                    caption = script.FORCESUB_TXT.format(message.from_user.mention)
                    await message.reply_photo(
                        photo=photo,
                        caption=caption,
                        reply_markup=reply_markup,
                        parse_mode=enums.ParseMode.HTML
                    )
                    return

            except Exception as e:
                logger.error(f"❗️ Force Sub Error:\n\n{repr(e)}")

        user_id = m.from_user.id
        if not await db.has_premium_access(user_id):
            try:
                grp_id = int(grp_id)
                settings = await get_settings(grp_id)
                if settings.get("is_verify", IS_VERIFY):
                    user_verified, is_second_shortener, is_third_shortener = await asyncio.gather(
                        db.is_user_verified(user_id),
                        db.use_second_shortener(user_id, settings.get('verify_time', TWO_VERIFY_GAP)),
                        db.use_third_shortener(user_id, settings.get('third_verify_time', THREE_VERIFY_GAP))
                    )
                    if not user_verified or is_second_shortener or is_third_shortener:
                        verify_id = ''.join(random.choices(string.ascii_uppercase + string.digits, k=7))
                        await db.create_verify_id(user_id, verify_id)
                        temp.VERIFICATIONS[user_id] = grp_id
                        if message.command[1].startswith('allfiles'):
                            verify = await get_shortlink(f"https://telegram.me/{temp.U_NAME}?start=sendall_{user_id}_{verify_id}_{file_id}", grp_id, is_second_shortener, is_third_shortener)
                        else:
                            verify = await get_shortlink(f"https://telegram.me/{temp.U_NAME}?start=notcopy_{user_id}_{verify_id}_{file_id}", grp_id, is_second_shortener, is_third_shortener)
                        if is_third_shortener:
                            howtodownload = settings.get('tutorial_3', TUTORIAL_3)
                        else:
                            howtodownload = settings.get('tutorial_2', TUTORIAL_2) if is_second_shortener else settings.get('tutorial', TUTORIAL)
                        buttons = [[
                            InlineKeyboardButton(text="♻️ click here to verify ♻️", url=verify)
                        ],[
                            InlineKeyboardButton(text="⁉️ how to verify ⁉️", url=howtodownload)
                        ]]
                        reply_markup=InlineKeyboardMarkup(buttons)
                        if await db.user_verified(user_id): 
                            msg = script.THIRDT_VERIFICATION_TEXT
                        else:            
                            msg = script.SECOND_VERIFICATION_TEXT if is_second_shortener else script.VERIFICATION_TEXT
                        n=await m.reply_text(
                            text=msg.format(message.from_user.mention),
                            protect_content = True,
                            reply_markup=reply_markup,
                            parse_mode=enums.ParseMode.HTML
                        )
                        await asyncio.sleep(300) 
                        await n.delete()
                        await m.delete()
                        return
            except Exception as e:
                logger.error("Error In Verification: %s", e)
                pass

        files_ = await file_details_task
        if data.startswith("allfiles"):
            try:
                files = temp.GETALL.get(file_id)
                if not files:
                    return await message.reply('<b><i>no such file exists !</b></i>')
                send_allfiles = []
                cover = None
                for file in files:
                    file_id = file.file_id
                    files_ = await get_file_details(file_id)
                    files1 = files_[0]
                    title = clean_filename(files1.file_name)
                    cover = files1.cover
                    size = get_size(files1.file_size)
                    f_caption = files1.caption
                    audio_info = get_doc_audio(files1)
                    settings = await get_settings(int(grp_id))
                    DREAMX_CAPTION = settings.get('caption', CUSTOM_FILE_CAPTION)
                    f_caption = build_delivery_caption(DREAMX_CAPTION, title, size, f_caption, audio_info)
                    btn = await stream_buttons(message.from_user.id, file_id)
                    if files1.file_type == 'video':
                        msg = await client.send_video(
                            chat_id=message.from_user.id,
                            video=file_id,
                            caption=f_caption,
                            video_cover=cover,
                            protect_content=settings.get('file_secure', PROTECT_CONTENT),
                            reply_markup=InlineKeyboardMarkup(btn)
                        )
                    else:
                        msg = await client.send_cached_media(
                            chat_id=message.from_user.id,
                            file_id=file_id,
                            caption=f_caption,
                            protect_content=settings.get('file_secure', PROTECT_CONTENT),
                            reply_markup=InlineKeyboardMarkup(btn)
                        )
                    send_allfiles.append(msg)
                k = await client.send_message(chat_id=message.from_user.id, text=script.DEL_MSG.format(get_time(DELETE_TIME)), parse_mode=enums.ParseMode.HTML)

                await asyncio.sleep(DELETE_TIME)
                if send_allfiles:
                    await client.delete_messages(chat_id=message.from_user.id, message_ids=[x.id for x in send_allfiles])
                await k.edit_text("<b>your all videos/files are deleted successfully !\nkindly search again</b>")
                return
            except MediaEmpty:
                await message.reply('⚠️ <b>This file is currently unavailable on Telegram. Please try again later.</b>')
                return
            except Exception as e:
                logger.exception("Error in allfiles handler: %s", e)
                return

        settings = await get_settings(int(grp_id))
        if not files_:
            file_id = decoded_file_id
            try:
                details = await get_file_details(file_id)
                cover = None
                is_video = False
                if details:
                    if COVERX:
                        cover = details[0].cover if details[0].cover else None
                    is_video = details[0].file_type == 'video'
                btn = await stream_buttons(message.from_user.id, file_id)
                if is_video:
                    msg = await client.send_video(
                        chat_id=message.from_user.id,
                        video=file_id,
                        video_cover=cover,
                        protect_content=settings.get('file_secure', PROTECT_CONTENT),
                        reply_markup=InlineKeyboardMarkup(btn)
                    )
                else:
                    msg = await client.send_cached_media(
                        chat_id=message.from_user.id,
                        file_id=file_id,
                        protect_content=settings.get('file_secure', PROTECT_CONTENT),
                        reply_markup=InlineKeyboardMarkup(btn)
                    )

                filetype = msg.media
                file = getattr(msg, filetype.value)
                title = clean_filename(file.file_name)
                size=get_size(file.file_size)
                f_caption = f"<code>{title}</code>"
                settings = await get_settings(int(grp_id))
                DREAMX_CAPTION = settings.get('caption', CUSTOM_FILE_CAPTION)
                fallback_audio = get_doc_audio({"file_name": file.file_name, "caption": msg.caption or ""})
                f_caption = build_delivery_caption(DREAMX_CAPTION, title, size, "", fallback_audio)
                await msg.edit_caption(f_caption, reply_markup=InlineKeyboardMarkup(btn))
                k = await msg.reply(script.DEL_MSG.format(get_time(DELETE_TIME)), parse_mode=enums.ParseMode.HTML)
                await asyncio.sleep(DELETE_TIME)
                await msg.delete()
                await k.edit_text("✅ <b>Your file has been deleted to save server storage. Search again anytime!</b>")
                return
            except MediaEmpty:
                return await message.reply('⚠️ <b>This file is currently unavailable on Telegram. Please try again later.</b>')
            except Exception as e:
                logger.exception("Error in file details: %s", e)
                pass
            return await message.reply('❌ <b>No such file exists in the database!</b>')

        files = files_[0]
        title = clean_filename(files.file_name)
        size = get_size(files.file_size)
        cover = files.cover if files.cover else None
        f_caption = files.caption
        audio_info = get_doc_audio(files)
        settings = await get_settings(int(grp_id))
        DREAMX_CAPTION = settings.get('caption', CUSTOM_FILE_CAPTION)
        f_caption = build_delivery_caption(DREAMX_CAPTION, title, size, f_caption, audio_info)
        btn = await stream_buttons(message.from_user.id, file_id)
        if files.file_type == 'video':
            msg = await client.send_video(
                chat_id=message.from_user.id,
                video=file_id,
                caption=f_caption,
                video_cover=cover,
                protect_content=settings.get('file_secure', PROTECT_CONTENT),
                reply_markup=InlineKeyboardMarkup(btn)
            )
        else:
            msg = await client.send_cached_media(
                chat_id=message.from_user.id,
                file_id=file_id,
                caption=f_caption,
                protect_content=settings.get('file_secure', PROTECT_CONTENT),
                reply_markup=InlineKeyboardMarkup(btn)
            )
        
        k = await msg.reply(script.DEL_MSG.format(get_time(DELETE_TIME)), parse_mode=enums.ParseMode.HTML)
        await asyncio.sleep(DELETE_TIME)
        await msg.delete()
        await k.edit_text("✅ <b>Your file has been deleted to save server storage. Search again anytime!</b>")
        return
    except StopPropagation:
        raise
    except MediaEmpty:
        return await message.reply('⚠️ <b>This file is currently unavailable on Telegram. Please try again later.</b>')
    except Exception as e:
        logger.exception(f"Error In /start command - {e}")
        pass

async def stream_buttons(user_id: int, file_id: str):
    watch_dl = InlineKeyboardButton('⚡ Watch Online / Fast Download', callback_data=f'generate_stream_link:{file_id}', style=enums.ButtonStyle.PRIMARY)
    info_btn = InlineKeyboardButton('🎧 Audio & Subtitles', callback_data=f'extract_data:{file_id}')
    locked_watch = InlineKeyboardButton('🔒 Watch Online (Premium)', callback_data='prestream')
    locked_info = InlineKeyboardButton('🔒 Audio Info (Premium)', callback_data='prestream')
    join_btn = InlineKeyboardButton('📢 Tamil Movies Download', url=UPDATE_CHNL_LNK)

    if STREAM_MODE and not PREMIUM_STREAM_MODE:
        return [
            [watch_dl],
            [info_btn],
            [join_btn],
        ]
    elif STREAM_MODE and PREMIUM_STREAM_MODE:
        if not await db.has_premium_access(user_id):
            return [
                [locked_watch],
                [locked_info],
                [InlineKeyboardButton('💎 Unlock with Premium', callback_data='premium_info', style=enums.ButtonStyle.PRIMARY)],
                [join_btn],
            ]
        return [
            [watch_dl],
            [info_btn],
            [join_btn],
        ]
    else:
        return [[join_btn]]



@Client.on_message(filters.command('delete') & filters.user(ADMINS))
async def delete(client, message):
    """Delete file from database"""
    reply = message.reply_to_message
    if reply and reply.media:
        msg = await message.reply("Processing...⏳")
    else:
        await message.reply('Reply to file with /delete which you want to delete')
        return

    for file_type in ("document", "video", "audio"):
        media = getattr(reply, file_type, None)
        if media is not None:
            break
    else:
        await msg.edit('This is not supported file format')
        return
    
    file_id, file_ref = unpack_new_file_id(media.file_id)
    if await Media.count_documents({'file_id': file_id}):
        result = await Media.collection.delete_one({
            '_id': file_id,
        })
    else:
        result = await Media2.collection.delete_one({
            '_id': file_id,
        })
    if result.deleted_count:
        await msg.edit('File is successfully deleted from database ✅')
    else:
        file_name = re.sub(r"(_|\-|\.|\+)", " ", str(media.file_name))
        result = await Media.collection.delete_many({
            'file_name': file_name,
            'file_size': media.file_size,
            'mime_type': media.mime_type
            })
        if result.deleted_count:
            await msg.edit('File is successfully deleted from database ✅')
        else:
            result = await Media2.collection.delete_many({
                'file_name': file_name,
                'file_size': media.file_size,
                'mime_type': media.mime_type
            })
            if result.deleted_count:
                await msg.edit('File is successfully deleted from database')
            else:
                result = await Media.collection.delete_many({
                    'file_name': media.file_name,
                    'file_size': media.file_size,
                    'mime_type': media.mime_type
                })
                if result.deleted_count:
                    await msg.edit('File is successfully deleted from database ✅')
                else:
                    result = await Media2.collection.delete_many({
                        'file_name': media.file_name,
                        'file_size': media.file_size,
                        'mime_type': media.mime_type
                    })
                    if result.deleted_count:
                        await msg.edit('File is successfully deleted from database ✅')
                    else:
                        await msg.edit('File not found in database ❌')


@Client.on_message(filters.command('deleteall') & filters.user(ADMINS))
async def delete_all_index(client, message):
    await message.reply_text(
        'this will delete all your indexed files !\ndo you still want to continue ?',
        reply_markup=InlineKeyboardMarkup(
            [
                [
                    InlineKeyboardButton(
                        text="⚠️ yes ⚠️", callback_data="autofilter_delete", style=enums.ButtonStyle.DANGER
                    )
                ],
                [
                    InlineKeyboardButton(
                        text="❌ no ❌", callback_data="close_data"
                    )
                ],
            ]
        ),
    )

@Client.on_message(filters.command('settings'))
async def settings(client, message):
    user_id = message.from_user.id if message.from_user else None
    if not user_id:
        return await message.reply("you're anonymous admin.")
    chat_type = message.chat.type
    if chat_type in [enums.ChatType.GROUP, enums.ChatType.SUPERGROUP]:
        grp_id = message.chat.id
        if not await is_check_admin(client, grp_id, message.from_user.id):
            return await message.reply_text(script.NT_ADMIN_ALRT_TXT)
        await db.connect_group(grp_id, user_id)
        btn = [[
                InlineKeyboardButton("👤 open in private chat 👤", callback_data=f"opnsetpm#{grp_id}")
              ],[
                InlineKeyboardButton("👥 open here 👥", callback_data=f"opnsetgrp#{grp_id}")
              ]]
        await message.reply_text(
                text="<b>where do you want to open settings menu ? ⚙️</b>",
                reply_markup=InlineKeyboardMarkup(btn),
                link_preview_options=LinkPreviewOptions(is_disabled=True),
                parse_mode=enums.ParseMode.HTML
        )
    elif chat_type == enums.ChatType.PRIVATE:
        connected_groups = await db.get_connected_grps(user_id)
        if not connected_groups:
            return await message.reply_text("No Connected Groups Found .")
        group_list = []
        for group in connected_groups:
            try:
                Chat = await client.get_chat(group)
                group_list.append([ InlineKeyboardButton(text=Chat.title, callback_data=f"grp_pm#{Chat.id}") ])
            except Exception:
                pass
        await message.reply_text(
                    "⚠️ select the group whose settings you want to change.\n\n"
                    "if your group is not showing here,\n"
                    "use /reload in that group and it will appear here.",
                    reply_markup=InlineKeyboardMarkup(group_list)
                )

@Client.on_message(filters.command('reload'))
async def connect_group(client, message):
    user_id = message.from_user.id
    if message.chat.type in [enums.ChatType.GROUP, enums.ChatType.SUPERGROUP]:
        await db.connect_group(message.chat.id, user_id)
        await message.reply_text("Group Reloaded ✅ Now You Can Manage This Group From PM.")
    elif message.chat.type == enums.ChatType.PRIVATE:
        if len(message.command) < 2:
            await message.reply_text("Example: /reload 123456789")
            return
        try:
            group_id = int(message.command[1])
            if not await is_check_admin(client, group_id, user_id):
                await message.reply_text(script.NT_ADMIN_ALRT_TXT)
                return
            chat = await client.get_chat(group_id)
            await db.connect_group(group_id, user_id)
            await message.reply_text(f"Linked successfully ✅ {chat.title} to PM.")
        except Exception:
            await message.reply_text("Invalid group ID or error occurred.")

@Client.on_message(filters.command('set_template'))
async def save_template(client, message):
    sts = await message.reply("checking template...")
    user_id = message.from_user.id if message.from_user else None
    if not user_id:
        return await message.reply("you're anonymous admin.")

    if message.chat.type not in [enums.ChatType.GROUP, enums.ChatType.SUPERGROUP]:
        return await sts.edit("⚠️ use this command in a group chat.")

    group_id = message.chat.id
    title = message.chat.title
    if not await is_check_admin(client, group_id, user_id):
        await message.reply_text(script.NT_ADMIN_ALRT_TXT)
        return
    if len(message.command) < 2:
        return await sts.edit("⚠️ no template provided!")

    template = message.text.split(" ", 1)[1]
    await save_group_settings(group_id, 'template', template)
    await sts.edit(
        f"✅ successfully updated template for <code>{title}</code> to:\n\n{template}"
    )


# Must add REQST_CHANNEL and SUPPORT_CHAT_ID to use this feature
@Client.on_message((filters.command("request") | filters.regex(r"(?i)#request")) & filters.group)
async def requests(client, message):
    if message.chat.id != SUPPORT_CHAT_ID:
        return
    if not message.from_user:
        return await message.reply_text("<b>⚠️ unable to identify you.</b>")
    
    reporter = str(message.from_user.id)
    mention = message.from_user.mention

    if message.reply_to_message:
        target_msg = message.reply_to_message
        content = target_msg.text or target_msg.caption or ""
        msg_link = target_msg.link
    else:
        content = message.text or message.caption or ""
        content = re.sub(r"(?i)[#/]?request", "", content).strip()
        msg_link = message.link

    content = content.strip()
    if len(content) < 3:
        return await message.reply_text("<b>you must type about your request [minimum 3 characters]. requests can't be empty.</b>")
    
    reported_post: Message | None = None
    try:
        btn = [[
            InlineKeyboardButton('view request', url=msg_link),
            InlineKeyboardButton('show options', callback_data=f'show_option#{reporter}')
        ]]
        req_text = f"<b>📝 request : <u>{content}</u>\n\n📚 reported by : {mention}\n📖 reporter id : {reporter}\n\n</b>"
        warning_text = "<b>⚠️ request channel is not set.</b>"
        if REQST_CHANNEL is not None:
            try:
                reported_post = await client.send_message(chat_id=REQST_CHANNEL, text=req_text, reply_markup=InlineKeyboardMarkup(btn))
            except Exception:
                for admin in ADMINS:
                    await client.send_message(chat_id=admin, text=warning_text)
                    reported_post = await client.send_message(chat_id=admin, text=req_text, reply_markup=InlineKeyboardMarkup(btn))
        else:
            for admin in ADMINS:
                await client.send_message(chat_id=admin, text=warning_text)
                reported_post = await client.send_message(chat_id=admin, text=req_text, reply_markup=InlineKeyboardMarkup(btn))
    except Exception:
        logger.exception("Request failed")
        return await message.reply_text( "<b>⚠️ something went wrong. try again later.</b>")

    if reported_post and REQST_CHANNEL is not None:
        try:
            invite_link = REQUEST_INVITE_LINK_CACHE.get(REQST_CHANNEL)
            if not invite_link:
                try:
                    link = await client.create_chat_invite_link(int(REQST_CHANNEL))
                    invite_link = link.invite_link
                    REQUEST_INVITE_LINK_CACHE[REQST_CHANNEL] = invite_link
                except Exception:
                    logger.exception("Failed to create invite link")
                    invite_link = None
            if invite_link:
                btn = [[InlineKeyboardButton('join channel', url=invite_link)]]
                if getattr(reported_post, "link", None):
                    btn[0].append(InlineKeyboardButton('view request', url=reported_post.link))
                await message.reply_text("<b>your request has been added! please wait for some time.\n\njoin channel first & view request.</b>", reply_markup=InlineKeyboardMarkup(btn))
            else:
                await message.reply_text("<b>your request has been added! please wait for some time.</b>")
        except Exception:
            logger.exception("Failed to send request confirmation")
            await message.reply_text("<b>⚠️ something went wrong. try again later.</b>")

@Client.on_message(filters.command("send") & filters.user(ADMINS))
async def send_msg(client, message):
    if message.reply_to_message:
        parts = message.text.split(" ", 1)
        if len(parts) < 2:
            return await message.reply_text("<b>use this command as a reply to any message using the target chat id. for eg:  /send userid</b>")
        try:
            target_id = int(parts[1])
        except ValueError:
            target_id = parts[1]
        try:
            user = await client.get_users(target_id)
            if await db.is_user_exist(user.id):
                await message.reply_to_message.copy(int(user.id))
                await message.reply_text(f"<b>your message has been successfully sent to {user.mention}.</b>")
            else:
                await message.reply_text("<b>this user hasn't started this bot yet !</b>")
        except UserIsBlocked:
            await message.reply_text("<b>this user has blocked the bot !</b>")
        except PeerIdInvalid:
            await message.reply_text("<b>invalid user id, or the bot hasn't met this user yet !</b>")
        except InputUserDeactivated:
            await message.reply_text("<b>this user account is deleted / deactivated !</b>")
        except Exception as e:
            await message.reply_text(f"<b>Error: {e}</b>")
    else:
        await message.reply_text("<b>use this command as a reply to any message using the target chat id. for eg:  /send userid</b>")

@Client.on_message(filters.command("deletefiles") & filters.user(ADMINS))
async def deletemultiplefiles(client, message):
    chat_type = message.chat.type
    if chat_type != enums.ChatType.PRIVATE:
        return await message.reply_text(f"<b>Hey {message.from_user.mention}, This command won't work in groups. It only works on my PM !</b>")

    try:
        keyword = message.text.split(" ", 1)[1]
    except Exception:
        return await message.reply_text(f"<b>Hey {message.from_user.mention}, Give me a keyword along with the command to delete files.</b>")
    k = await client.send_message(chat_id=message.chat.id, text=f"<b>Fetching Files for your query {keyword} on DB... Please wait...</b>")
    files, total = await get_bad_files(keyword)
    total = len(files)
    if total == 0:
        await k.edit_text(f"<b>No files found for your query {keyword} !</b>")
        await asyncio.sleep(DELETE_TIME)
        await k.delete()
        return
    await k.delete()
    btn = [[
       InlineKeyboardButton("⚠️ Yes, Continue ! ⚠️", callback_data=f"killfilesdq#{keyword}")
       ],[
       InlineKeyboardButton("❌ No, Abort operation ! ❌", callback_data="close_data", style=enums.ButtonStyle.DANGER)
    ]]
    await message.reply_text(
        text=f"<b>Found {total} files for your query {keyword} !\n\nDo you want to delete?</b>",
        reply_markup=InlineKeyboardMarkup(btn),
        parse_mode=enums.ParseMode.HTML
    )


@Client.on_callback_query(filters.regex("topsearch"))
async def topsearch_callback(client, callback_query):
    def is_alphanumeric(string):
        return bool(re.match('^[a-zA-Z0-9 ]*$', string))

    limit = 20
    top_messages = await mdb.get_top_messages(limit)
    seen_messages = set()
    truncated_messages = []
    for msg in top_messages:
        msg_lower = msg.lower()
        if msg_lower not in seen_messages and is_alphanumeric(msg):
            seen_messages.add(msg_lower)
            if len(msg) > 35:
                truncated_messages.append(msg[:32] + "...")
            else:
                truncated_messages.append(msg)
    keyboard = [truncated_messages[i:i+2] for i in range(0, len(truncated_messages), 2)]
    reply_markup = ReplyKeyboardMarkup(
        keyboard,
        one_time_keyboard=True,
        resize_keyboard=True,
        placeholder="Most searches of the day"
    )
    await callback_query.message.reply_text(
        "<b>Top Searches Of The Day 👇</b>",
        reply_markup=reply_markup
    )
    await callback_query.answer()

@Client.on_message(filters.command('top_search'))
async def top(_, message):
    def is_alphanumeric(string):
        return bool(re.match('^[a-zA-Z0-9 ]*$', string))
    try:
        limit = int(message.command[1])
    except (IndexError, ValueError):
        limit = 20
    top_messages = await mdb.get_top_messages(limit)
    seen_messages = set()
    truncated_messages = []
    for msg in top_messages:
        msg_lower = msg.lower()
        if msg_lower not in seen_messages and is_alphanumeric(msg):
            seen_messages.add(msg_lower)
            if len(msg) > 35:
                truncated_messages.append(msg[:32] + "...")
            else:
                truncated_messages.append(msg)
    keyboard = [truncated_messages[i:i+2] for i in range(0, len(truncated_messages), 2)]
    reply_markup = ReplyKeyboardMarkup(
        keyboard,
        one_time_keyboard=True,
        resize_keyboard=True,
        placeholder="Most searches of the day"
    )
    await message.reply_text(
        "<b>Top Searches Of The Day 👇</b>",
        reply_markup=reply_markup
    )

@Client.on_message(filters.command('trendlist'))
async def trendlist(client, message):
    def is_alphanumeric(string):
        return bool(re.match('^[a-zA-Z0-9 ]*$', string))
    limit = 31
    if len(message.command) > 1:
        try:
            limit = int(message.command[1])
        except ValueError:
            await message.reply_text(
                "Invalid number format.\nPlease provide a valid number after the /trendlist command."
            )
            return
    try:
        top_messages = await mdb.get_top_messages(limit)
    except Exception as e:
        await message.reply_text(f"Error retrieving messages: {str(e)}")
        return

    if not top_messages:
        await message.reply_text("No top messages found.")
        return
    seen_messages = set()
    truncated_messages = []

    for msg in top_messages:
        msg_lower = msg.lower()
        if msg_lower not in seen_messages and is_alphanumeric(msg):
            seen_messages.add(msg_lower)
            truncated_messages.append(msg[:32] + '...' if len(msg) > 35 else msg)

    if not truncated_messages:
        await message.reply_text("No valid top messages found.")
        return
    formatted_list = "\n".join([f"{i+1}. <b>{msg}</b>" for i, msg in enumerate(truncated_messages)])
    additional_message = (
        "⚡️ All the results above come from what users have searched for. "
        "They're shown to you exactly as they were searched, "
        "without any changes by the owner."
    )
    formatted_list += f"\n\n{additional_message}"
    reply_text = f"<b>Top {len(truncated_messages)} Tranding of the day 👇:</b>\n\n{formatted_list}"
    await message.reply_text(reply_text)

@Client.on_message(filters.private & filters.command("pm_search") & filters.user(ADMINS))
async def set_pm_search(client, message):
    bot_id = client.me.id
    try:
        option = message.text.split(" ", 1)[1].strip().lower()
        enable_status = option in ['on', 'true']
    except (IndexError, ValueError):
        await message.reply_text("<b>💔 Invalid option. Please send 'on' or 'off' after the command..</b>")
        return
    try:
        await db.update_pm_search_status(bot_id, enable_status)
        response_text = (
            "<b> pm search enabled ✅</b>" if enable_status
            else "<b> pm search disabled ❌</b>"
        )
        await message.reply_text(response_text)
    except Exception as e:
        logger.error(f"Error in set_pm_search: {e}")
        await message.reply_text(f"<b>❗ An error occurred: {e}</b>")

@Client.on_message(filters.private & filters.command("movie_update") & filters.user(ADMINS))
async def set_movie_update_notification(client, message):
    bot_id = client.me.id
    try:
        option = message.text.split(" ", 1)[1].strip().lower()
        enable_status = option in ['on', 'true']
    except (IndexError, ValueError):
        await message.reply_text("<b>💔 Invalid option. Please send 'on' or 'off' after the command.</b>")
        return
    try:
        await db.update_movie_update_status(bot_id, enable_status)
        response_text = (
            "<b>movie update notification enabled ✅</b>" if enable_status
            else "<b>movie update notification disabled ❌</b>"
        )
        await message.reply_text(response_text)
    except Exception as e:
        logger.error(f"Error in set_movie_update_notification: {e}")
        await message.reply_text(f"<b>❗ An error occurred: {e}</b>")

@Client.on_message(filters.command("restart") & filters.user(ADMINS))
async def stop_button(client, message):
    msg = await client.send_message(text="<b><i>bot is restarting</i></b>", chat_id=message.chat.id)
    await asyncio.sleep(3)
    await msg.edit("<b><i><u>bot is restarted</u> ✅</i></b>")
    os.execl(sys.executable, sys.executable, *sys.argv)

@Client.on_message(filters.command("del_msg") & filters.user(ADMINS))
async def del_msg(client, message):
    confirm_markup = InlineKeyboardMarkup([[
        InlineKeyboardButton("Yes", callback_data="confirm_del_yes"),
        InlineKeyboardButton("No", callback_data="confirm_del_no")
    ]])
    sent_message = await message.reply_text(
        "⚠️ Are you sure you want to clear the updates channel list ?\n\n do you still want to continue ?",
        reply_markup=confirm_markup
    )
    await asyncio.sleep(60)
    try:
        await sent_message.delete()
    except Exception as e:
        logger.error("Error deleting the message: %s", e)

@Client.on_callback_query(filters.regex('^confirm_del_'))
async def confirmation_handler(client, callback_query):
    action = callback_query.data.split("_")[-1]
    if action == "yes":
        await db.delete_all_msg()
        await callback_query.message.edit_text('🧹 updates channel list has been cleared successfully ✅')
    elif action == "no":
        await callback_query.message.delete()
    await callback_query.answer()

@Client.on_message(filters.command('set_caption'))
async def save_caption(client, message):
    chat_type = message.chat.type
    if chat_type not in [enums.ChatType.GROUP, enums.ChatType.SUPERGROUP]:
        return await message.reply_text("<b>use this command in group...</b>")
    grp_id = message.chat.id
    title = message.chat.title
    if not await is_check_admin(client, grp_id, message.from_user.id):
        return await message.reply_text(script.NT_ADMIN_ALRT_TXT)
    try:
        invite_link = await client.export_chat_invite_link(grp_id)
    except Exception:
        invite_link = "No Link Available"
    try:
        caption = message.text.split(" ", 1)[1]
    except Exception:
        return await message.reply_text("<code>give me a caption along with it.\n\nexample -\n\nfor file name send <code>{file_name}</code>\nfor file size send <code>{file_size}</code>\nfor audio list send <code>{audio}</code>\n\n<code>/set_caption {file_name}\n🔊 {audio}</code></code>")
    await save_group_settings(grp_id, 'caption', caption)
    await message.reply_text(f"successfully changed caption for {title}\n\ncaption - {caption}", link_preview_options=LinkPreviewOptions(is_disabled=True))
    await client.send_message(LOG_CHANNEL, f"#Set_Caption\n\ngroup name : {title}\n\ngroup id: {grp_id}\ninvite link : {invite_link}\n\nupdated by : {message.from_user.username}")


@Client.on_message(filters.command("update_audio") & filters.user(ADMINS))
async def update_audio_backfill(client, message):
    """Backfill stored audio languages from captions for already-indexed files."""
    msg = await message.reply_text("⏳ Backfilling audio info from captions for existing files...")
    last_sent = {"t": 0.0}

    async def _progress(stats):
        now = asyncio.get_running_loop().time()
        if now - last_sent["t"] >= 3:
            last_sent["t"] = now
            try:
                await msg.edit_text(
                    f"⏳ Processing... scanned {stats['scanned']} files, "
                    f"{stats['with_audio']} with audio info found."
                )
            except Exception:
                pass

    try:
        stats = await backfill_audio_fields(progress_cb=_progress)
        await msg.edit_text(
            f"✅ <b>Audio update complete!</b>\n\n"
            f"• Total existing files scanned: <b>{stats['scanned']}</b>\n"
            f"• Files with audio list found: <b>{stats['with_audio']}</b>\n\n"
            f"Users can now search by language (e.g. <code>tamil</code>, <code>telugu</code>, <code>dude tamil</code>) "
            f"and the audio list will be shown when sending files.",
            parse_mode=enums.ParseMode.HTML
        )
    except Exception as e:
        logger.exception("Audio backfill failed: %s", e)
        await msg.edit_text(f"❌ Audio backfill failed: {e}")


@Client.on_message(filters.command(["set_tutorial", "set_tutorial_2", "set_tutorial_3"]))
async def set_tutorial(client, message: Message):
    grp_id = message.chat.id
    title = message.chat.title
    chat_type = message.chat.type
    if chat_type not in [enums.ChatType.GROUP, enums.ChatType.SUPERGROUP]:
        return await message.reply_text(
            f"<b>use this command in group...\n\nGroup Name: {title}\nGroup ID: {grp_id}</b>"
        )
    if not await is_check_admin(client, grp_id, message.from_user.id):
        return await message.reply_text(script.NT_ADMIN_ALRT_TXT)

    try:
        tutorial_link = message.text.split(" ", 1)[1]
    except IndexError:
        return await message.reply_text(
            f"<b>command incomplete !!\n\nuse like this -</b>\n\n"
            f"<code>/{message.command[0]} https://t.me/tamilmoviesdownloadtorrent</code>"
        )
    if message.command[0] == "set_tutorial":
        tutorial_key = "tutorial"
    else:
        tutorial_key = f"tutorial_{message.command[0].split('_', 2)[2]}"

    await save_group_settings(grp_id, tutorial_key, tutorial_link)
    invite_link = await client.export_chat_invite_link(grp_id)
    await message.reply_text(
        f"<b>successfully changed {tutorial_key.replace('_', ' ').title()} for {title}</b>\n\n"
        f"link - {tutorial_link}",
        link_preview_options=LinkPreviewOptions(is_disabled=True)
    )
    await client.send_message(
        LOG_CHANNEL,
        f"#Set_{tutorial_key.title()}_Video\n\n"
        f"group name : {title}\n"
        f"group id : {grp_id}\n"
        f"invite link : {invite_link}\n"
        f"updated by : {message.from_user.mention()}"
    )


async def handle_shortner_command(c, m, shortner_key, api_key, log_prefix, fallback_url, fallback_api):
    grp_id = m.chat.id
    if not await is_check_admin(c, grp_id, m.from_user.id):
        return await m.reply_text(script.NT_ADMIN_ALRT_TXT)
    if len(m.command) != 3:
        return await m.reply(
            f"<b>use this command like -\n\n`/{m.command[0]} your-shortener-domain.com your_api_key_here`</b>"
        )
    sts = await m.reply("<b>♻️ checking...</b>")
    await asyncio.sleep(1.2)
    await sts.delete()
    if m.chat.type not in [enums.ChatType.GROUP, enums.ChatType.SUPERGROUP]:
        return await m.reply_text("<b>use this command in group...</b>")
    custom_flag = 'custom_shortner' if shortner_key == 'shortner' else f'custom_{shortner_key}'
    try:
        URL = m.command[1]
        API = m.command[2]
        await save_group_settings(grp_id, shortner_key, URL)
        await save_group_settings(grp_id, api_key, API)
        await save_group_settings(grp_id, custom_flag, True)
        await m.reply_text(f"<b><u>✅ shortner added</u>\n\nsite - `{URL}`\napi - `{API}`</b>")
        user_id = m.from_user.id
        user_info = f"@{m.from_user.username}" if m.from_user.username else f"{m.from_user.mention}"
        link = (await c.get_chat(m.chat.id)).invite_link
        grp_link = f"[{m.chat.title}]({link})"
        log_message = (
            f"#{log_prefix}\n\nname - {user_info}\n\nid - `{user_id}`"
            f"\n\nsite - {URL}\n\napi - `{API}`"
            f"\n\ngroup - {grp_link}\ngroup id - `{grp_id}`"
        )
        await c.send_message(LOG_CHANNEL, log_message, link_preview_options=LinkPreviewOptions(is_disabled=True))
    except Exception as e:
        await save_group_settings(grp_id, shortner_key, fallback_url)
        await save_group_settings(grp_id, api_key, fallback_api)
        await save_group_settings(grp_id, custom_flag, False)
        await m.reply_text(
            f"<b><u>💢 error occured!</u>\n\n"
            f"default shortner applied\n"
            f"if you want to change try a valid site and api key.\n\n"
            f"like:\n\n`/{m.command[0]} your-shortener-domain.com your_api_key_here`\n\n"
            f"💔 error - <code>{e}</code></b>"
        )

@Client.on_message(filters.command('set_shortner'))
async def set_shortner(c, m):
    await handle_shortner_command(c, m, 'shortner', 'api', 'New_Shortner_Set_For_1st_Verify', SHORTENER_WEBSITE, SHORTENER_API)

@Client.on_message(filters.command('set_shortner_2'))
async def set_shortner_2(c, m):
    await handle_shortner_command(c, m, 'shortner_two', 'api_two', 'New_Shortner_Set_For_2nd_Verify', SHORTENER_WEBSITE2, SHORTENER_API2)

@Client.on_message(filters.command('set_shortner_3'))
async def set_shortner_3(c, m):
    await handle_shortner_command(c, m, 'shortner_three', 'api_three', 'New_Shortner_Set_For_3rd_Verify', SHORTENER_WEBSITE3, SHORTENER_API3)

@Client.on_message(filters.command('set_log_channel'))
async def set_log(client, message):
    grp_id = message.chat.id
    title = message.chat.title
    if not await is_check_admin(client, grp_id, message.from_user.id):
        return await message.reply_text(script.NT_ADMIN_ALRT_TXT)
    if len(message.text.split()) == 1:
        await message.reply("<b>use this command like this - \n\n`/set_log_channel -100******`</b>")
        return
    sts = await message.reply("<b>♻️ checking...</b>")
    await asyncio.sleep(1.2)
    await sts.delete()
    chat_type = message.chat.type
    if chat_type not in [enums.ChatType.GROUP, enums.ChatType.SUPERGROUP]:
        return await message.reply_text("<b>use this command in group...</b>")
    try:
        log = int(message.text.split(" ", 1)[1])
    except IndexError:
        return await message.reply_text("<b><u>invaild format!!</u>\n\nuse like this - `/set_log_channel -100xxxxxxxx`</b>")
    except ValueError:
        return await message.reply_text('<b>make sure id is integer...</b>')
    try:
        t = await client.send_message(chat_id=log, text="<b>hey what's up!!</b>")
        await asyncio.sleep(3)
        await t.delete()
    except Exception as e:
        return await message.reply_text(f'<b><u>😐 make sure this bot admin in that channel...</u>\n\n💔 error - <code>{e}</code></b>')
    await save_group_settings(grp_id, 'log', log)
    await message.reply_text(f"<b>✅ successfully set your log channel for {title}\n\nid - `{log}`</b>", link_preview_options=LinkPreviewOptions(is_disabled=True))
    user_id = message.from_user.id
    user_info = f"@{message.from_user.username}" if message.from_user.username else f"{message.from_user.mention}"
    link = (await client.get_chat(message.chat.id)).invite_link
    grp_link = f"[{message.chat.title}]({link})"
    log_message = f"#New_Log_Channel_Set\n\nname - {user_info}\n\nid - `{user_id}`\n\nlog channel id - `{log}`\ngroup link - `{grp_link}`\n\ngroup id : `{grp_id}`"
    await client.send_message(LOG_CHANNEL, log_message, link_preview_options=LinkPreviewOptions(is_disabled=True)) 


@Client.on_message(filters.command('set_time'))
async def set_time(client, message):
    chat_type = message.chat.type
    if chat_type not in [enums.ChatType.GROUP, enums.ChatType.SUPERGROUP]:
        return await message.reply_text("<b>use this command in group...</b>")       
    grp_id = message.chat.id
    title = message.chat.title
    invite_link = await client.export_chat_invite_link(grp_id)
    if not await is_check_admin(client, grp_id, message.from_user.id):
        return await message.reply_text(script.NT_ADMIN_ALRT_TXT)
    try:
        time = int(message.text.split(" ", 1)[1])
    except Exception:
        return await message.reply_text("<b>command incomplete\n\nuse this command like this - <code>/set_time 600</code> [ time must be in seconds ]</b>")   
    await save_group_settings(grp_id, 'verify_time', time)
    await message.reply_text(f"<b>✅️ successfully set 2nd verify time for {title}\n\ntime - <code>{time}</code></b>")
    await client.send_message(LOG_CHANNEL, f"#Set_2nd_Verify_Time\n\ngroup name : {title}\n\ngroup id : {grp_id}\n\ninvite link : {invite_link}\n\nupdated by : {message.from_user.username}")
@Client.on_message(filters.command('set_time_2'))
async def set_time_2(client, message):
    chat_type = message.chat.type
    if chat_type not in [enums.ChatType.GROUP, enums.ChatType.SUPERGROUP]:
        return await message.reply_text("<b>use this command in group...</b>")       
    grp_id = message.chat.id
    title = message.chat.title
    invite_link = await client.export_chat_invite_link(grp_id)
    if not await is_check_admin(client, grp_id, message.from_user.id):
        return await message.reply_text(script.NT_ADMIN_ALRT_TXT)
    try:
        time = int(message.text.split(" ", 1)[1])
    except Exception:
        return await message.reply_text("<b>command incomplete\n\nuse this command like this - <code>/set_time 3600</code> [ time must be in seconds ]</b>")   
    await save_group_settings(grp_id, 'third_verify_time', time)
    await message.reply_text(f"<b>✅️ succESsfully set 3rd verify time for {title}\n\ntime - <code>{time}</code></b>")
    await client.send_message(LOG_CHANNEL, f"#Set_3rd_Verify_Time\n\ngroup name : {title}\n\ngroup id : {grp_id}\n\ninvite link : {invite_link}\n\nupdated by : {message.from_user.username}")


@Client.on_message(filters.command('details'))
async def all_settings(client, message):
    if message.chat.type not in [enums.ChatType.GROUP, enums.ChatType.SUPERGROUP]:
        return await message.reply_text("<b>use this command in group...</b>")
    grp_id = message.chat.id
    title = message.chat.title
    if not await is_check_admin(client, grp_id, message.from_user.id):
        return await message.reply_text(script.NT_ADMIN_ALRT_TXT)
    try:
        settings = await get_settings(grp_id)
    except Exception as e:
        return await message.reply_text(f"<b>⚠️ error fetching settings:</b>\n<code>{e}</code>")
    text = generate_settings_text(settings, title)
    btn = [
        [InlineKeyboardButton("♻️ reset settings", callback_data=f"reset_group_{grp_id}")],
        [InlineKeyboardButton("🚫 close", callback_data="close_data", style=enums.ButtonStyle.DANGER)]
    ]
    dlt = await message.reply_text(text, reply_markup=InlineKeyboardMarkup(btn), link_preview_options=LinkPreviewOptions(is_disabled=True))
    await asyncio.sleep(300)
    await dlt.delete()

@Client.on_callback_query(filters.regex(r"^reset_group_(\-\d+)$"))
async def reset_group_callback(client, callback_query):
    grp_id = int(callback_query.matches[0].group(1))
    user_id = callback_query.from_user.id
    if not await is_check_admin(client, grp_id, user_id):
        return await callback_query.answer(script.NT_ADMIN_ALRT_TXT, show_alert=True)
    await callback_query.answer("♻️ resetting settings...")
    defaults = {
        'shortner': SHORTENER_WEBSITE,
        'api': SHORTENER_API,
        'shortner_two': SHORTENER_WEBSITE2,
        'api_two': SHORTENER_API2,
        'shortner_three': SHORTENER_WEBSITE3,
        'api_three': SHORTENER_API3,
        'custom_shortner': False,
        'custom_shortner_two': False,
        'custom_shortner_three': False,
        'verify_time': TWO_VERIFY_GAP,
        'third_verify_time': THREE_VERIFY_GAP,
        'template': IMDB_TEMPLATE,
        'tutorial': TUTORIAL,
        'tutorial_2': TUTORIAL_2,
        'tutorial_3': TUTORIAL_3,
        'caption': CUSTOM_FILE_CAPTION,
        'log': LOG_CHANNEL,
        'is_verify': IS_VERIFY,
        'fsub': AUTH_CHANNELS
    }
    current = await get_settings(grp_id)
    if current == defaults:
        return await callback_query.answer("✅ settings already default.", show_alert=True)
    for key, value in defaults.items():
        await save_group_settings(grp_id, key, value)
    updated = await get_settings(grp_id)
    title = callback_query.message.chat.title
    text = generate_settings_text(updated, title, reset_done=True)
    buttons = [
        [InlineKeyboardButton("♻️ reset settings", callback_data=f"reset_group_{grp_id}")],
        [InlineKeyboardButton("🚫 close", callback_data="close_data", style=enums.ButtonStyle.DANGER)]
    ]
    await callback_query.message.edit_text(text, reply_markup=InlineKeyboardMarkup(buttons), link_preview_options=LinkPreviewOptions(is_disabled=True))

@Client.on_message(filters.command("verify") & filters.user(ADMINS))
async def verify(client, message):
    try:
        chat_type = message.chat.type
        if chat_type == enums.ChatType.PRIVATE:
            return await message.reply_text("this command works only in groups!")
        if chat_type in [enums.ChatType.GROUP, enums.ChatType.SUPERGROUP]:
            grpid = message.chat.id
            command_text = message.text.split(' ')[1] if len(message.text.split(' ')) > 1 else None
            if command_text == "off":
                await save_group_settings(grpid, 'is_verify', False)
                return await message.reply_text("✓ verify successfully disabled.")
            elif command_text == "on":
                await save_group_settings(grpid, 'is_verify', True)
                return await message.reply_text("✗ verify successfully enabled.")
            else:
                return await message.reply_text("hi, to enable verify, use <code>/verify on</code> and to disable verify, use <code>/verify off</code>.")
    except Exception as e:
        logger.error("Error: %s", e)
        await message.reply_text(f"Error: {e}")

@Client.on_message(filters.command('set_fsub'))
async def set_fsub(client, message):
    try:
        userid = message.from_user.id if message.from_user else None
        if not userid:
            return await message.reply("<b>You are Anonymous admin you can't use this command !</b>")
        if message.chat.type not in [enums.ChatType.GROUP, enums.ChatType.SUPERGROUP]:
            return await message.reply_text("this command can only be used in groups")
        grp_id = message.chat.id
        title = message.chat.title
        if not await is_check_admin(client, grp_id, userid):
            return await message.reply_text(script.NT_ADMIN_ALRT_TXT)
        args = message.text.split(maxsplit=1)
        if len(args) < 2:
            return await message.reply_text(
                "command incomplete!\n\n"
                "can add multiple channels separated by spaces. like: /set_fsub id1 id2 id3\n"
            )
        option = args[1].strip()
        try:
            fsub_ids = [int(x) for x in option.split()]
        except ValueError:
            return await message.reply_text('make sure all ids are integers.')
        if len(fsub_ids) > 5:
            return await message.reply_text("maximum 5 channels allowed.")
        channels = "channels:\n"
        channel_titles = []
        for id in fsub_ids:
            try:
                chat = await client.get_chat(id)
            except Exception as e:
                return await message.reply_text(
                    f"{id} is invalid!\nmake sure this bot is admin in that channel.\n\nError - {e}"
                )
            if chat.type != enums.ChatType.CHANNEL:
                return await message.reply_text(f"{id} is not a channel.")
            channel_titles.append(f"{chat.title} (`{id}`)")
            channels += f'{chat.title}\n'
        await save_group_settings(grp_id, 'fsub', fsub_ids)
        await message.reply_text(f"successfully set fsub channel(s) for {title} to\n\n{channels}")
        mention = message.from_user.mention if message.from_user else "Unknown"
        await client.send_message(
            LOG_CHANNEL,
            f"#Fsub_Channel_set\n\n"
            f"user - {mention} set the force channel(s) for {title}:\n\n"
            f"fsub channel(s):\n" + '\n'.join(channel_titles)
        )
    except Exception as e:
        err_text = f"⚠️ Error in set_fSub :\n{e}"
        logger.error(err_text)
        await client.send_message(LOG_CHANNEL, err_text)

@Client.on_message(filters.private & filters.command("resetallgroup") & filters.user(ADMINS))
async def reset_all_settings(client, message):
    try:
        reset_count = await db.dreamx_reset_settings()
        await message.reply_text(
            f"<b>successfully deleted settings for  <code>{reset_count}</code> groups. default values will be used ✅</b>"
        )
    except Exception as e:
        logger.error("reset_all_settings: %s", e)
        await message.reply_text(
            "<b>🚫 An error occurred while resetting group settings.\nPlease try again later.</b>"
        )

@Client.on_message(filters.command("trial_reset"))
async def reset_trial(client, message):
    user_id = message.from_user.id
    if user_id not in ADMINS:
        await message.reply("you don't have any permission to use this command.")
        return
    try:
        if len(message.command) > 1:
            target_user_id = int(message.command[1])
            updated_count = await db.reset_free_trial(target_user_id)
            message_text = f"successfully reset free trail for users {target_user_id}." if updated_count else f"user {target_user_id} not found or don't claim free trail yet."
        else:
            updated_count = await db.reset_free_trial()
            message_text = f"successfully reset free trail for {updated_count} users."
        await message.reply_text(message_text)
    except Exception as e:
        await message.reply_text(f"An error occurred: {e}")


@Client.on_message(filters.command('remove_fsub'))
async def remove_fsub(client, message):
    try:
        user = message.from_user
        if not user:
            return await message.reply("you are anonymous admin — you can't use this command!")
        if message.chat.type not in [enums.ChatType.GROUP, enums.ChatType.SUPERGROUP]:
            return await message.reply_text("this command can only be used in groups.")
        grp_id = message.chat.id
        title = message.chat.title
        if not await is_check_admin(client, grp_id, user.id):
            return await message.reply_text(script.NT_ADMIN_ALRT_TXT)
        args = message.text.split(maxsplit=1)
        if len(args) < 2:
            return await message.reply_text(
                "usage:\n"
                "• /remove_fsub all → remove all fsub channels\n"
                "• /remove_fsub id1 id2 ... → remove specific channel ids"
            )
        option = args[1].strip()
        settings = await get_settings(grp_id)
        cr_fsubs = settings.get("fsub", []) if settings else []
        if not cr_fsubs:
            return await message.reply_text("no fsub channels are set for this group.")
        if option.lower() == "all":
            await save_group_settings(grp_id, 'fsub', [])
            await message.reply_text(f"✅ all fsub channels removed for {title}")
            return await client.send_message(
                LOG_CHANNEL,
                f"#fsub_removed\n\n👤 {user.mention} removed all fsub channels for {title}."
            )
        try:
            remove_ids = [int(x) for x in option.split()]
        except ValueError:
            return await message.reply_text("make sure all ids are valid integers.")

        new_fsubs = [cid for cid in cr_fsubs if cid not in remove_ids]
        r_id = [cid for cid in cr_fsubs if cid in remove_ids]
        if not r_id:
            return await message.reply_text("none of the given ids were found in the current fsub list.")
        await save_group_settings(grp_id, 'fsub', new_fsubs)
        r_t = []
        for cid in r_id:
            try:
                chat = await client.get_chat(cid)
                r_t.append(f"• {chat.title} ({cid})")
            except Exception:
                r_t.append(f"• unknown ({cid})")

        await message.reply_text(
            f"✅ removed {len(r_id)} fsub channel(s) from {title}:\n" +
            "\n".join(r_t)
        )
        await client.send_message(
            LOG_CHANNEL,
            f"#fsub_channel_removed\n\n👤 {user.mention} removed fsub channel(s) from {title}:\n" +
            "\n".join(r_t)
        )
    except Exception as e:
        logger.error("remove_fsub: %s", e)
        await message.reply_text(f"⚠️ an error occurred: {e}")

@Client.on_message(filters.command('clean_groups') & filters.user(ADMINS))
async def clean_groups_handler(client, message):
    msg = await message.reply('Cleaning groups... This may take a while.')
    deleted_count = 0
    total_groups = await db.total_chat_count()
    processed = 0
    batch_size = 100
    chats = await db.get_all_chats()
    async for chat in chats:
        try:
            processed += 1
            chat_id = chat['id']
            try:
                await client.get_chat_member(chat_id, client.me.id)
            except FloodWait as e:
                await asyncio.sleep(e.value)
                try:
                    await client.get_chat_member(chat_id, client.me.id)
                except (UserNotParticipant, PeerIdInvalid, ChannelInvalid):
                    await db.delete_chat(chat_id)
                    deleted_count += 1
                except Exception:
                    pass
            except (UserNotParticipant, PeerIdInvalid, ChannelInvalid):
                await db.delete_chat(chat_id)
                deleted_count += 1
            except Exception as e:
                logger.error("Error checking chat %s: %s", chat_id, e)
                pass
            if processed % batch_size == 0:
                try:
                    await msg.edit(f'Progress: {processed}/{total_groups}\nDeleted: {deleted_count}')
                    await asyncio.sleep(2)
                except FloodWait as e:
                    await asyncio.sleep(e.value)
                    await msg.edit(f'Progress: {processed}/{total_groups}\nDeleted: {deleted_count}')
        except Exception as e:
            logger.error("Error in clean_groups loop: %s", e)
    await msg.edit(f'**Clean Groups Complete**\n\nTotal Processed: {processed}\nDeleted: {deleted_count}')
