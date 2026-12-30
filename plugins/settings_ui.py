import logging
import html
import asyncio
from pyrogram import Client, filters, enums
from pyrogram.types import LinkPreviewOptions, InlineKeyboardMarkup, InlineKeyboardButton
from pyrogram.errors import MessageNotModified, FloodWait
from info import IS_VERIFY, LOG_CHANNEL, CUSTOM_FILE_CAPTION
from utils import get_settings, save_group_settings, delete_group_setting, is_check_admin
from database.users_chats_db import db

logger = logging.getLogger(__name__)

async def get_invite_link(client, grp_id):
    try:
        return await client.export_chat_invite_link(int(grp_id))
    except Exception:
        try:
            chat = await client.get_chat(int(grp_id))
            return chat.invite_link or "None"
        except Exception:
            return "None"

@Client.on_callback_query(filters.regex(r'^verification_setgs'))
async def handle_verification_menu(client, query):
    grp_id = query.data.split("#")[-1]
    user_id = query.from_user.id if query.from_user else None
    if not await is_check_admin(client, int(grp_id), user_id):
        return await query.answer("You must be a group admin to use this!", show_alert=True)

    settings = await get_settings(int(grp_id))
    is_verified = settings.get('is_verify', IS_VERIFY)
    verified_str = "on" if is_verified else "off"

    btn = [[
        InlineKeyboardButton('turn off' if is_verified else 'turn on', callback_data=f'toggleverify#is_verify#{is_verified}#{grp_id}'),
    ],[
        InlineKeyboardButton('shortner', callback_data=f'changeshortner#{grp_id}'),
    ],[
        InlineKeyboardButton('verification gap', callback_data=f'changetime#{grp_id}'),
    ],[
        InlineKeyboardButton('tutorial', callback_data=f'changetutorial#{grp_id}')
    ],[
        InlineKeyboardButton('« Back', callback_data=f'grp_pm#{grp_id}')
    ]]

    text = (
        "<b>⚙️ Advanced Settings — Verification & Shorteners</b>\n\n"
        "<blockquote><i>Customize shortener websites, APIs and verification intervals for your group.</i></blockquote>\n"
        f"✅ <b>Verification Status:</b> {verified_str}"
    )

    try:
        await query.message.edit(text, reply_markup=InlineKeyboardMarkup(btn))
    except FloodWait as fw:
        await asyncio.sleep(fw.value)
        await query.message.edit(text, reply_markup=InlineKeyboardMarkup(btn))
    except MessageNotModified:
        pass

@Client.on_callback_query(filters.regex(r'^log_setgs'))
async def handle_log_channel_menu(client, query):
    _, grp_id = query.data.split("#")
    user_id = query.from_user.id if query.from_user else None
    if not await is_check_admin(client, int(grp_id), user_id):
        return await query.answer("You must be a group admin to use this!", show_alert=True)

    settings = await get_settings(int(grp_id))
    log_channel_id = settings.get('log')
    log_display = f"<code>{log_channel_id}</code>" if log_channel_id else "not set"

    btn = [[
        InlineKeyboardButton('📝 Change Log', callback_data=f'changelog#{grp_id}'),
        InlineKeyboardButton('🗑 Remove Log', callback_data=f'removelog#{grp_id}', style=enums.ButtonStyle.DANGER),
    ],[
        InlineKeyboardButton('« Back', callback_data=f'grp_pm#{grp_id}')
    ]]

    text = (
        "<b>📝 Advanced Settings — Log Channel</b>\n\n"
        "<blockquote><i>Set a private log channel to track verification and file activity in this group.</i></blockquote>\n"
        f"📝 <b>Log Channel:</b> {log_display}"
    )
    try:
        await query.message.edit(text, reply_markup=InlineKeyboardMarkup(btn))
    except FloodWait as fw:
        await asyncio.sleep(fw.value)
        await query.message.edit(text, reply_markup=InlineKeyboardMarkup(btn))
    except MessageNotModified:
        pass

@Client.on_callback_query(filters.regex(r'^fsub_setgs'))
async def handle_forcesub_menu(client, query):
    _, grp_id = query.data.split("#")
    user_id = query.from_user.id if query.from_user else None
    if not await is_check_admin(client, int(grp_id), user_id):
        return await query.answer("You must be a group admin to use this!", show_alert=True)

    settings = await get_settings(int(grp_id))
    fsub_list = settings.get('fsub') or settings.get('fsub_id')
    if fsub_list and isinstance(fsub_list, list):
         fsub_str = "\n".join([f"<code>{id}</code>" for id in fsub_list])
    elif fsub_list:
         fsub_str = f"<code>{fsub_list}</code>"
    else:
         fsub_str = "not set"

    btn = [[
        InlineKeyboardButton('➕ Set Force Sub', callback_data=f'set_fsub_ui#{grp_id}'),
        InlineKeyboardButton('🗑 Remove FSub', callback_data=f'remove_fsub_ui#{grp_id}', style=enums.ButtonStyle.DANGER),
    ],[
        InlineKeyboardButton('« Back', callback_data=f'grp_pm#{grp_id}')
    ]]

    text = (
        "<b>🚫 Advanced Settings — Force Subscribe</b>\n\n"
        "<blockquote><i>Require users to join your channel(s) before downloading files from your group.</i></blockquote>\n"
        f"🚫 <b>Force Subscribe Channels:</b>\n{fsub_str}"
    )
    try:
        await query.message.edit(text, reply_markup=InlineKeyboardMarkup(btn))
    except FloodWait as fw:
        await asyncio.sleep(fw.value)
        await query.message.edit(text, reply_markup=InlineKeyboardMarkup(btn))
    except MessageNotModified:
        pass

@Client.on_callback_query(filters.regex(r'^caption_setgs'))
async def handle_custom_caption_menu(client, query):
    _, grp_id = query.data.split("#")
    user_id = query.from_user.id if query.from_user else None
    if not await is_check_admin(client, int(grp_id), user_id):
        return await query.answer("You must be a group admin to use this!", show_alert=True)

    settings = await get_settings(int(grp_id))
    caption = settings.get('caption', CUSTOM_FILE_CAPTION)
    caption_text = f"<code>{html.escape(str(caption))}</code>" if caption else "Not Set"

    btn = [[
        InlineKeyboardButton('📂 Set Caption', callback_data=f'changecaption#{grp_id}'),
        InlineKeyboardButton('🗑 Remove Caption', callback_data=f'removecaption#{grp_id}', style=enums.ButtonStyle.DANGER)
    ],[
        InlineKeyboardButton('« Back', callback_data=f'grp_pm#{grp_id}')
    ]]

    text = (
        "<b>📂 Advanced Settings — Custom Caption</b>\n\n"
        "<blockquote><i>Set a custom file caption template for this group. Supported placeholders: <code>{file_name}</code>, <code>{file_size}</code>, <code>{audio}</code>, <code>{file_caption}</code></i></blockquote>\n"
        f"📂 <b>Current Caption:</b>\n{caption_text}"
    )
    try:
        await query.message.edit(text, reply_markup=InlineKeyboardMarkup(btn))
    except FloodWait as fw:
        await asyncio.sleep(fw.value)
        await query.message.edit(text, reply_markup=InlineKeyboardMarkup(btn))
    except MessageNotModified:
        pass

@Client.on_callback_query(filters.regex(r'^removelog'))
async def remove_log(client, query):
    _, grp_id = query.data.split("#")
    user_id = query.from_user.id if query.from_user else None
    if not await is_check_admin(client, int(grp_id), user_id):
        return await query.answer("You must be a group admin to use this!", show_alert=True)
    await delete_group_setting(int(grp_id), 'log')
    await query.answer("log channel removed!", show_alert=True)
    query.data = f'log_setgs#{grp_id}'
    await handle_log_channel_menu(client, query)

@Client.on_callback_query(filters.regex(r'^set_fsub_ui'))
async def set_fsub_ui(client, query):
    _, grp_id = query.data.split("#")
    user_id = query.from_user.id if query.from_user else None
    if not await is_check_admin(client, int(grp_id), user_id):
        return await query.answer("You must be a group admin to use this!", show_alert=True)
    await query.answer()

    m = await query.message.reply("<b>send channel id to set as fsub channel (ex: -100xxxxxxx) or <code>/cancel</code></b>")

    try:
        msg = await client.listen(chat_id=query.message.chat.id, user_id=user_id)
        if not msg.text:
            await m.delete()
            await query.message.reply("<b>⚠️ error: please send text only.</b>")
            return
        if msg.text == "/cancel":
            await m.delete()
            await handle_forcesub_menu(client, query)
            return

        try:
            channel_id = int(msg.text)
        except ValueError:
             await m.delete()
             await query.message.reply('<b>make sure the id is an integer.</b>')
             return

        try:
            chat = await client.get_chat(channel_id)
        except Exception:
            await m.delete()
            return await query.message.reply(f"<b><code>{channel_id}</code> is invalid. make sure bot is admin in that channel</b>")

        if chat.type != enums.ChatType.CHANNEL:
            await m.delete()
            return await query.message.reply(f"<b><code>{channel_id}</code> this is not channel.</b>")

        settings = await get_settings(int(grp_id))
        current_fsub = settings.get('fsub_id', [])
        if not isinstance(current_fsub, list):
             if current_fsub:
                 current_fsub = [current_fsub]
             else:
                 current_fsub = []
        if channel_id not in current_fsub:
            current_fsub.append(channel_id)

        await save_group_settings(int(grp_id), 'fsub_id', current_fsub)
        await m.delete()
        await msg.delete()

        btn = [[InlineKeyboardButton('« Back', callback_data=f'fsub_setgs#{grp_id}')]]
        try:
            await query.message.edit(f"<b>successfully set force sub channel for group\n\nchannel name - {chat.title}\nid - <code>{channel_id}</code></b>", reply_markup=InlineKeyboardMarkup(btn))
        except FloodWait as fw:
            await asyncio.sleep(fw.value)
            await query.message.edit(f"<b>successfully set force sub channel for group\n\nchannel name - {chat.title}\nid - <code>{channel_id}</code></b>", reply_markup=InlineKeyboardMarkup(btn))
        except MessageNotModified:
            pass
    except Exception as e:
        logger.error(e)
        await query.message.reply(f"error: {e}")

@Client.on_callback_query(filters.regex(r'^remove_fsub_ui'))
async def remove_fsub_ui(client, query):
     _, grp_id = query.data.split("#")
     user_id = query.from_user.id if query.from_user else None
     if not await is_check_admin(client, int(grp_id), user_id):
        return await query.answer("You must be a group admin to use this!", show_alert=True)
     await delete_group_setting(int(grp_id), 'fsub_id')
     await query.answer("force sub removed!", show_alert=True)
     query.data = f'fsub_setgs#{grp_id}'
     await handle_forcesub_menu(client, query)

@Client.on_callback_query(filters.regex(r'^changelog'))
async def change_log(client, query):
    grp_id = query.data.split("#")[1]
    user_id = query.from_user.id if query.from_user else None
    if not await is_check_admin(client, int(grp_id), user_id):
        return await query.answer("You must be a group admin to use this!", show_alert=True)
    await query.answer()
    chat = await client.get_chat(int(grp_id))
    invite_link = await get_invite_link(client, grp_id)
    settings = await get_settings(int(grp_id))
    log_channel_id = settings.get('log')
    log_display = f"<code>{log_channel_id}</code>" if log_channel_id else "not set"
    try:
        await query.message.edit(f'<b>📌 details of log channel.\n\nlog channel: {log_display}.</b>')
    except FloodWait as fw:
        await asyncio.sleep(fw.value)
        await query.message.edit(f'<b>📌 details of log channel.\n\nlog channel: {log_display}.</b>')
    except MessageNotModified:
        pass

    m = await query.message.reply("<b>send new log channel id ( example: -100123569303) or use <code>/cancel</code> to cancel the process</b>")
    while True:
        log_msg = await client.listen(chat_id=query.message.chat.id, user_id=user_id)
        if not log_msg.text:
            await query.message.reply("<b>⚠️ text only! please send a channel id.</b>")
            continue
        if log_msg.text == "/cancel":
            await m.delete()
            await handle_log_channel_menu(client, query)
            return
        if log_msg.text.startswith("-100") and log_msg.text[4:].isdigit() and len(log_msg.text) >= 10:
            try:
                int(log_msg.text)
                break
            except ValueError:
                await query.message.reply("<b>invalid channel id! must be a number starting with -100 (example: -100123456789)</b>")
        else:
            await query.message.reply("<b>invalid channel id! must be a number starting with -100 (example: -100123456789)</b>")
    try:
        await m.delete()
        await log_msg.delete()
    except Exception:
        pass
    await save_group_settings(int(grp_id), 'log', int(log_msg.text))
    try: 
        await client.send_message(LOG_CHANNEL, f"#Set_Log_Channel\n\ngroup name : {chat.title}\n\ngroup id: {grp_id}\ninvite link : {invite_link}\n\nupdated by : {query.from_user.username or query.from_user.mention}")
    except Exception as e:
        logger.error(e)
    btn = [
        [InlineKeyboardButton('« Back', callback_data=f'log_setgs#{grp_id}')]
    ]
    try:
        await query.message.edit(f"<b>successfully updated log channel value ✅\nlog channel: <code>{log_msg.text}</code></b>", reply_markup=InlineKeyboardMarkup(btn))
    except FloodWait as fw:
        await asyncio.sleep(fw.value)
        await query.message.edit(f"<b>successfully updated log channel value ✅\nlog channel: <code>{log_msg.text}</code></b>", reply_markup=InlineKeyboardMarkup(btn))
    except MessageNotModified:
        pass

@Client.on_callback_query(filters.regex(r'^removecaption'))
async def remove_caption(client, query):
    _, grp_id = query.data.split("#")
    user_id = query.from_user.id if query.from_user else None
    if not await is_check_admin(client, int(grp_id), user_id):
        return await query.answer("You must be a group admin to use this!", show_alert=True)
    await delete_group_setting(int(grp_id), 'caption')
    await query.answer("caption removed!", show_alert=True)
    query.data = f'caption_setgs#{grp_id}'
    await handle_custom_caption_menu(client, query)

@Client.on_callback_query(filters.regex(r'^changecaption'))
async def change_caption(client, query):
    grp_id = query.data.split("#")[1]
    user_id = query.from_user.id if query.from_user else None
    if not await is_check_admin(client, int(grp_id), user_id):
        return await query.answer("You must be a group admin to use this!", show_alert=True)
    await query.answer()
    chat = await client.get_chat(int(grp_id))
    invite_link = await get_invite_link(client, grp_id)
    title = chat.title
    settings = await get_settings(int(grp_id))
    current_caption = settings.get('caption')
    caption_text = f"<code>{current_caption}</code>" if current_caption else "not set"

    try:
        await query.message.edit(f'<b>📌 details of custom caption.\n\ncustom caption: {caption_text}.</b>')
    except FloodWait as fw:
        await asyncio.sleep(fw.value)
        await query.message.edit(f'<b>📌 details of custom caption.\n\ncustom caption: {caption_text}.</b>')
    except MessageNotModified:
        pass

    m = await query.message.reply("<b>send new custom caption\n\ncaption format:\nfile name -<code>{file_name}</code>\nfile caption - <code>{file_caption}</code>\n<code>file size - {file_size}</code>\n\nor use <code>/cancel</code> to cancel the process</b>")
    caption_msg = await client.listen(chat_id=query.message.chat.id, user_id=user_id)
    if not caption_msg.text:
        await m.delete()
        await query.message.reply("<b>⚠️ text only! please send a text message.</b>")
        return
    if caption_msg.text == "/cancel":
        await m.delete()
        await handle_custom_caption_menu(client, query)
        return
    await m.delete()
    await caption_msg.delete()
    await save_group_settings(int(grp_id), 'caption', caption_msg.text)
    try: 
        await client.send_message(LOG_CHANNEL, f"#Set_Caption\n\ngroup name : {title}\n\ngroup id: {grp_id}\ninvite link : {invite_link}\n\nupdated by : {query.from_user.username or query.from_user.mention}")
    except Exception as e:
        logger.error(e)
    btn = [
        [InlineKeyboardButton('« Back', callback_data=f'caption_setgs#{grp_id}')]
    ]
    try:
        await query.message.edit(f"<b>successfully updated custom caption values ✅\n\ncustom caption: <code>{caption_msg.text}</code></b>", reply_markup=InlineKeyboardMarkup(btn))
    except FloodWait as fw:
        await asyncio.sleep(fw.value)
        await query.message.edit(f"<b>successfully updated custom caption values ✅\n\ncustom caption: <code>{caption_msg.text}</code></b>", reply_markup=InlineKeyboardMarkup(btn))
    except MessageNotModified:
        pass

@Client.on_callback_query(filters.regex(r'^toggleverify'))
async def toggle_verify(client, query):
    _, set_type, status, grp_id = query.data.split("#")
    user_id = query.from_user.id if query.from_user else None
    if not await is_check_admin(client, int(grp_id), user_id):
        return await query.answer("You must be a group admin to use this!", show_alert=True)
    new_status = not (status == "True")
    await save_group_settings(int(grp_id), set_type, new_status)
    await query.answer("verification status changed ✅")

    # Reload verification settings menu
    await handle_verification_menu(client, query)

@Client.on_callback_query(filters.regex(r'^changeshortner'))
async def change_shortener(client, query):
    _, grp_id = query.data.split("#")
    user_id = query.from_user.id if query.from_user else None
    if not await is_check_admin(client, int(grp_id), user_id):
        return await query.answer("You must be a group admin to use this!", show_alert=True)
    btn = [
        [InlineKeyboardButton('shortner 1', callback_data=f'shortner_menu#1#{grp_id}')],
        [InlineKeyboardButton('shortner 2', callback_data=f'shortner_menu#2#{grp_id}')],
        [InlineKeyboardButton('shortner 3', callback_data=f'shortner_menu#3#{grp_id}')],
        [InlineKeyboardButton('« Back', callback_data=f'verification_setgs#{grp_id}')]
    ]
    try:
        await query.message.edit("<b>choose shortner to manage:</b>", reply_markup=InlineKeyboardMarkup(btn))
    except FloodWait as fw:
        await asyncio.sleep(fw.value)
        await query.message.edit("<b>choose shortner to manage:</b>", reply_markup=InlineKeyboardMarkup(btn))
    except MessageNotModified:
        pass

@Client.on_callback_query(filters.regex(r'^shortner_menu'))
async def shortener_menu_handler(client, query):
    _, num, grp_id = query.data.split("#")
    user_id = query.from_user.id if query.from_user else None
    if not await is_check_admin(client, int(grp_id), user_id):
        return await query.answer("You must be a group admin to use this!", show_alert=True)

    settings = await get_settings(int(grp_id))
    suffix = "" if num == "1" else f"_{'two' if num == '2' else 'three'}"
    current_url = settings.get(f'shortner{suffix}')
    current_api = settings.get(f'api{suffix}')

    text = f"<b>shortener {num} settings:</b>\n\n🌐 domain: {current_url or 'not set'}\n🔗 api: {current_api or 'not set'}"

    set_text = "set"

    btn = [
        [InlineKeyboardButton(set_text, callback_data=f'set_verify{num}#{grp_id}')],
        [InlineKeyboardButton('remove', callback_data=f'rm_verify{num}#{grp_id}')],
        [InlineKeyboardButton('« Back', callback_data=f'changeshortner#{grp_id}')]
    ]
    try:
        await query.message.edit(text, reply_markup=InlineKeyboardMarkup(btn))
    except FloodWait as fw:
        await asyncio.sleep(fw.value)
        await query.message.edit(text, reply_markup=InlineKeyboardMarkup(btn))
    except MessageNotModified:
        pass

@Client.on_callback_query(filters.regex(r'^rm_verify'))
async def remove_shortener(client, query):
    shortner_num = query.data.split("#")[0][-1]
    grp_id = query.data.split("#")[1]
    user_id = query.from_user.id if query.from_user else None
    if not await is_check_admin(client, int(grp_id), user_id):
        return await query.answer("You must be a group admin to use this!", show_alert=True)
    suffix = "" if shortner_num == "1" else f"_{'two' if shortner_num == '2' else 'three'}"
    await delete_group_setting(int(grp_id), f'shortner{suffix}')
    await delete_group_setting(int(grp_id), f'api{suffix}')
    await query.answer(f"shortener {shortner_num} removed!", show_alert=True)
    query.data = f'shortner_menu#{shortner_num}#{grp_id}'
    await shortener_menu_handler(client, query)

@Client.on_callback_query(filters.regex(r'^set_verify'))
async def set_shortener(client, query):
    shortner_num = query.data.split("#")[0][-1]
    grp_id = query.data.split("#")[1]
    user_id = query.from_user.id if query.from_user else None
    if not await is_check_admin(client, int(grp_id), user_id):
        return await query.answer("You must be a group admin to use this!", show_alert=True)
    await query.answer()
    settings = await get_settings(int(grp_id))
    suffix = "" if shortner_num == "1" else f"_{'two' if shortner_num == '2' else 'three'}"
    current_url = settings.get(f'shortner{suffix}', "you didn't set and value so using default values")
    current_api = settings.get(f'api{suffix}', "you didn't set and value so using default values")

    # Set query.data for back handling
    query.data = f'shortner_menu#{shortner_num}#{grp_id}'

    try:
        await query.message.edit(f"<b>📌 details of shortner {shortner_num}:\n🌐 website: <code>{current_url}</code>\n🔗 api: <code>{current_api}</code></b>")
    except FloodWait as fw:
        await asyncio.sleep(fw.value)
        await query.message.edit(f"<b>📌 details of shortner {shortner_num}:\n🌐 website: <code>{current_url}</code>\n🔗 api: <code>{current_api}</code></b>")
    except MessageNotModified:
        pass

    m = await query.message.reply("<b>send new shortner website (http:// ya https:// se start hona chahie) or use <code>/cancel</code> to cancel the process</b>")
    while True:
        url_msg = await client.listen(chat_id=query.message.chat.id, user_id=user_id)
        if not url_msg.text:
            await query.message.reply("<b>⚠️ text only! please send a url.</b>")
            continue
        if url_msg.text == "/cancel":
            await m.delete()
            await shortener_menu_handler(client, query)
            return
        if not (url_msg.text.startswith("http://") or url_msg.text.startswith("https://")):
            await query.message.reply("<b>⚠️ invalid url! http:// ya https:// se start karo.</b>")
            continue
        break
    await m.delete()
    await url_msg.delete()
    n = await query.message.reply("<b>now send shortner api or use <code>/cancel</code> to cancel the process</b>")
    while True:
        key_msg = await client.listen(chat_id=query.message.chat.id, user_id=user_id)
        if not key_msg.text:
            await query.message.reply("<b>⚠️ text only! please send an api key.</b>")
            continue
        if key_msg.text == "/cancel":
            await n.delete()
            await shortener_menu_handler(client, query)
            return
        break
    await n.delete()
    await key_msg.delete()
    await save_group_settings(int(grp_id), f'shortner{suffix}', url_msg.text)
    await save_group_settings(int(grp_id), f'api{suffix}', key_msg.text)
    invite_link = await get_invite_link(client, grp_id)
    log_message = f"#New_Shortner_Set\n\n shortner no - {shortner_num}\ngroup link - `{invite_link}`\n\ngroup id : `{grp_id}`\nadded by - `{user_id}`\nshortner site - {url_msg.text}\nshortner api - `{key_msg.text}`"
    try: 
        await client.send_message(LOG_CHANNEL, log_message, link_preview_options=LinkPreviewOptions(is_disabled=True))
    except Exception as e:
        logger.error(e)

    btn = [
        [InlineKeyboardButton('« Back', callback_data=f'shortner_menu#{shortner_num}#{grp_id}')]
    ]
    try:
        await query.message.edit(f"<b>successfully updated shortner {shortner_num} values ✅\n\nwebsite: <code>{url_msg.text}</code>\napi: <code>{key_msg.text}</code></b>", reply_markup=InlineKeyboardMarkup(btn))
    except FloodWait as fw:
        await asyncio.sleep(fw.value)
        await query.message.edit(f"<b>successfully updated shortner {shortner_num} values ✅\n\nwebsite: <code>{url_msg.text}</code>\napi: <code>{key_msg.text}</code></b>", reply_markup=InlineKeyboardMarkup(btn))
    except MessageNotModified:
        pass

@Client.on_callback_query(filters.regex(r'^changetime'))
async def change_time(client, query):
    _, grp_id = query.data.split("#")
    user_id = query.from_user.id if query.from_user else None
    if not await is_check_admin(client, int(grp_id), user_id):
        return await query.answer("You must be a group admin to use this!", show_alert=True)
    btn = [
        [InlineKeyboardButton('time 1', callback_data=f'time_menu#1#{grp_id}')],
        [InlineKeyboardButton('time 2', callback_data=f'time_menu#2#{grp_id}')],
        [InlineKeyboardButton('« Back', callback_data=f'verification_setgs#{grp_id}')]
    ]
    try:
        await query.message.edit("<b>choose verification time to manage:</b>", reply_markup=InlineKeyboardMarkup(btn))
    except FloodWait as fw:
        await asyncio.sleep(fw.value)
        await query.message.edit("<b>choose verification time to manage:</b>", reply_markup=InlineKeyboardMarkup(btn))
    except MessageNotModified:
        pass

@Client.on_callback_query(filters.regex(r'^time_menu'))
async def time_menu_handler(client, query):
    _, num, grp_id = query.data.split("#")
    user_id = query.from_user.id if query.from_user else None
    if not await is_check_admin(client, int(grp_id), user_id):
        return await query.answer("You must be a group admin to use this!", show_alert=True)

    settings = await get_settings(int(grp_id))
    # Mapping: 1->verify_time (old 2nd), 2->third_verify_time (old 3rd)
    if num == "1":
        key = "verify_time"
    elif num == "2":
        key = "third_verify_time"
    else:
        return await query.answer("Invalid Time Selection")

    val = settings.get(key)
    set_text = "set"

    btn = [
        [InlineKeyboardButton(set_text, callback_data=f'set_time{num}#{grp_id}')],
        [InlineKeyboardButton('remove', callback_data=f'rm_time{num}#{grp_id}')],
        [InlineKeyboardButton('« Back', callback_data=f'changetime#{grp_id}')]
    ]
    try:
        await query.message.edit(f"<b>⏰ time {num} settings:</b>\n\n⏱️ value: {val or 'not set'}", reply_markup=InlineKeyboardMarkup(btn))
    except FloodWait as fw:
        await asyncio.sleep(fw.value)
        await query.message.edit(f"<b>⏰ time {num} settings:</b>\n\n⏱️ value: {val or 'not set'}", reply_markup=InlineKeyboardMarkup(btn))
    except MessageNotModified:
        pass

@Client.on_callback_query(filters.regex(r'^rm_time'))
async def remove_time(client, query):
    time_num = query.data.split("#")[0][-1]
    grp_id = query.data.split("#")[1]
    user_id = query.from_user.id if query.from_user else None
    if not await is_check_admin(client, int(grp_id), user_id):
        return await query.answer("You must be a group admin to use this!", show_alert=True)

    if time_num == "1":
        key = "verify_time"
    elif time_num == "2":
        key = "third_verify_time"
    else:
        return await query.answer("Invalid Time Selection")

    await delete_group_setting(int(grp_id), key)
    await query.answer(f"time {time_num} removed!", show_alert=True)

    query.data = f'time_menu#{time_num}#{grp_id}'
    await time_menu_handler(client, query)

@Client.on_callback_query(filters.regex(r'^set_time'))
async def set_time(client, query):
    time_num = query.data.split("#")[0][-1]
    grp_id = query.data.split("#")[1]
    user_id = query.from_user.id if query.from_user else None
    if not await is_check_admin(client, int(grp_id), user_id):
        return await query.answer("You must be a group admin to use this!", show_alert=True)
    await query.answer()

    settings = await get_settings(int(grp_id))
    if time_num == "1":
        key = "verify_time"
    elif time_num == "2":
        key = "third_verify_time"
    else:
        return await query.answer("Invalid Time Selection")

    current_time = settings.get(key, 'not set')
    query.data = f'time_menu#{time_num}#{grp_id}'

    try:
        await query.message.edit(f"<b>📌 details of {time_num} verification time:\n\n⏱️ verification time: {current_time}</b>")
    except FloodWait as fw:
        await asyncio.sleep(fw.value)
        await query.message.edit(f"<b>📌 details of {time_num} verification time:\n\n⏱️ verification time: {current_time}</b>")
    except MessageNotModified:
        pass

    m = await query.message.reply("<b>send new verification time (in seconds) or use <code>/cancel</code> to cancel the process.</b>")
    while True:
        time_msg = await client.listen(chat_id=query.message.chat.id, user_id=user_id)
        if not time_msg.text:
            await query.message.reply("<b>⚠️ text only! please send a number.</b>")
            continue
        if time_msg.text == "/cancel":
            await m.delete()
            await time_menu_handler(client, query)
            return
        if time_msg.text.isdigit() and int(time_msg.text) > 0:
            break
        else:
            await query.message.reply("<b>invalid time! must be a positive number (example: 60)</b>")
    await m.delete()
    await time_msg.delete()
    await save_group_settings(int(grp_id), key, int(time_msg.text))
    invite_link = await get_invite_link(client, grp_id)
    log_message = f"#New_Time_Set\n\n time no - {time_num}\ngroup link - `{invite_link}`\n\ngroup id : `{grp_id}`\nadded by - `{user_id}`\ntime - {time_msg.text}"
    try:
        await client.send_message(LOG_CHANNEL, log_message, link_preview_options=LinkPreviewOptions(is_disabled=True))
    except Exception as e:
        logger.error(e)

    btn = [
        [InlineKeyboardButton('« Back', callback_data=f'time_menu#{time_num}#{grp_id}')]
    ]
    try:
        await query.message.edit(f"<b>{time_num} verification time update successfully ✅\n\nverification time: {time_msg.text}</b>", reply_markup=InlineKeyboardMarkup(btn))
    except FloodWait as fw:
        await asyncio.sleep(fw.value)
        await query.message.edit(f"<b>{time_num} verification time update successfully ✅\n\nverification time: {time_msg.text}</b>", reply_markup=InlineKeyboardMarkup(btn))
    except MessageNotModified:
        pass

@Client.on_callback_query(filters.regex(r'^changetutorial'))
async def change_tutorial(client, query):
    _, grp_id = query.data.split("#")
    user_id = query.from_user.id if query.from_user else None
    if not await is_check_admin(client, int(grp_id), user_id):
        return await query.answer("You must be a group admin to use this!", show_alert=True)
    btn = [
        [InlineKeyboardButton('tutorial 1', callback_data=f'tutorial_menu#1#{grp_id}')],
        [InlineKeyboardButton('tutorial 2', callback_data=f'tutorial_menu#2#{grp_id}')],
        [InlineKeyboardButton('tutorial 3', callback_data=f'tutorial_menu#3#{grp_id}')],
        [InlineKeyboardButton('« Back', callback_data=f'verification_setgs#{grp_id}')]
    ]
    try:
        await query.message.edit("<b>choose tutorial to manage:</b>", reply_markup=InlineKeyboardMarkup(btn))
    except FloodWait as fw:
        await asyncio.sleep(fw.value)
        await query.message.edit("<b>choose tutorial to manage:</b>", reply_markup=InlineKeyboardMarkup(btn))
    except MessageNotModified:
        pass

@Client.on_callback_query(filters.regex(r'^tutorial_menu'))
async def tutorial_menu_handler(client, query):
    _, num, grp_id = query.data.split("#")
    user_id = query.from_user.id if query.from_user else None
    if not await is_check_admin(client, int(grp_id), user_id):
        return await query.answer("You must be a group admin to use this!", show_alert=True)

    settings = await get_settings(int(grp_id))
    suffix = "" if num == "1" else f"_{'2' if num == '2' else '3'}"
    val = settings.get(f'tutorial{suffix}')
    set_text = "set"

    btn = [
        [InlineKeyboardButton(set_text, callback_data=f'set_tutorial{num}#{grp_id}')],
        [InlineKeyboardButton('remove', callback_data=f'rm_tutorial{num}#{grp_id}')],
        [InlineKeyboardButton('« Back', callback_data=f'changetutorial#{grp_id}')]
    ]
    try:
        await query.message.edit(f"<b>📹 tutorial {num} settings:</b>\n\n🔗 value: {val or 'not set'}", reply_markup=InlineKeyboardMarkup(btn))
    except FloodWait as fw:
        await asyncio.sleep(fw.value)
        await query.message.edit(f"<b>📹 tutorial {num} settings:</b>\n\n🔗 value: {val or 'not set'}", reply_markup=InlineKeyboardMarkup(btn))
    except MessageNotModified:
        pass

@Client.on_callback_query(filters.regex(r'^rm_tutorial'))
async def remove_tutorial(client, query):
    tutorial_num = query.data.split("#")[0][-1]
    grp_id = query.data.split("#")[1]
    user_id = query.from_user.id if query.from_user else None
    if not await is_check_admin(client, int(grp_id), user_id):
        return await query.answer("You must be a group admin to use this!", show_alert=True)

    suffix = "" if tutorial_num == "1" else f"_{'2' if tutorial_num == '2' else '3'}"
    await delete_group_setting(int(grp_id), f'tutorial{suffix}')
    await query.answer(f"tutorial {tutorial_num} removed!", show_alert=True)
    query.data = f'tutorial_menu#{tutorial_num}#{grp_id}'
    await tutorial_menu_handler(client, query)

@Client.on_callback_query(filters.regex(r'^set_tutorial'))
async def set_tutorial(client, query):
    tutorial_num = query.data.split("#")[0][-1]
    grp_id = query.data.split("#")[1]
    user_id = query.from_user.id if query.from_user else None
    if not await is_check_admin(client, int(grp_id), user_id):
        return await query.answer("You must be a group admin to use this!", show_alert=True)
    await query.answer()
    settings = await get_settings(int(grp_id))
    suffix = "" if tutorial_num == "1" else f"_{'2' if tutorial_num == '2' else '3'}"
    tutorial_url = settings.get(f'tutorial{suffix}', "you didn't set and value so using default values")
    query.data = f'tutorial_menu#{tutorial_num}#{grp_id}'

    try:
        await query.message.edit(f"<b>📌 details of tutorial {tutorial_num}:\n\n🔗 tutorial url: {tutorial_url}.</b>")
    except FloodWait as fw:
        await asyncio.sleep(fw.value)
        await query.message.edit(f"<b>📌 details of tutorial {tutorial_num}:\n\n🔗 tutorial url: {tutorial_url}.</b>")
    except MessageNotModified:
        pass

    m = await query.message.reply("<b>send new tutorial url (http:// ya https:// se start hona chahie) or use <code>/cancel</code> to cancel the process</b>")
    while True:
        tutorial_msg = await client.listen(chat_id=query.message.chat.id, user_id=user_id)
        if not tutorial_msg.text:
            await query.message.reply("<b>⚠️ text only! please send a url.</b>")
            continue
        if tutorial_msg.text == "/cancel":
            await m.delete()
            await tutorial_menu_handler(client, query)
            return
        if not (tutorial_msg.text.startswith("http://") or tutorial_msg.text.startswith("https://")):
            await query.message.reply("<b>⚠️ invalid url! http:// ya https:// se start karo.</b>")
            continue
        break
    await m.delete()
    await tutorial_msg.delete()
    await save_group_settings(int(grp_id), f'tutorial{suffix}', tutorial_msg.text)
    invite_link = await get_invite_link(client, grp_id)
    log_message = f"#New_Tutorial_Set\n\n tutorial no - {tutorial_num}\ngroup link - `{invite_link}`\n\ngroup id : `{grp_id}`\nadded by - `{user_id}`\ntutorial - {tutorial_msg.text}"
    try:
        await client.send_message(LOG_CHANNEL, log_message, link_preview_options=LinkPreviewOptions(is_disabled=True))
    except Exception as e:
        logger.error(e)

    btn = [
        [InlineKeyboardButton('« Back', callback_data=f'tutorial_menu#{tutorial_num}#{grp_id}')]
    ]
    try:
        await query.message.edit(f"<b>successfully updated tutorial {tutorial_num} values ✅\n\ntutorial url: {tutorial_msg.text}</b>", reply_markup=InlineKeyboardMarkup(btn))
    except FloodWait as fw:
        await asyncio.sleep(fw.value)
        await query.message.edit(f"<b>successfully updated tutorial {tutorial_num} values ✅\n\ntutorial url: {tutorial_msg.text}</b>", reply_markup=InlineKeyboardMarkup(btn))
    except MessageNotModified:
        pass

@Client.on_callback_query(filters.regex(r"^delete_group_check"))
async def prompt_group_deletion(client, query):
    try:
        _, grp_id = query.data.split("#")
        userid = query.from_user.id
        if not await is_check_admin(client, int(grp_id), userid):
            await query.answer("<b>need to be admin to use this ✅.</b>", show_alert=True)
            return

        buttons = [
            [
                InlineKeyboardButton('yes, delete', callback_data=f'delete_group#{grp_id}', style=enums.ButtonStyle.DANGER),  
                InlineKeyboardButton('cancel', callback_data=f'grp_pm#{grp_id}')
            ]
        ]
        await query.message.edit_text(
            "<b>⚠️ are you sure you want to delete this group from database? the bot will also leave the group.</b>",
            reply_markup=InlineKeyboardMarkup(buttons),
            parse_mode=enums.ParseMode.HTML
        )
    except FloodWait as fw:
        await asyncio.sleep(fw.value)
    except Exception as e:
        logger.error(f"Callback Error - {e}")
        await query.answer("An error occurred!", show_alert=True)

@Client.on_callback_query(filters.regex(r"^delete_group#"))
async def process_group_deletion(client, query):
    try:
        try:
            _, grp_id = query.data.split("#")
        except ValueError:
            return
        userid = query.from_user.id
        if not await is_check_admin(client, int(grp_id), userid):
            await query.answer("<b>need to be admin to use this ✅.</b>", show_alert=True)
            return
        await db.delete_chat(int(grp_id))
        await query.answer("group deleted successfully ✅", show_alert=True)
        await query.message.edit_text("<b>✅ group deleted from database and bot left the group.</b>")
        try:
            await client.leave_chat(int(grp_id))
        except Exception as e:
            logger.error(f"Error leaving group {grp_id}: {e}")
    except FloodWait as fw:
        await asyncio.sleep(fw.value)
    except Exception as e:
        logger.error(f"Callback Error - {e}")
        await query.answer("An error occurred!", show_alert=True)


