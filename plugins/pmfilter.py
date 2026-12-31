import logging
from utils import LimitedDict, get_random_mix_id, get_size, is_subscribed, is_req_subscribed, group_setting_buttons, get_poster, get_posterx, temp, get_settings, save_group_settings, get_cap, imdb, is_check_admin, extract_request_content, clean_filename, generate_season_variations, clean_search_text, get_settings_text
from rapidfuzz import process
from dreamxbotz.util.file_properties import get_name, get_hash
from urllib.parse import quote_plus

from database.ia_filterdb import Media, Media2, get_search_results, get_bad_files
from database.config_db import mdb
from pyrogram.errors import MessageIdInvalid, UserIsBlocked, MessageNotModified, PeerIdInvalid, MessageDeleteForbidden, InputUserDeactivated
from pyrogram import Client, filters, enums
from pyrogram.types import LinkPreviewOptions, InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery, InputMediaPhoto, WebAppInfo, CopyTextButton
from dreamxbotz.util.webapp import get_telegram_webapp_url
from info import (
    ADMINS, AUTH_CHANNELS, AUTH_REQ_CHANNELS, BIN_CHANNEL, BTN_FILES_PER_PAGE, DELETE_TIME,
    EMOJI_MODE, GRP_LNK, LANDSCAPE_POSTER, LANGUAGES, LOG_CHANNEL, MAX_B_TN, MSG_ALRT,
    MULTIPLE_DB, NO_RESULTS_MSG, NO_RESULT_LOG, OWNER_LNK, OWNER_UPI_ID, PAYMENT_SCREENSHOT_LNK, PICS, PICS_URL, QR_CODE, QUALITIES,
    REACTIONS, REQST_CHANNEL, SEASONS, SUBSCRIPTION, SUPPORT_CHAT_ID,
    TMDB_ON_SEARCH, TMDB_POSTER, ULTRA_FAST_MODE, UPDATE_CHNL_LNK, URL,
    TZ
)
from Script import script
from pyrogram.errors.exceptions.bad_request_400 import MediaEmpty, PhotoInvalidDimensions, WebpageMediaEmpty
from database.refer import referdb
from database.users_chats_db import db
import asyncio
import re
import html
import math
import random
from datetime import datetime, timedelta
lock = asyncio.Lock()

logger = logging.getLogger(__name__)

async def _edit_results_message(query, cap, btn):
    markup = btn if isinstance(btn, InlineKeyboardMarkup) else InlineKeyboardMarkup(btn)
    try:
        if query.message.caption:
            await query.message.edit_caption(caption=cap, reply_markup=markup, parse_mode=enums.ParseMode.HTML)
        else:
            await query.message.edit_text(text=cap, reply_markup=markup, link_preview_options=LinkPreviewOptions(is_disabled=True), parse_mode=enums.ParseMode.HTML)
    except (MessageNotModified, MessageIdInvalid):
        pass
    except Exception as e:
        logger.exception("Failed to edit results message: %s", e)


def _results_page_size(settings):
    """Files per page for the current display mode.

    Button Mode uses a fixed smaller page size; Link/Text Mode keeps the
    legacy max_btn / MAX_B_TN behaviour. Must mirror get_search_results().
    """
    if settings.get("button"):
        return BTN_FILES_PER_PAGE
    if settings.get("max_btn"):
        return 10
    return int(MAX_B_TN)

BUTTONS = LimitedDict(maxsize=200)
FRESH = LimitedDict(maxsize=200)

# Tracks pending "no result" requests awaiting admin confirmation.
# token -> {"user_id": int, "movie": str, "confirmed": bool, "log_key": str}
PENDING_NO_RESULT = {}
# log message key ("chat_id-message_id") -> token
PENDING_NO_RESULT_BY_LOG = {}
MAX_PENDING_NO_RESULT = 500


def _new_no_result_token() -> str:
    return f"{random.getrandbits(48):012x}"


async def send_no_result_notification(client, movie: str, user_id: int, username: str = None):
    """Send a dedicated 'No Result Found' notification to NO_RESULT_LOG.

    Completely independent from the main logging system (LOG_CHANNEL).
    Returns the sent message object, or None if not configured/failed.
    """
    if not NO_RESULT_LOG:
        return None
    movie = (movie or "").strip()
    if not movie:
        return None
    token = _new_no_result_token()
    user_display = f"{username} (<code>{user_id}</code>)" if username else f"<code>{user_id}</code>"
    try:
        sent = await client.send_message(
            chat_id=NO_RESULT_LOG,
            text=script.NO_RESULT_ADMIN_TXT.format(html.escape(movie), user_display),
            reply_markup=InlineKeyboardMarkup(
                [[InlineKeyboardButton("✅ ADDED SUCCESSFULLY", callback_data=f"noresult_confirm#{token}")]]
            ),
            parse_mode=enums.ParseMode.HTML,
            link_preview_options=LinkPreviewOptions(is_disabled=True),
        )
    except Exception as e:
        logger.error("Failed to send no-result notification to NO_RESULT_LOG: %s", e)
        return None
    log_key = f"{sent.chat.id}-{sent.id}"
    # Bound the pending map to avoid unbounded growth.
    if len(PENDING_NO_RESULT) >= MAX_PENDING_NO_RESULT:
        try:
            oldest = next(iter(PENDING_NO_RESULT))
            old = PENDING_NO_RESULT.pop(oldest)
            PENDING_NO_RESULT_BY_LOG.pop(old.get("log_key"), None)
        except Exception:
            pass
    PENDING_NO_RESULT[token] = {
        "user_id": int(user_id),
        "movie": movie,
        "confirmed": False,
        "log_key": log_key,
    }
    PENDING_NO_RESULT_BY_LOG[log_key] = token
    return sent



REMOVES_WORDS = {"in", "upload", "series", "full", "horror", "thriller", "mystery", "print", "file"}
SEARCH_CLEAN_REGEX = re.compile(
    r"\b(pl(i|e)*?(s|z+|ease|se|ese|(e+)s(e)?)|((send|snd|giv(e)?|gib)(\sme)?)|movie(s)?|new|latest|bro|bruh|broh|helo|that|find|dubbed|link|venum|iruka|pannunga|pannungga|anuppunga|anupunga|anuppungga|anupungga|film|undo|kitti|kitty|tharu|kittumo|kittum|movie|any(one)|with\ssubtitle(s)?)\b",
    re.IGNORECASE
)
PREFIX_COMMAND_REGEX = re.compile(r"^[\/,!.\U0001F600-\U000E007F]")

@Client.on_message(filters.group & filters.text & filters.incoming & ~filters.regex(r"^/") )
async def give_filter(client, message):
    if not message.from_user:
        return
    if EMOJI_MODE:
        try:
            asyncio.create_task(message.react(emoji=random.choice(REACTIONS), big=True))
        except Exception:
            asyncio.create_task(message.react(emoji="⚡️"))
            pass
    asyncio.create_task(mdb.update_top_messages(message.from_user.id, message.text))
    if message.chat.id != SUPPORT_CHAT_ID:
        settings = await get_settings(message.chat.id)
        try:
            if settings['auto_ffilter']:
                if re.search(r'https?://\S+|www\.\S+|t\.me/\S+', message.text):
                    if await is_check_admin(client, message.chat.id, message.from_user.id):
                        return
                    return await message.delete()
                await auto_filter(client, message)
        except KeyError:
            await save_group_settings(message.chat.id, 'auto_ffilter', True)
            settings = await get_settings(message.chat.id)
            if settings['auto_ffilter']:
                await auto_filter(client, message) 
        except Exception as e:
            logger.exception("Error in auto filter: %s", e)
            pass
    else:
        search = message.text
        _, _, total_results = await get_search_results(chat_id=message.chat.id, query=search.lower(), offset=0, filter=True)
        if total_results == 0:
            return
        await message.reply_text(
            script.ALREADY_AVAILABLE_TXT.format(message.from_user.mention, total_results, html.escape(str(search))),
            reply_markup=InlineKeyboardMarkup(
                [[InlineKeyboardButton("🔍 ᴊᴏɪɴ ᴀɴᴅ ꜱᴇᴀʀᴄʜ ʜᴇʀᴇ 🔎", url=GRP_LNK)]])
        )


@Client.on_message(filters.private & filters.text & filters.incoming & ~filters.regex(r"^/") & ~filters.regex(r"(https?://)?(t\.me|telegram\.me|telegram\.dog)/"))
async def pm_text(client, message):
    bot_id = temp.ME
    content = message.text
    user = message.from_user.first_name
    user_id = message.from_user.id
    if EMOJI_MODE:
        try:
            asyncio.create_task(message.react(emoji=random.choice(REACTIONS), big=True))
        except Exception:
            asyncio.create_task(message.react(emoji="⚡️"))
            pass
    if content.startswith(("#")):
        return
    try:
        asyncio.create_task(mdb.update_top_messages(user_id, content))
        pm_search = await db.pm_search_status(bot_id)
        if pm_search:
            await auto_filter(client, message)
        else:
            await message.reply_text(
                text=script.PM_SEARCH_DISABLED_TXT.format(user),
                reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("📝 ʀᴇǫᴜᴇsᴛ ʜᴇʀᴇ ", url=GRP_LNK)]])
            )
            await client.send_message(
                chat_id=LOG_CHANNEL,
                text=script.PM_LOG_TXT.format(user, user_id, content)
            )
    except Exception:
        pass


@Client.on_callback_query(filters.regex(r"^reffff"))
async def refercall(client, query):
    btn = [
        [InlineKeyboardButton('invite link', url=f'https://t.me/share/url?url=https://t.me/{client.me.username}?start=reff_{query.from_user.id}&text=Hello%21%20Experience%20a%20bot%20that%20offers%20a%20vast%20library%20of%20unlimited%20movies%20and%20series.%20%F0%9F%98%83')],
        [InlineKeyboardButton(f'⏳ {referdb.get_refer_points(query.from_user.id)}', callback_data='ref_point'),
         InlineKeyboardButton('Back', callback_data='premium_info')]
    ]
    reply_markup = InlineKeyboardMarkup(btn)
    try:
        await client.edit_message_media(
            query.message.chat.id,
            query.message.id,
            InputMediaPhoto(SUBSCRIPTION)
        )
    except Exception:    
        pass
    await query.message.edit_text(
        text=script.REFER_TXT.format(client.me.username, query.from_user.id),
        reply_markup=reply_markup,
        parse_mode=enums.ParseMode.HTML
    )
    await query.answer()

@Client.on_callback_query(filters.regex(r"^next"))
async def next_page(client, query):
    try:
        await query.answer()
    except Exception:
        pass
    ident, req, key, offset = query.data.split("_")
    curr_time = datetime.now(TZ).time()
    try:
        if int(req) not in [query.from_user.id, 0]:
            return await query.answer(script.ALRT_TXT.format(query.from_user.first_name), show_alert=True)
    except Exception:
        pass
    try:
        offset = int(offset)
    except Exception:
        offset = 0
    if BUTTONS.get(key) is not None:
        search = BUTTONS.get(key)
    else:
        search = FRESH.get(key)
    if not search:
        await query.answer(script.OLD_ALRT_TXT.format(query.from_user.first_name), show_alert=True)
        return
    files, n_offset, total = await get_search_results(query.message.chat.id, search, offset=offset, filter=True)
    try:
        n_offset = int(n_offset)
    except Exception:
        n_offset = 0

    if not files:
        return
    temp.GETALL[key] = files
    settings = await get_settings(query.message.chat.id)
    if settings.get('button'):
        btn = [
            [
                InlineKeyboardButton(text=f"{get_size(file.file_size)}┃ " + clean_filename(
                    file.file_name), callback_data=f'file#{file.file_id}'),
            ]
            for file in files
        ]
        btn.insert(0,
                   [
                       InlineKeyboardButton(
                           'Qᴜᴀʟɪᴛʏ', callback_data=f"qualities#{req}#{key}"),
                       InlineKeyboardButton(
                           "Lᴀɴɢᴜᴀɢᴇ", callback_data=f"languages#{req}#{key}"),
                       InlineKeyboardButton(
                           "Sᴇᴀꜱᴏɴ",  callback_data=f"seasons#{req}#{key}")
                   ]
                   )
        btn.insert(0,
                   [
                       InlineKeyboardButton(
                           "ʀᴇᴍᴏᴠᴇ ᴀᴅs", url=f"https://t.me/{temp.U_NAME}?start=premium"),
                       InlineKeyboardButton(
                           "Sᴇɴᴅ Aʟʟ", callback_data=f"sendfiles#{key}")

                   ]
                   )

    else:
        btn = []
        btn.insert(0,
                   [
                       InlineKeyboardButton(
                           'Qᴜᴀʟɪᴛʏ', callback_data=f"qualities#{req}#{key}"),
                       InlineKeyboardButton(
                           "Lᴀɴɢᴜᴀɢᴇ", callback_data=f"languages#{req}#{key}"),
                       InlineKeyboardButton(
                           "Sᴇᴀꜱᴏɴ",  callback_data=f"seasons#{req}#{key}")
                   ]
                   )
        btn.insert(0, [
            InlineKeyboardButton(
                "ʀᴇᴍᴏᴠᴇ ᴀᴅs", url=f"https://t.me/{temp.U_NAME}?start=premium"),
            InlineKeyboardButton("Sᴇɴᴅ Aʟʟ", callback_data=f"sendfiles#{key}")
        ])
    # Page size must match the number of files fetched per page by get_search_results.
    if 'max_btn' not in settings:
        await save_group_settings(query.message.chat.id, 'max_btn', True)
        settings['max_btn'] = True
    page_size = _results_page_size(settings)
    if ULTRA_FAST_MODE:
        if 0 < offset <= page_size:
            off_set = 0
        elif offset == 0:
            off_set = None
        else:
            off_set = offset - page_size
        if n_offset == 0:
            btn.append(
                [InlineKeyboardButton("⋞ ʙᴀᴄᴋ", callback_data=f"next_{req}_{key}_{off_set}"), InlineKeyboardButton(f"{math.ceil(int(offset)/page_size)+1}", callback_data="pages")]
            )
        elif off_set is None:
            btn.append([InlineKeyboardButton("ᴘᴀɢᴇ", callback_data="pages"), InlineKeyboardButton(f"{math.ceil(int(offset)/page_size)+1}", callback_data="pages"), InlineKeyboardButton("ɴᴇxᴛ ⋟", callback_data=f"next_{req}_{key}_{n_offset}")])
        else:
            btn.append(
                [
                    InlineKeyboardButton("⋞ ʙᴀᴄᴋ", callback_data=f"next_{req}_{key}_{off_set}"),
                    InlineKeyboardButton(f"{math.ceil(int(offset)/page_size)+1}", callback_data="pages"),
                    InlineKeyboardButton("ɴᴇxᴛ ⋟", callback_data=f"next_{req}_{key}_{n_offset}")
                ],
            )
    else:
        if 0 < offset <= page_size:
            off_set = 0
        elif offset == 0:
            off_set = None
        else:
            off_set = offset - page_size
        total_pages = math.ceil(total/page_size)
        cur_page = math.ceil(int(offset)/page_size)+1
        page_label = f"{cur_page} / {total_pages}"
        if n_offset == 0:
            btn.append([InlineKeyboardButton("⋞ ʙᴀᴄᴋ", callback_data=f"next_{req}_{key}_{off_set}"), InlineKeyboardButton(
                page_label, callback_data="pages")])
        elif off_set is None:
            btn.append([InlineKeyboardButton("ᴘᴀɢᴇ", callback_data="pages"), InlineKeyboardButton(
                page_label, callback_data="pages"), InlineKeyboardButton("ɴᴇxᴛ ⋟", callback_data=f"next_{req}_{key}_{n_offset}")])
        else:
            btn.append(
                [
                    InlineKeyboardButton(
                        "⋞ ʙᴀᴄᴋ", callback_data=f"next_{req}_{key}_{off_set}"),
                    InlineKeyboardButton(
                        page_label, callback_data="pages"),
                    InlineKeyboardButton(
                        "ɴᴇxᴛ ⋟", callback_data=f"next_{req}_{key}_{n_offset}")
                ],
            )
    if not settings["button"]:
        cur_time = datetime.now(TZ).time()
        time_difference = timedelta(hours=cur_time.hour, minutes=cur_time.minute, seconds=(cur_time.second+(cur_time.microsecond/1000000))) - \
            timedelta(hours=curr_time.hour, minutes=curr_time.minute, seconds=(
                curr_time.second+(curr_time.microsecond/1000000)))
        remaining_seconds = "{:.2f}".format(time_difference.total_seconds())
        cap = await get_cap(settings, remaining_seconds, files, query, total, search, offset=int(offset) + 1)
        await _edit_results_message(query, cap, btn)
    else:
        try:
            await query.edit_message_reply_markup(reply_markup=InlineKeyboardMarkup(btn))
        except (MessageNotModified, MessageIdInvalid):
            pass
    await query.answer()



@Client.on_callback_query(filters.regex(r"^spol"))
async def advantage_spoll_choker(client, query):
    _, id, user = query.data.split('#')
    try:
        if int(user) not in [query.from_user.id, 0]:
            return await query.answer(script.ALRT_TXT.format(query.from_user.first_name), show_alert=True)
    except Exception:
        pass
    movies = await get_posterx(id, id=True) if TMDB_ON_SEARCH else await get_poster(id, id=True)
    movie = movies.get('title')
    movie = re.sub(r"[:-]", " ", movie)
    movie = re.sub(r"\s+", " ", movie).strip()
    await query.answer(script.TOP_ALRT_MSG)
    files, offset, total_results = await get_search_results(query.message.chat.id, movie, offset=0, filter=True)
    if files:
        k = (movie, files, offset, total_results)
        await auto_filter(client, query, k)
    else:
        reqstr1 = query.from_user.id if query.from_user else 0
        reqstr = await client.get_users(reqstr1)
        if NO_RESULTS_MSG:
            try:
                await client.send_message(chat_id=BIN_CHANNEL, text=script.NORSLTS.format(reqstr.id, reqstr.mention, movie))
            except Exception as e:
                logger.error("Error In Spol: %s — Make Sure Bot Admin BIN CHANNEL", e)
        if query.from_user:
            asyncio.create_task(send_no_result_notification(
                client, movie, query.from_user.id, query.from_user.first_name))
        btn = InlineKeyboardMarkup(
            [[InlineKeyboardButton("🔰Cʟɪᴄᴋ ʜᴇʀᴇ & ʀᴇǫᴜᴇsᴛ ᴛᴏ ᴀᴅᴍɪɴ🔰", url=OWNER_LNK)]])
        k = await query.message.edit(script.MVE_NT_FND, reply_markup=btn)
        await asyncio.sleep(10)
        await k.delete()

# No Result log channel: admin confirms a file has been added
@Client.on_callback_query(filters.regex(r"^noresult_confirm#"))
async def noresult_confirm_cb(client: Client, query: CallbackQuery):
    try:
        _, token = query.data.split("#", 1)
    except Exception:
        return await query.answer("Invalid request.", show_alert=True)

    # Only admins may confirm.
    if query.from_user.id not in ADMINS:
        return await query.answer("Only admins can confirm this.", show_alert=True)

    pending = PENDING_NO_RESULT.get(token)

    # Handle expired / unknown requests safely.
    if pending is None:
        try:
            await query.edit_message_reply_markup(reply_markup=None)
        except Exception:
            pass
        return await query.answer("This request has expired.", show_alert=True)

    # Prevent duplicate confirmations.
    if pending.get("confirmed"):
        return await query.answer("Already confirmed.", show_alert=True)
    pending["confirmed"] = True

    movie = pending["movie"]
    target_user = pending["user_id"]

    user_text = script.ADDED_SUCCESS_USER_TXT.format(html.escape(movie))
    user_btn = InlineKeyboardMarkup(
        [[InlineKeyboardButton("🔎 SEARCH THIS FILE", callback_data=f"noresult_search#{target_user}#{token}")]]
    )
    delivered = False
    try:
        await client.send_message(
            chat_id=target_user,
            text=user_text,
            reply_markup=user_btn,
            parse_mode=enums.ParseMode.HTML,
            link_preview_options=LinkPreviewOptions(is_disabled=True),
        )
        delivered = True
    except (UserIsBlocked, InputUserDeactivated, PeerIdInvalid) as e:
        logger.info("Cannot DM user %s for added file: %s", target_user, e)
    except Exception as e:
        logger.warning("Failed to notify user %s for added file: %s", target_user, e)

    # Mark the admin log message as confirmed (keep the button removed to block repeats).
    try:
        await query.message.edit_reply_markup(
            reply_markup=InlineKeyboardMarkup(
                [[InlineKeyboardButton("✅ CONFIRMED", callback_data="pages")]]
            )
        )
    except Exception:
        pass

    if delivered:
        await query.answer("User notified ✅")
    else:
        await query.answer("Confirmed, but could not DM the user.", show_alert=True)


# Original user re-searches the exact movie from their confirmation message
@Client.on_callback_query(filters.regex(r"^noresult_search#"))
async def noresult_search_cb(client: Client, query: CallbackQuery):
    try:
        _, owner, token = query.data.split("#", 2)
        owner = int(owner)
    except Exception:
        return await query.answer("Invalid request.", show_alert=True)

    # Callback works only for the intended (original) user.
    if query.from_user.id != owner:
        return await query.answer(script.ALRT_TXT.format(query.from_user.first_name), show_alert=True)

    pending = PENDING_NO_RESULT.get(token)
    if not pending or not pending.get("movie"):
        return await query.answer("This request has expired.", show_alert=True)

    movie = pending["movie"]
    await query.answer(script.TOP_ALRT_MSG)
    chat_id = query.message.chat.id
    try:
        files, offset, total_results = await get_search_results(chat_id, movie, offset=0, filter=True)
    except Exception as e:
        logger.error("noresult_search query failed: %s", e)
        return
    if files:
        # Render results directly (works in PM where auto_filter's spoll path
        # relies on a reply_to_message that may not exist).
        key = f"{chat_id}-{query.message.id}"
        FRESH[key] = movie
        temp.GETALL[key] = files
        settings = await get_settings(chat_id)
        req_user = query.from_user.id
        if settings.get('button'):
            btn = [
                [InlineKeyboardButton(
                    text=f"{get_size(file.file_size)}┃ " + clean_filename(file.file_name),
                    callback_data=f'file#{file.file_id}')]
                for file in files
            ]
        else:
            btn = [
                [InlineKeyboardButton(text=clean_filename(file.file_name), callback_data=f'file#{file.file_id}')]
                for file in files
            ]
        btn.insert(0, [
            InlineKeyboardButton('Qᴜᴀʟɪᴛʏ', callback_data=f"qualities#{req_user}#{key}"),
            InlineKeyboardButton("Lᴀɴɢᴜᴀɢᴇ", callback_data=f"languages#{req_user}#{key}"),
            InlineKeyboardButton("Sᴇᴀꜱᴏɴ", callback_data=f"seasons#{req_user}#{key}"),
        ])
        btn.insert(0, [
            InlineKeyboardButton("ʀᴇᴍᴏᴠᴇ ᴀᴅs", url=f"https://t.me/{temp.U_NAME}?start=premium"),
            InlineKeyboardButton("Sᴇɴᴅ Aʟʟ", callback_data=f"sendfiles#{key}"),
        ])
        try:
            await query.message.reply_text(
                f"<b>✅ ʜᴇʀᴇ ᴀʀᴇ ᴛʜᴇ ʀᴇꜱᴜʟᴛꜱ ꜰᴏʀ :</b> <code>{html.escape(movie)}</code>",
                reply_markup=InlineKeyboardMarkup(btn),
                parse_mode=enums.ParseMode.HTML,
                link_preview_options=LinkPreviewOptions(is_disabled=True),
            )
        except Exception as e:
            logger.warning("Failed to send re-search results: %s", e)
        return
    # Still nothing found — inform the user.
    btn = InlineKeyboardMarkup(
        [[InlineKeyboardButton("🔰Cʟɪᴄᴋ ʜᴇʀᴇ & ʀᴇǫᴜᴇsᴛ ᴛᴏ ᴀᴅᴍɪɴ🔰", url=OWNER_LNK)]])
    try:
        await query.message.reply_text(script.MVE_NT_FND, reply_markup=btn)
    except Exception:
        pass


# Qualities
@Client.on_callback_query(filters.regex(r"^qualities#"))
async def qualities_cb_handler(client: Client, query: CallbackQuery):
    _, req, key = query.data.split("#")
    try:
        if int(req) not in [query.from_user.id, 0]:
            return await query.answer(script.ALRT_TXT.format(query.from_user.first_name), show_alert=True)
    except Exception:
        pass

    search = FRESH.get(key)
    if not search:
        return await query.answer(script.OLD_ALRT_TXT.format(query.from_user.first_name), show_alert=True)
    search = search.replace(' ', '_')

    btn = []
    for i in range(0, len(QUALITIES), 2):
        q1 = QUALITIES[i]
        row = [InlineKeyboardButton(
            text=q1, callback_data=f"fq#{q1.lower()}#{req}#{key}")]
        if i + 1 < len(QUALITIES):
            q2 = QUALITIES[i + 1]
            row.append(InlineKeyboardButton(
                text=q2, callback_data=f"fq#{q2.lower()}#{req}#{key}"))
        btn.append(row)

    btn.insert(0, [
        InlineKeyboardButton(text="⇊ ꜱᴇʟᴇᴄᴛ ǫᴜᴀʟɪᴛʏ ⇊", callback_data="ident")
    ])
    btn.append([
        InlineKeyboardButton(text="↭ ʙᴀᴄᴋ ᴛᴏ ꜰɪʟᴇs ↭",
                             callback_data=f"fq#homepage#{req}#{key}")
    ])

    await query.edit_message_reply_markup(InlineKeyboardMarkup(btn))


@Client.on_callback_query(filters.regex(r"^fq#"))
async def filter_qualities_cb_handler(client: Client, query: CallbackQuery):
    _, qual, req, key = query.data.split("#")
    curr_time = datetime.now(TZ).time()
    search = FRESH.get(key)
    if not search:
        return await query.answer(script.OLD_ALRT_TXT.format(query.from_user.first_name), show_alert=True)
    search = search.replace("_", " ")
    chat_id = query.message.chat.id
    message = query.message
    try:
        if int(req) not in [query.from_user.id, 0]:
            return await query.answer(script.ALRT_TXT.format(query.from_user.first_name), show_alert=True)
    except Exception:
        pass
    if qual != "homepage" and not re.search(rf"\b{re.escape(qual)}\b", search, re.IGNORECASE):
        search = f"{search} {qual}".strip()
    BUTTONS[key] = search
    files, offset, total_results = await get_search_results(chat_id, search, offset=0, filter=True)
    if not files:
        await query.answer("🚫 ɴᴏ ꜰɪʟᴇꜱ ꜰᴏᴜɴᴅ 🚫", show_alert=True)
        return
    temp.GETALL[key] = files
    settings = await get_settings(message.chat.id)
    if settings.get('button'):
        btn = [
            [
                InlineKeyboardButton(text=f"{get_size(file.file_size)}┃ " + clean_filename(
                    file.file_name), callback_data=f'file#{file.file_id}'),
            ]
            for file in files
        ]
        btn.insert(0,
                   [
                       InlineKeyboardButton(
                           'Qᴜᴀʟɪᴛʏ', callback_data=f"qualities#{req}#{key}"),
                       InlineKeyboardButton(
                           "Lᴀɴɢᴜᴀɢᴇ", callback_data=f"languages#{req}#{key}"),
                       InlineKeyboardButton(
                           "Sᴇᴀꜱᴏɴ",  callback_data=f"seasons#{req}#{key}")
                   ]
                   )
        btn.insert(0,
                   [
                       InlineKeyboardButton(
                           "ʀᴇᴍᴏᴠᴇ ᴀᴅs", url=f"https://t.me/{temp.U_NAME}?start=premium"),
                       InlineKeyboardButton(
                           "Sᴇɴᴅ Aʟʟ", callback_data=f"sendfiles#{key}")
                   ])
    else:
        btn = []
        btn.insert(0,
                   [
                       InlineKeyboardButton(
                           'Qᴜᴀʟɪᴛʏ', callback_data=f"qualities#{req}#{key}"),
                       InlineKeyboardButton(
                           "Lᴀɴɢᴜᴀɢᴇ", callback_data=f"languages#{req}#{key}"),
                       InlineKeyboardButton(
                           "Sᴇᴀꜱᴏɴ",  callback_data=f"seasons#{req}#{key}")
                   ]
                   )
        btn.insert(0,
                   [
                       InlineKeyboardButton(
                           "ʀᴇᴍᴏᴠᴇ ᴀᴅs", url=f"https://t.me/{temp.U_NAME}?start=premium"),
                       InlineKeyboardButton(
                           "Sᴇɴᴅ Aʟʟ", callback_data=f"sendfiles#{key}")

                   ])
    if offset != "":
        _psize = _results_page_size(settings)
        btn.append(
            [InlineKeyboardButton("ᴘᴀɢᴇ", callback_data="pages"), InlineKeyboardButton(
                text=f"1/{math.ceil(int(total_results)/_psize)}", callback_data="pages"), InlineKeyboardButton(text="ɴᴇxᴛ ⋟", callback_data=f"next_{req}_{key}_{offset}")]
        )
    else:
        btn.append(

            [InlineKeyboardButton(
                text="↭ ɴᴏ ᴍᴏʀᴇ ᴘᴀɢᴇꜱ ᴀᴠᴀɪʟᴀʙʟᴇ ↭", callback_data="pages")]
        )
    if not settings.get("button"):
        cur_time = datetime.now(TZ).time()
        time_difference = timedelta(hours=cur_time.hour, minutes=cur_time.minute, seconds=(cur_time.second+(cur_time.microsecond/1000000))) - \
            timedelta(hours=curr_time.hour, minutes=curr_time.minute, seconds=(
                curr_time.second+(curr_time.microsecond/1000000)))
        remaining_seconds = "{:.2f}".format(time_difference.total_seconds())
        cap = await get_cap(settings, remaining_seconds, files, query, total_results, search, offset=1)
        await _edit_results_message(query, cap, btn)
    else:
        try:
            await query.edit_message_reply_markup(reply_markup=InlineKeyboardMarkup(btn))
        except (MessageNotModified, MessageIdInvalid):
            pass
    await query.answer()

# languages


@Client.on_callback_query(filters.regex(r"^languages#"))
async def languages_cb_handler(client: Client, query: CallbackQuery):
    _, req, key = query.data.split("#")
    try:
        if int(req) not in [query.from_user.id, 0]:
            return await query.answer(script.ALRT_TXT.format(query.from_user.first_name), show_alert=True)
    except Exception:
        pass

    search = FRESH.get(key)
    if not search:
        return await query.answer(script.OLD_ALRT_TXT.format(query.from_user.first_name), show_alert=True)
    search = search.replace(' ', '_')

    items = list(LANGUAGES.items())
    btn = []

    for i in range(0, len(items), 2):
        name1, code1 = items[i]
        row = [InlineKeyboardButton(
            text=name1, callback_data=f"fl#{code1}#{req}#{key}")]
        if i + 1 < len(items):
            name2, code2 = items[i + 1]
            row.append(InlineKeyboardButton(
                text=name2, callback_data=f"fl#{code2}#{req}#{key}"))
        btn.append(row)

    btn.insert(0, [InlineKeyboardButton(
        text="⇊ ꜱᴇʟᴇᴄᴛ ʟᴀɴɢᴜᴀɢᴇ ⇊", callback_data="ident")])
    btn.append([InlineKeyboardButton(text="↭ ʙᴀᴄᴋ ᴛᴏ ꜰɪʟᴇs ↭",
               callback_data=f"fl#homepage#{req}#{key}")])

    await query.edit_message_reply_markup(InlineKeyboardMarkup(btn))


@Client.on_callback_query(filters.regex(r"^fl#"))
async def filter_languages_cb_handler(client: Client, query: CallbackQuery):
    _, lang, req, key = query.data.split("#")
    curr_time = datetime.now(TZ).time()
    search = FRESH.get(key)
    if not search:
        return await query.answer(script.OLD_ALRT_TXT.format(query.from_user.first_name), show_alert=True)
    search = search.replace("_", " ")
    chat_id = query.message.chat.id
    message = query.message
    try:
        if int(req) not in [query.from_user.id, 0]:
            return await query.answer(script.ALRT_TXT.format(query.from_user.first_name), show_alert=True)
    except Exception:
        pass
    if lang != "homepage" and not re.search(rf"\b{re.escape(lang)}\b", search, re.IGNORECASE):
        search = f"{search} {lang}".strip()
    BUTTONS[key] = search
    files, offset, total_results = await get_search_results(chat_id, search, offset=0, filter=True)
    if not files:
        await query.answer("🚫 ɴᴏ ꜰɪʟᴇꜱ ꜰᴏᴜɴᴅ 🚫", show_alert=True)
        return
    temp.GETALL[key] = files
    settings = await get_settings(message.chat.id)
    if settings.get('button'):
        btn = [
            [
                InlineKeyboardButton(text=f"{get_size(file.file_size)}┃ " + clean_filename(
                    file.file_name), callback_data=f'file#{file.file_id}'),
            ]
            for file in files
        ]
        btn.insert(0,
                   [
                       InlineKeyboardButton(
                           'Qᴜᴀʟɪᴛʏ', callback_data=f"qualities#{req}#{key}"),
                       InlineKeyboardButton(
                           "Lᴀɴɢᴜᴀɢᴇ", callback_data=f"languages#{req}#{key}"),
                       InlineKeyboardButton(
                           "Sᴇᴀꜱᴏɴ",  callback_data=f"seasons#{req}#{key}")
                   ]
                   )
        btn.insert(0,
                   [
                       InlineKeyboardButton(
                           "ʀᴇᴍᴏᴠᴇ ᴀᴅs", url=f"https://t.me/{temp.U_NAME}?start=premium"),
                       InlineKeyboardButton(
                           "Sᴇɴᴅ Aʟʟ", callback_data=f"sendfiles#{key}")
                   ]
                   )
    else:
        btn = []
        btn.insert(0,
                   [
                       InlineKeyboardButton(
                           'Qᴜᴀʟɪᴛʏ', callback_data=f"qualities#{req}#{key}"),
                       InlineKeyboardButton(
                           "Lᴀɴɢᴜᴀɢᴇ", callback_data=f"languages#{req}#{key}"),
                       InlineKeyboardButton(
                           "Sᴇᴀꜱᴏɴ",  callback_data=f"seasons#{req}#{key}")
                   ])
        btn.insert(0,
                   [
                       InlineKeyboardButton(
                           "ʀᴇᴍᴏᴠᴇ ᴀᴅs", url=f"https://t.me/{temp.U_NAME}?start=premium"),
                       InlineKeyboardButton(
                           "Sᴇɴᴅ Aʟʟ", callback_data=f"sendfiles#{key}")
                   ])
    if offset != "":
        _psize = _results_page_size(settings)
        btn.append(
            [
                InlineKeyboardButton("ᴘᴀɢᴇ", callback_data="pages"), InlineKeyboardButton(
                    text=f"1/{math.ceil(int(total_results)/_psize)}", callback_data="pages"), InlineKeyboardButton(text="ɴᴇxᴛ ⋟", callback_data=f"next_{req}_{key}_{offset}")
            ])
    else:
        btn.append([InlineKeyboardButton(
            text="↭ ɴᴏ ᴍᴏʀᴇ ᴘᴀɢᴇꜱ ᴀᴠᴀɪʟᴀʙʟᴇ ↭", callback_data="pages")])
    if not settings.get("button"):
        cur_time = datetime.now(TZ).time()
        time_difference = timedelta(hours=cur_time.hour, minutes=cur_time.minute, seconds=(cur_time.second+(cur_time.microsecond/1000000))) - \
            timedelta(hours=curr_time.hour, minutes=curr_time.minute, seconds=(
                curr_time.second+(curr_time.microsecond/1000000)))
        remaining_seconds = "{:.2f}".format(time_difference.total_seconds())
        cap = await get_cap(settings, remaining_seconds, files, query, total_results, search, offset=1)
        await _edit_results_message(query, cap, btn)
    else:
        try:
            await query.edit_message_reply_markup(reply_markup=InlineKeyboardMarkup(btn))
        except (MessageNotModified, MessageIdInvalid):
            pass
    await query.answer()


@Client.on_callback_query(filters.regex(r"^seasons#"))
async def seasons_cb_handler(client: Client, query: CallbackQuery):
    _, req, key = query.data.split("#")
    try:
        if int(req) not in [query.from_user.id, 0]:
            return await query.answer(script.ALRT_TXT.format(query.from_user.first_name), show_alert=True)
    except Exception:
        pass
    if not FRESH.get(key):
        return await query.answer(script.OLD_ALRT_TXT.format(query.from_user.first_name), show_alert=True)
    offset = 0
    btn: list[list[InlineKeyboardButton]] = []
    for i in range(0, len(SEASONS) - 1, 2):
        btn.append([
            InlineKeyboardButton(
                f"Season {SEASONS[i][1:]}", callback_data=f"fs#{SEASONS[i].lower()}#{req}#{key}"),
            InlineKeyboardButton(
                f"Season {SEASONS[i+1][1:]}", callback_data=f"fs#{SEASONS[i+1].lower()}#{req}#{key}")
        ])

    btn.insert(
        0,
        [InlineKeyboardButton("⇊ ꜱᴇʟᴇᴄᴛ ꜱᴇᴀꜱᴏɴ ⇊", callback_data="ident")],
    )
    btn.append([InlineKeyboardButton(text="↭ ʙᴀᴄᴋ ᴛᴏ ꜰɪʟᴇs ↭",
               callback_data=f"fs#homepage#{req}#{key}")])
    await query.edit_message_reply_markup(InlineKeyboardMarkup(btn))
    await query.answer()


@Client.on_callback_query(filters.regex(r"^fs#"))
async def filter_seasons_cb_handler(client: Client, query: CallbackQuery):
    start_t = datetime.now(TZ)
    _, season_tag, req, key = query.data.split("#")
    search = FRESH.get(key)
    if not search:
        return await query.answer(script.OLD_ALRT_TXT.format(query.from_user.first_name), show_alert=True)
    search = search.replace("_", " ")
    season_tag = season_tag.lower()
    if season_tag == "homepage":
        search_final = search
        query_input = search_final
    else:
        season_number = int(season_tag[1:])
        query_input = generate_season_variations(search, season_number)
        search_final = query_input[0] if query_input else search

    BUTTONS[key] = search_final
    try:
        if int(req) not in [query.from_user.id, 0]:
            return await query.answer(script.ALRT_TXT.format(query.from_user.first_name), show_alert=True)
    except Exception:
        pass

    chat_id = query.message.chat.id
    files, n_offset, total_results = await get_search_results(chat_id, query_input, offset=0, filter=True)
    if not files:
        BUTTONS[key] = None
        return await query.answer("🚫 ɴᴏ ꜰɪʟᴇꜱ ꜰᴏᴜɴᴅ 🚫", show_alert=True)

    temp.GETALL[key] = files
    settings = await get_settings(chat_id)
    btn: list[list[InlineKeyboardButton]] = []
    if settings.get("button"):
        btn.extend(
            [
                [
                    InlineKeyboardButton(
                        f"🔗 {get_size(f.file_size)} ≽ " +
                        clean_filename(f.file_name),
                        callback_data=f"file#{f.file_id}",
                    )
                ]
                for f in files
            ]
        )
    btn.insert(
        0,
        [
            InlineKeyboardButton("Qᴜᴀʟɪᴛʏ", callback_data=f"qualities#{req}#{key}"),
            InlineKeyboardButton("Lᴀɴɢᴜᴀɢᴇ", callback_data=f"languages#{req}#{key}"),
            InlineKeyboardButton("Sᴇᴀꜱᴏɴ", callback_data=f"seasons#{req}#{key}"),
        ],
    )
    btn.insert(
        0,
        [
            InlineKeyboardButton(
                "ʀᴇᴍᴏᴠᴇ ᴀᴅs", url=f"https://t.me/{temp.U_NAME}?start=premium"),
            InlineKeyboardButton("Sᴇɴᴅ Aʟʟ", callback_data=f"sendfiles#{key}"),
        ],
    )
    if n_offset != "":
        _psize = _results_page_size(settings)
        btn.append(
            [InlineKeyboardButton("ᴘᴀɢᴇ", callback_data="pages"), InlineKeyboardButton(
                text=f"1/{math.ceil(int(total_results)/_psize)}", callback_data="pages"), InlineKeyboardButton(text="ɴᴇxᴛ ⋟", callback_data=f"next_{req}_{key}_{n_offset}")]
        )
    else:
        n_offset = 0
        btn.append(
            [InlineKeyboardButton(
                "↭ ɴᴏ ᴍᴏʀᴇ ᴘᴀɢᴇꜱ ᴀᴠᴀɪʟᴀʙʟᴇ ↭", callback_data="pages")]
        )
    if not settings.get("button"):
        time_difference = datetime.now(TZ) - start_t
        remaining_seconds = f"{time_difference.total_seconds():.2f}"
        cap = await get_cap(settings, remaining_seconds, files, query, total_results, search_final, offset=1)
        await _edit_results_message(query, cap, btn)
    else:
        try:
            await query.edit_message_reply_markup(InlineKeyboardMarkup(btn))
        except (MessageNotModified, MessageIdInvalid):
            pass
    await query.answer()


@Client.on_callback_query(group=10)
async def cb_handler(client: Client, query: CallbackQuery):
    if query.data.startswith(("next_", "fl#", "fq#", "fs#", "qualities#", "languages#", "seasons#", "spol#", "reffff", "noresult_confirm#", "noresult_search#")):
        return
    DreamxData = query.data
    if query.data == "close_data":
        try:
            user = query.message.reply_to_message.from_user.id
        except Exception:
            user = query.from_user.id
        if int(user) != 0 and query.from_user.id != int(user):
            return await query.answer(script.NT_ALRT_TXT, show_alert=True)
        await query.answer("ᴛʜᴀɴᴋs ꜰᴏʀ ᴄʟᴏsᴇ 🙈")
        await query.message.delete()
        try:
            await query.message.reply_to_message.delete()
        except Exception:
            pass

    elif query.data in ("pages", "ident"):
        await query.answer()

    if query.data.startswith("file"):
        ident, file_id = query.data.split("#")
        user = query.message.reply_to_message.from_user.id if query.message.reply_to_message else query.from_user.id
        try:
            if int(user) not in [query.from_user.id, 0]:
                return await query.answer(script.ALRT_TXT.format(query.from_user.first_name), show_alert=True)
        except Exception:
            pass
        await query.answer(url=f"https://t.me/{temp.U_NAME}?start=file_{query.message.chat.id}_{file_id}")

    elif query.data.startswith("sendfiles"):
        ident, key = query.data.split("#")
        settings = await get_settings(query.message.chat.id)
        try:
            await query.answer(url=f"https://telegram.me/{temp.U_NAME}?start=allfiles_{query.message.chat.id}_{key}")
            return
        except UserIsBlocked:
            await query.answer("Please unblock the bot in private first!", show_alert=True)
        except PeerIdInvalid:
            await query.answer(url=f"https://telegram.me/{temp.U_NAME}?start=sendfiles3_{key}")
        except Exception as e:
            logger.error("Error answering sendfiles callback: %s", e)
            await query.answer(url=f"https://telegram.me/{temp.U_NAME}?start=sendfiles4_{key}")



    elif query.data.startswith("autofilter_delete"):
        if query.from_user.id not in ADMINS:
            return await query.answer("Only bot admins can do this.", show_alert=True)
        await Media.collection.delete_many({})
        if MULTIPLE_DB:
            await Media2.collection.delete_many({})
        await query.answer("All indexed files deleted.")
        try:
            await query.message.edit('<b>✅ All indexed files have been deleted from the database.</b>')
        except Exception:
            pass

    elif query.data.startswith("checksub"):
        try:
            ident, kk, file_id = query.data.split("#")
            btn = []
            chat = file_id.split("_")[0]
            settings = await get_settings(chat)
            fsub_channels = list(dict.fromkeys((settings.get('fsub', []) if settings else [])+ AUTH_CHANNELS)) 
            if fsub_channels and AUTH_REQ_CHANNELS:
                res1, res2 = await asyncio.gather(
                    is_subscribed(client, query.from_user.id, fsub_channels),
                    is_req_subscribed(client, query.from_user.id, AUTH_REQ_CHANNELS)
                )
                btn += res1 + res2
            elif fsub_channels:
                btn += await is_subscribed(client, query.from_user.id, fsub_channels)
            elif AUTH_REQ_CHANNELS:
                btn += await is_req_subscribed(client, query.from_user.id, AUTH_REQ_CHANNELS)
            if btn:
                btn.append([InlineKeyboardButton("↻ Tʀʏ Aɢᴀɪɴ", callback_data=f"checksub#{kk}#{file_id}")])
                try:
                    await query.edit_message_reply_markup(reply_markup=InlineKeyboardMarkup(btn))
                except (MessageNotModified, MessageIdInvalid):
                    pass
                await query.answer(
                    f"👋 Hello {query.from_user.first_name},\n\n"
                    "🛑 You have not joined all required update Channels.\n"
                    "👉 Please join each one and try again.\n",
                    show_alert=True
                )
                return
            await query.answer(url=f"https://t.me/{temp.U_NAME}?start={kk}_{file_id}")
            if query.message.chat.type == enums.ChatType.PRIVATE:
                try:
                    await query.message.delete()
                except MessageDeleteForbidden:
                    pass
        except Exception as e:
            logger.error(f"❌ Error in checksub callback:\n\n{repr(e)}")


    elif query.data.startswith("killfilesdq"):
        if query.from_user.id not in ADMINS:
            return await query.answer("Only bot admins can do this.", show_alert=True)
        ident, keyword = query.data.split("#", 1)
        safe_kw = html.escape(keyword)
        await query.message.edit_text(f"<b>🔍 Searching database for:</b> <code>{safe_kw}</code>")
        files, total = await get_bad_files(keyword)
        await query.message.edit_text("<b>⚠️ Deleting matching files in 5 seconds...</b>")
        await asyncio.sleep(5)
        deleted = 0
        async with lock:
            try:
                for file in files:
                    file_ids = file.file_id
                    file_name = file.file_name
                    result = await Media.collection.delete_one({
                        '_id': file_ids,
                    })
                    if not result.deleted_count and MULTIPLE_DB:
                        result = await Media2.collection.delete_one({
                            '_id': file_ids,
                        })
                    if result.deleted_count:
                        logger.info(
                            f'file found for your query {keyword}! successfully deleted {file_name} from database.')
                    deleted += 1
                    if deleted % 20 == 0:
                        await query.message.edit_text(f"<b>🗑 Deleting files...</b>\n\nDeleted <code>{deleted}</code> files so far. Please wait...")
            except Exception as e:
                logger.error("Error In killfiledq: %s", e)
                await query.message.edit_text(f'❌ Error while deleting files: <code>{html.escape(str(e))}</code>')
            else:
                await query.message.edit_text(f"<b>✅ Deletion Complete!</b>\n\n<blockquote>Deleted <b>{deleted}</b> files matching <code>{safe_kw}</code>.</blockquote>")

    elif query.data.startswith("opnsetgrp"):
        ident, grp_id = query.data.split("#")
        userid = query.from_user.id if query.from_user else None
        st = await client.get_chat_member(int(grp_id), userid)
        if (
                st.status != enums.ChatMemberStatus.ADMINISTRATOR
                and st.status != enums.ChatMemberStatus.OWNER
                and userid not in ADMINS
        ):
            await query.answer("Yᴏᴜ ᴅᴏɴ'ᴛ ʜᴀᴠᴇ ᴘᴇʀᴍɪssɪᴏɴ ᴛᴏ sᴇᴇ ᴛʜɪꜱ ❌", show_alert=True)
            return
        title = html.escape(str(query.message.chat.title or "Group"))
        settings = await get_settings(grp_id)
        if settings is not None:
            btn = await group_setting_buttons(int(grp_id))
            reply_markup = InlineKeyboardMarkup(btn)
            await query.message.edit_text(
                text=await get_settings_text(grp_id, title),
                link_preview_options=LinkPreviewOptions(is_disabled=True),
                parse_mode=enums.ParseMode.HTML
            )
            await query.message.edit_reply_markup(reply_markup)

    elif query.data.startswith("opnsetpm"):
        ident, grp_id = query.data.split("#")
        userid = query.from_user.id if query.from_user else None
        st = await client.get_chat_member(int(grp_id), userid)
        if (
                st.status != enums.ChatMemberStatus.ADMINISTRATOR
                and st.status != enums.ChatMemberStatus.OWNER
                and userid not in ADMINS
        ):
            await query.answer("Yᴏᴜ ᴅᴏɴ'ᴛ ʜᴀᴠᴇ ᴘᴇʀᴍɪssɪᴏɴ ᴛᴏ sᴇᴇ ᴛʜɪꜱ ❌", show_alert=True)
            return
        title = html.escape(str(query.message.chat.title or "Group"))
        settings = await get_settings(grp_id)
        btn2 = [[
            InlineKeyboardButton(
                "ᴄʜᴇᴄᴋ ᴍʏ ᴅᴍ 🗳️", url=f"telegram.me/{temp.U_NAME}")
        ]]
        reply_markup = InlineKeyboardMarkup(btn2)
        await query.message.edit_text(f"<b>✅ Settings menu for {title} has been sent to your DM.</b>")
        await query.message.edit_reply_markup(reply_markup)
        if settings is not None:
            btn = await group_setting_buttons(int(grp_id))
            reply_markup = InlineKeyboardMarkup(btn)
            await client.send_message(
                chat_id=userid,
                text=await get_settings_text(grp_id, title),
                reply_markup=reply_markup,
                link_preview_options=LinkPreviewOptions(is_disabled=True),
                parse_mode=enums.ParseMode.HTML
            )

    elif query.data.startswith("show_option"):
        ident, from_user = query.data.split("#")
        btn = [
            [
                InlineKeyboardButton("⚠️ ᴜɴᴀᴠᴀɪʟᴀʙʟᴇ ⚠️", callback_data=f"unavailable#{from_user}"),
                InlineKeyboardButton("🟢 ᴜᴘʟᴏᴀᴅᴇᴅ 🟢", callback_data=f"uploaded#{from_user}")
            ],
            [
                InlineKeyboardButton("♻️ ᴀʟʀᴇᴀᴅʏ ᴀᴠᴀɪʟᴀʙʟᴇ ♻️", callback_data=f"already_available#{from_user}")
            ],
            [
                InlineKeyboardButton("📌 Not Released 📌", callback_data=f"Not_Released#{from_user}"),
                InlineKeyboardButton("♨️ Type Correct Spelling ♨️", callback_data=f"Type_Correct_Spelling#{from_user}")
            ],
            [
                InlineKeyboardButton("⚜️ Not Available In The Hindi ⚜️", callback_data=f"Not_Available_In_The_Hindi#{from_user}")
            ]
        ]
        if query.from_user.id in ADMINS:
            await query.message.edit_reply_markup(InlineKeyboardMarkup(btn))
            await query.answer("Choose a status for this request.")
        else:
            await query.answer("Only admins can respond to requests!", show_alert=True)

    elif query.data.split("#")[0] in ["unavailable", "Not_Released", "Type_Correct_Spelling", "Not_Available_In_The_Hindi", "uploaded", "already_available"]:
        key = query.data.split("#")[0]
        ident, from_user = query.data.split("#")
        if query.from_user.id not in ADMINS:
            return await query.answer("Only admins can respond to requests!", show_alert=True)

        status_configs = {
            "unavailable": {
                "btn_text": "⚠️ Unavailable", "alert_key": "unalert", "answer": "Marked as Unavailable",
                "msg": "Sorry, your requested title is currently unavailable in our database.",
                "tag": "#Unavailable ⚠️", "search": False
            },
            "Not_Released": {
                "btn_text": "📌 Not Released", "alert_key": "nralert", "answer": "Marked as Not Released",
                "msg": "This title has not been released yet. Stay tuned for updates!",
                "tag": "#ComingSoon 🕊️", "search": False
            },
            "Type_Correct_Spelling": {
                "btn_text": "✍️ Wrong Spelling", "alert_key": "wsalert", "answer": "Marked as Wrong Spelling",
                "msg": "We couldn't find this title because of a spelling mistake. Please check the spelling and search again.",
                "tag": "#Wrong_Spelling ✍️", "search": False
            },
            "Not_Available_In_The_Hindi": {
                "btn_text": "🇮🇳 Hindi Not Available", "alert_key": "hnalert", "answer": "Marked as Hindi Not Available",
                "msg": "This title is not available in Hindi right now, so our team cannot upload it yet.",
                "tag": "#Hindi_Not_Available ❌", "search": False
            },
            "uploaded": {
                "btn_text": "✅ Uploaded", "alert_key": "upalert", "answer": "Marked as Uploaded",
                "msg": "Good news! Your requested file has been uploaded by our moderators. Search for it in our group.",
                "tag": "#Uploaded ✅", "search": True
            },
            "already_available": {
                "btn_text": "♻️ Already Available", "alert_key": "alalert", "answer": "Marked as Already Available",
                "msg": "This title is already available in our database. Search for it in our group!",
                "tag": "#Already_Available 💎", "search": True
            }
        }
        cfg = status_configs[key]
        try:
            user = await client.get_users(int(from_user))
            user_mention = user.mention
        except Exception:
            user_mention = f'<a href="tg://user?id={from_user}">User</a>'

        raw_text = query.message.text or query.message.caption or ""
        plain_text = re.sub(r"<[^>]+>", "", raw_text).strip()
        strike_html = f"<b><strike>{html.escape(plain_text)}</strike></b>" if plain_text else "<b>✅ Handled</b>"
        try:
            if query.message.caption:
                await query.message.edit_caption(caption=strike_html)
            else:
                await query.message.edit_text(strike_html)
        except Exception as e:
            logger.info(f"Could not strike request message: {e}")

        btn = [[InlineKeyboardButton(cfg["btn_text"], callback_data=f'{cfg["alert_key"]}#{from_user}')]]
        await query.message.edit_reply_markup(InlineKeyboardMarkup(btn))
        await query.answer(cfg["answer"])

        req_content = html.escape(extract_request_content(raw_text)) or "Your request"
        btn2 = [
            [
                InlineKeyboardButton('ᴊᴏɪɴ ᴄʜᴀɴɴᴇʟ', url=UPDATE_CHNL_LNK),
                InlineKeyboardButton("ᴠɪᴇᴡ ꜱᴛᴀᴛᴜꜱ", url=(query.message.link or UPDATE_CHNL_LNK))
            ]
        ]
        if cfg["search"]:
            btn2.append([InlineKeyboardButton("🔍 ꜱᴇᴀʀᴄʜ ʜᴇʀᴇ 🔎", url=GRP_LNK)])

        pm_text = (
            f"📩 <b>Request Update</b>\n\n"
            f"Hey {user_mention},\n\n"
            f"<blockquote>🎬 <b>Title:</b> <code>{req_content}</code>\n\n"
            f"{cfg['msg']}</blockquote>\n"
            f"{cfg['tag']}"
        )
        try:
            await client.send_message(chat_id=int(from_user), text=pm_text, reply_markup=InlineKeyboardMarkup(btn2), link_preview_options=LinkPreviewOptions(is_disabled=True))
        except (UserIsBlocked, InputUserDeactivated, PeerIdInvalid) as e:
            logger.info(f"Cannot DM requester {from_user}: {e}")
            if SUPPORT_CHAT_ID:
                try:
                    sup_text = f"{pm_text}\n\n<small>User could not be reached in DM (blocked or privacy settings).</small>"
                    await client.send_message(chat_id=int(SUPPORT_CHAT_ID), text=sup_text, reply_markup=InlineKeyboardMarkup(btn2), link_preview_options=LinkPreviewOptions(is_disabled=True))
                except Exception as se:
                    logger.warning(f"Could not post fallback request update: {se}")
        except Exception as e:
            logger.warning(f"Failed to send request status DM to {from_user}: {e}")

    elif query.data.split("#")[0] in ["alalert", "upalert", "unalert", "hnalert", "nralert", "wsalert"]:
        ident, from_user = query.data.split("#")
        alerts = {
            "alalert": "♻️ This title is already available in our database!",
            "upalert": "✅ This request has been uploaded!",
            "unalert": "⚠️ This request is currently unavailable.",
            "hnalert": "❌ This title is not available in Hindi right now.",
            "nralert": "📌 This movie/show has not been released yet.",
            "wsalert": "✍️ Please check your spelling and search again."
        }
        if int(query.from_user.id) == int(from_user):
            await query.answer(alerts[ident], show_alert=True)
        else:
            await query.answer("This status update is not for you.", show_alert=True)

    elif DreamxData.startswith("generate_stream_link"):
        _, file_id = DreamxData.split(":")
        try:
            user_id = query.from_user.id
            username = query.from_user.mention
            log_msg = await client.send_cached_media(chat_id=BIN_CHANNEL, file_id=file_id)
            clean_name = get_name(log_msg)
            dreamx_stream = f"{URL}watch/{str(log_msg.id)}/{quote_plus(clean_name)}?hash={get_hash(log_msg)}"
            dreamx_download = f"{URL}{str(log_msg.id)}/{quote_plus(clean_name)}?hash={get_hash(log_msg)}"
            await query.answer(MSG_ALRT)
            try:
                await log_msg.reply_text(
                    text=f"⚡ <b>Stream Link Generated</b>\n\n👤 <b>User:</b> {username} (<code>{user_id}</code>)\n📁 <b>File:</b> <code>{clean_name}</code>",
                    link_preview_options=LinkPreviewOptions(is_disabled=True),
                    reply_markup=InlineKeyboardMarkup([[
                        InlineKeyboardButton("🚀 Fast Download 🚀", url=dreamx_download),
                        InlineKeyboardButton("🖥️ Watch online 🖥️", url=dreamx_stream)
                    ]])
                )
            except Exception:
                pass
            try:
                await query.message.edit_reply_markup(
                    reply_markup=InlineKeyboardMarkup([
                        [
                            InlineKeyboardButton("🚀 Fast Download 🚀", url=dreamx_download),
                            InlineKeyboardButton("🖥️ Watch online 🖥️", url=dreamx_stream)
                        ],
                        [InlineKeyboardButton('📌 ᴊᴏɪɴ ᴜᴘᴅᴀᴛᴇꜱ ᴄʜᴀɴɴᴇʟ 📌', url=UPDATE_CHNL_LNK)]
                    ])
                )
            except Exception as e:
                logger.info(f"Could not update stream buttons: {e}")
            await asyncio.sleep(DELETE_TIME)
            try:
                await query.message.delete()
            except Exception:
                pass
            return
        except Exception as e:
            logger.error("Callback error: %s", e)
            await query.answer("⚠️ Could not generate stream link right now. Please try again.", show_alert=True)
            return


    elif query.data == "prestream":
        await query.answer(text=script.PRE_STREAM_ALERT, show_alert=True)
        dreamcinezone = await client.send_photo(
            chat_id=query.message.chat.id,
            photo=SUBSCRIPTION,
            caption=script.PRE_STREAM,
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("🚀 Buy Premium 🚀", callback_data="premium_info")]
            ])
        )
        await asyncio.sleep(DELETE_TIME)
        await dreamcinezone.delete()

    elif query.data == "start":
        buttons = [
            [InlineKeyboardButton('★ Aᴅᴅ Mᴇ Tᴏ Yᴏᴜʀ Gʀᴏᴜᴘ ★', url=f'https://t.me/{temp.U_NAME}?startgroup=true', style=enums.ButtonStyle.SUCCESS)],
            [InlineKeyboardButton('Hᴇʟᴘ 📢', callback_data='help'),
             InlineKeyboardButton('Aʙᴏᴜᴛ 💌', callback_data='about')],
            [InlineKeyboardButton('Mᴏꜱᴛ Sᴇᴀʀᴄʜ 🔎', callback_data='topsearch'),
             InlineKeyboardButton('Pʀᴇᴍɪᴜᴍ 🎫', callback_data='premium_info')],
        ]
        _webapp_url = get_telegram_webapp_url()
        if _webapp_url:
            buttons.append([InlineKeyboardButton('🎬 Open Mini WebApp', web_app=WebAppInfo(url=_webapp_url), style=enums.ButtonStyle.PRIMARY)])
        reply_markup = InlineKeyboardMarkup(buttons)
        current_time = datetime.now(TZ)
        curr_time = current_time.hour
        if curr_time < 12:
            gtxt = "ɢᴏᴏᴅ ᴍᴏʀɴɪɴɢ 🌞"
        elif curr_time < 17:
            gtxt = "ɢᴏᴏᴅ ᴀғᴛᴇʀɴᴏᴏɴ 🌓"
        elif curr_time < 21:
            gtxt = "ɢᴏᴏᴅ ᴇᴠᴇɴɪɴɢ 🌘"
        else:
            gtxt = "ɢᴏᴏᴅ ɴɪɢʜᴛ 🌑"
        try:
            PIC = random.choice(PICS)
            await client.edit_message_media(
                query.message.chat.id,
                query.message.id,
                InputMediaPhoto(PIC)
            )
        except Exception:
            pass
        await query.message.edit_text(
            text=script.START_TXT.format(query.from_user.mention, gtxt, temp.U_NAME, temp.B_NAME),
            reply_markup=reply_markup,
            parse_mode=enums.ParseMode.HTML
        )
        await query.answer(MSG_ALRT)

    elif query.data == "donation":
        buttons = [
            [InlineKeyboardButton('🌲 Sᴇɴᴅ Dᴏɴᴀᴛᴇ Sᴄʀᴇᴇɴsʜᴏᴛ Hᴇʀᴇ', url=OWNER_LNK)],
            [InlineKeyboardButton('⇍ ʙᴀᴄᴋ ⇏', callback_data='about')]
        ]
        reply_markup = InlineKeyboardMarkup(buttons)
        try:
            await client.edit_message_media(
                query.message.chat.id,
                query.message.id,
                InputMediaPhoto(QR_CODE)
            )
        except Exception:
            pass
        await query.message.edit_text(
            text=script.DREAMXBOTZ_DONATION.format(query.from_user.mention, QR_CODE, OWNER_UPI_ID),
            reply_markup=reply_markup,
            parse_mode=enums.ParseMode.HTML,
            link_preview_options=LinkPreviewOptions(is_disabled=True)
        )

    elif query.data == "help":
        buttons = [
            [InlineKeyboardButton('🎬 Search in Channel', url=UPDATE_CHNL_LNK),
             InlineKeyboardButton('ʀᴇᴍᴏᴠᴇ ᴀᴅs', callback_data='premium_info')],
            [InlineKeyboardButton('⇋ ʙᴀᴄᴋ ᴛᴏ ʜᴏᴍᴇ ⇋', callback_data='start')]
        ]
        reply_markup = InlineKeyboardMarkup(buttons)
        await query.message.edit_text(
            text=script.HELP_TXT,
            reply_markup=reply_markup,
            link_preview_options=LinkPreviewOptions(is_disabled=True),
            parse_mode=enums.ParseMode.HTML
        )

    elif query.data == "about":
        buttons = [
            [InlineKeyboardButton('‼️ ᴅɪꜱᴄʟᴀɪᴍᴇʀ ‼️', callback_data='disclaimer'),
             InlineKeyboardButton('ᴅᴏɴᴀᴛɪᴏɴ 💰', callback_data='donation')],
            [InlineKeyboardButton('🍁 Update Channel 🍁', url=UPDATE_CHNL_LNK)],
            [InlineKeyboardButton('⇋ ʙᴀᴄᴋ ᴛᴏ ʜᴏᴍᴇ ⇋', callback_data='start')]
        ]
        reply_markup = InlineKeyboardMarkup(buttons)
        await query.message.edit_text(
            text=script.ABOUT_TXT.format(temp.U_NAME, temp.B_NAME, OWNER_LNK),
            reply_markup=reply_markup,
            link_preview_options=LinkPreviewOptions(is_disabled=True),
            parse_mode=enums.ParseMode.HTML
        )

    elif query.data == "give_trial":
        try:
            user_id = query.from_user.id
            has_free_trial = await db.check_trial_status(user_id)
            if has_free_trial:
                await query.answer(
                    "🚸 ʏᴏᴜ'ᴠᴇ ᴀʟʀᴇᴀᴅʏ ᴄʟᴀɪᴍᴇᴅ ʏᴏᴜʀ ꜰʀᴇᴇ ᴛʀɪᴀʟ ᴏɴᴄᴇ !\n\n📌 ᴄʜᴇᴄᴋᴏᴜᴛ ᴏᴜʀ ᴘʟᴀɴꜱ ʙʏ : /plan",
                    show_alert=True
                )
                return
            await db.give_free_trial(user_id)
            await query.answer("✅ Free trial activated!", show_alert=True)
            msg = await client.send_photo(
                chat_id=query.message.chat.id,
                photo=SUBSCRIPTION,
                caption=(
                    "<b>🥳 ᴄᴏɴɢʀᴀᴛᴜʟᴀᴛɪᴏɴꜱ\n\n"
                    "🎉 ʏᴏᴜ ᴄᴀɴ ᴜsᴇ ꜰʀᴇᴇ ᴛʀᴀɪʟ ꜰᴏʀ <u>5 ᴍɪɴᴜᴛᴇs</u> ꜰʀᴏᴍ ɴᴏᴡ !\n\n"
                    "ɴᴇᴇᴅ ᴘʀᴇᴍɪᴜᴍ 👉🏻 /plan</b>"
                ),
                parse_mode=enums.ParseMode.HTML,
                reply_markup=InlineKeyboardMarkup([[
                    InlineKeyboardButton("🚀 Buy Premium 🚀", callback_data="premium_info")
                ]])
            )
            await asyncio.sleep(DELETE_TIME)
            try:
                await msg.delete()
            except Exception:
                pass
        except Exception:
            logger.exception("Error in give_trial callback")


    elif query.data == "source":
        buttons = [
            [InlineKeyboardButton('ᴅʀᴇᴀᴍxʙᴏᴛᴢ 📜', url='https://github.com/DreamXBotz/Auto_Filter_Bot.git')],
            [InlineKeyboardButton('🍁 Update Channel 🍁', url=UPDATE_CHNL_LNK)],
            [InlineKeyboardButton('⇋ ʙᴀᴄᴋ ⇋', callback_data='about')]
        ]
        reply_markup = InlineKeyboardMarkup(buttons)
        await query.message.edit_text(
            text=script.SOURCE_TXT,
            reply_markup=reply_markup,
            link_preview_options=LinkPreviewOptions(is_disabled=True),
            parse_mode=enums.ParseMode.HTML
        )

    elif query.data == "ref_point":
        await query.answer(f'You Have: {referdb.get_refer_points(query.from_user.id)} Refferal points.', show_alert=True)

    elif query.data == "disclaimer":
        btn = [[InlineKeyboardButton("⇋ ʙᴀᴄᴋ ⇋", callback_data="about")]]
        reply_markup = InlineKeyboardMarkup(btn)
        await query.message.edit_text(
            text=script.DISCLAIMER_TXT,
            reply_markup=reply_markup,
            link_preview_options=LinkPreviewOptions(is_disabled=True),
            parse_mode=enums.ParseMode.HTML
        )

    elif query.data == "premium_info":
        try:
            btn = [
                [InlineKeyboardButton('• ʙᴜʏ ᴘʀᴇᴍɪᴜᴍ •', callback_data='buy_info')],
            ]
            _pay_webapp_url = get_telegram_webapp_url("activate-plan")
            if _pay_webapp_url:
                btn.append([InlineKeyboardButton('🌐 Activate Plan (WebApp)', web_app=WebAppInfo(url=_pay_webapp_url))])
            btn.extend([
                [InlineKeyboardButton('⇋ ʙᴀᴄᴋ ᴛᴏ ʜᴏᴍᴇ ⇋', callback_data='start')]
            ])
            reply_markup = InlineKeyboardMarkup(btn)
            await client.edit_message_media(
                chat_id=query.message.chat.id,
                message_id=query.message.id,
                media=InputMediaPhoto(media=SUBSCRIPTION, caption=script.BPREMIUM_TXT, parse_mode=enums.ParseMode.HTML),
                reply_markup=reply_markup
            )
        except Exception:
            logger.exception("Exception in 'premium_info' callback")

    elif query.data == "buy_info":
        try:
            btn = [
                [InlineKeyboardButton('💳 UPI / QR Pay', callback_data='upi_info')],
                [InlineKeyboardButton('⇋ ʙᴀᴄᴋ ᴛᴏ ᴘʀᴇᴍɪᴜᴍ ⇋', callback_data='premium_info')]
            ]
            reply_markup = InlineKeyboardMarkup(btn)
            await client.edit_message_media(
                chat_id=query.message.chat.id,
                message_id=query.message.id,
                media=InputMediaPhoto(media=SUBSCRIPTION, caption=script.PREMIUM_TEXT, parse_mode=enums.ParseMode.HTML),
                reply_markup=reply_markup
            )
        except Exception:
            logger.exception("Exception in 'buy_info' callback")

    elif query.data == "upi_info":
        try:
            btn = [
                [InlineKeyboardButton('📋 Copy UPI ID', copy_text=CopyTextButton(text=OWNER_UPI_ID))],
                [InlineKeyboardButton('• ꜱᴇɴᴅ  ᴘᴀʏᴍᴇɴᴛ ꜱᴄʀᴇᴇɴꜱʜᴏᴛ •', url=PAYMENT_SCREENSHOT_LNK)],
            ]
            _pay_webapp_url = get_telegram_webapp_url("activate-plan")
            if _pay_webapp_url:
                btn.insert(0, [InlineKeyboardButton('💳 Pay & Upload Slip (WebApp)', web_app=WebAppInfo(url=_pay_webapp_url))])
            btn.extend([
                [InlineKeyboardButton('⇋ ʙᴀᴄᴋ ⇋', callback_data='buy_info')]
            ])
            reply_markup = InlineKeyboardMarkup(btn)
            await client.edit_message_media(
                chat_id=query.message.chat.id,
                message_id=query.message.id,
                media=InputMediaPhoto(media=SUBSCRIPTION, caption=script.PREMIUM_UPI_TEXT.format(OWNER_UPI_ID), parse_mode=enums.ParseMode.HTML),
                reply_markup=reply_markup
            )
        except Exception:
            logger.exception("Exception in 'upi_info' callback")

    elif query.data.startswith("grp_pm"):
        _, grp_id = query.data.split("#")
        user_id = query.from_user.id if query.from_user else None
        if not await is_check_admin(client, int(grp_id), user_id):
            return await query.answer(script.NT_ADMIN_ALRT_TXT, show_alert=True)

        btn = await group_setting_buttons(int(grp_id))
        dreamx = await client.get_chat(int(grp_id))
        await query.message.edit(text=await get_settings_text(grp_id, dreamx.title), reply_markup=InlineKeyboardMarkup(btn), parse_mode=enums.ParseMode.HTML)


    elif query.data.startswith("setgs"):
        ident, set_type, status, grp_id = query.data.split("#")
        userid = query.from_user.id if query.from_user else None
        if not await is_check_admin(client, int(grp_id), userid):
            await query.answer(script.NT_ADMIN_ALRT_TXT, show_alert=True)
            return
        if status == "True":
            await save_group_settings(int(grp_id), set_type, False)
            await query.answer("Turned OFF ❌")
        else:
            await save_group_settings(int(grp_id), set_type, True)
            await query.answer("Turned ON ✅")
        settings = await get_settings(int(grp_id))
        if settings is not None:
            btn = await group_setting_buttons(int(grp_id))
            reply_markup = InlineKeyboardMarkup(btn)
            await query.message.edit_reply_markup(reply_markup)
    try:
        await query.answer(MSG_ALRT)
    except Exception:
        pass


async def auto_filter(client, msg, spoll=False):
    """
    Core auto_filter logic with timing/debug logging removed.
    """
    curr_time = datetime.now(TZ).time()

    async def _schedule_delete(sent_obj, orig_msg, delay):
        try:
            await asyncio.sleep(delay)
            try:
                await sent_obj.delete()
            except Exception:
                pass
            try:
                await orig_msg.delete()
            except Exception:
                pass
        except Exception:
            # ignore scheduling errors
            pass
    m = None
    try:
        if not spoll:
            message = msg
            if message.text.startswith("/"):
                return
            if PREFIX_COMMAND_REGEX.match(message.text):
                return
            if len(message.text) < 100:
                message_text = message.text or ""
                search = message_text.lower()
                m = await message.reply_text(script.SEARCHING_TXT.format(html.escape(str(search))))
                search = " ".join([x for x in search.split() if x not in REMOVES_WORDS])
                search = SEARCH_CLEAN_REGEX.sub("", search)
                search = search.replace("-", " ")
                search = re.sub(r"[:']", "", search)
                search = re.sub(r"\s+", " ", search).strip()
                files, offset, total_results = await get_search_results(message.chat.id, search, offset=0, filter=True)
                settings = await get_settings(message.chat.id)
                if not files:
                    if settings.get("spell_check"):
                        ai_sts = await m.edit('🤖 Checking spelling, please wait...')
                        is_misspelled = await ai_spell_check(chat_id=message.chat.id, wrong_name=search)
                        if is_misspelled:
                            await ai_sts.edit(f'✅ <b>Did you mean:</b> <code>{html.escape(str(is_misspelled))}</code>\n🔍 Searching...')
                            message.text = is_misspelled
                            await ai_sts.delete()
                            return await auto_filter(client, message)
                        await ai_sts.delete()
                        if message.from_user:
                            asyncio.create_task(send_no_result_notification(
                                client, message_text, message.from_user.id, message.from_user.first_name))
                        result = await advantage_spell_chok(client, message)
                        return result
                    else:
                        try:
                            await m.edit(script.MVE_NT_FND)
                            if settings.get('auto_delete'):
                                asyncio.create_task(_schedule_delete(m, message, DELETE_TIME))
                        except Exception:
                            pass
                        if message.from_user:
                            asyncio.create_task(send_no_result_notification(
                                client, message_text, message.from_user.id, message.from_user.first_name))
                        return
            else:
                return
        else:
            message = msg.message.reply_to_message
            search, files, offset, total_results = spoll
            m = await message.reply_text(script.SEARCHING_TXT.format(html.escape(str(search))))
            settings = await get_settings(message.chat.id)
            await msg.message.delete()
        key = f"{message.chat.id}-{message.id}"
        FRESH[key] = search
        temp.GETALL[key] = files
        req = message.from_user.id if message.from_user else 0
        try:
            asyncio.create_task(client.send_reaction(chat_id=message.chat.id, message_id=message.id, emoji="🍿"))
        except Exception:
            pass
        if settings.get('button'):
            btn = [
                [
                    InlineKeyboardButton(text=f"{get_size(file.file_size)}┃ " + clean_filename(
                        file.file_name), callback_data=f'file#{file.file_id}'),
                ]
                for file in files
            ]
            btn.insert(0,
                       [
                           InlineKeyboardButton(
                               'Qᴜᴀʟɪᴛʏ', callback_data=f"qualities#{req}#{key}"),
                           InlineKeyboardButton(
                               "Lᴀɴɢᴜᴀɢᴇ", callback_data=f"languages#{req}#{key}"),
                           InlineKeyboardButton(
                               "Sᴇᴀꜱᴏɴ",  callback_data=f"seasons#{req}#{key}")
                       ]
                       )
            btn.insert(0,
                       [
                           InlineKeyboardButton(
                               "ʀᴇᴍᴏᴠᴇ ᴀᴅs", url=f"https://t.me/{temp.U_NAME}?start=premium"),
                           InlineKeyboardButton(
                               "Sᴇɴᴅ Aʟʟ", callback_data=f"sendfiles#{key}")

                       ])
        else:
            btn = []
            btn.insert(0,
                       [
                           InlineKeyboardButton(
                               'Qᴜᴀʟɪᴛʏ', callback_data=f"qualities#{req}#{key}"),
                           InlineKeyboardButton(
                               "Lᴀɴɢᴜᴀɢᴇ", callback_data=f"languages#{req}#{key}"),
                           InlineKeyboardButton(
                               "Sᴇᴀꜱᴏɴ",  callback_data=f"seasons#{req}#{key}")
                       ]
                       )
            btn.insert(0,
                       [
                           InlineKeyboardButton(
                               "ʀᴇᴍᴏᴠᴇ ᴀᴅs", url=f"https://t.me/{temp.U_NAME}?start=premium"),
                           InlineKeyboardButton(
                               "Sᴇɴᴅ Aʟʟ", callback_data=f"sendfiles#{key}")
                       ])

        if offset != "":
            req = message.from_user.id if message.from_user else 0
            if ULTRA_FAST_MODE:
                btn.append(
                    [InlineKeyboardButton("ᴘᴀɢᴇ", callback_data="pages"), InlineKeyboardButton(
                        text="1", callback_data="pages"), InlineKeyboardButton(text="ɴᴇxᴛ ⋟", callback_data=f"next_{req}_{key}_{offset}")]
                )
            else:
                _psize = _results_page_size(settings)
                btn.append(
                    [InlineKeyboardButton("ᴘᴀɢᴇ", callback_data="pages"), InlineKeyboardButton(
                        text=f"1/{math.ceil(int(total_results)/_psize)}", callback_data="pages"), InlineKeyboardButton(text="ɴᴇxᴛ ⋟", callback_data=f"next_{req}_{key}_{offset}")]
                )
        else:
            btn.append([InlineKeyboardButton(
                text="↭ ɴᴏ ᴍᴏʀᴇ ᴘᴀɢᴇꜱ ᴀᴠᴀɪʟᴀʙʟᴇ ↭", callback_data="pages")])

        if settings.get('imdb'):
            imdb_q = clean_search_text(search) or search
            imdb = await get_posterx(imdb_q, file=(files[0]).file_name) if TMDB_POSTER else await get_poster(imdb_q, file=(files[0]).file_name)
        else:
            imdb = None
        cur_time = datetime.now(TZ).time()
        time_difference = timedelta(hours=cur_time.hour, minutes=cur_time.minute, seconds=(cur_time.second+(cur_time.microsecond/1000000))) - \
            timedelta(hours=curr_time.hour, minutes=curr_time.minute,
                      seconds=(curr_time.second+(curr_time.microsecond/1000000)))
        remaining_seconds = "{:.2f}".format(time_difference.total_seconds())
        TEMPLATE = settings.get('template') or script.IMDB_TEMPLATE_TXT
        uid_for_cap = message.from_user.id if message.from_user else 0
        if imdb:
            fmt_kwargs = dict(locals())
            fmt_kwargs.update(
                query=search,
                message=message,
                title=imdb['title'],
                votes=imdb['votes'],
                aka=imdb["aka"],
                seasons=imdb["seasons"],
                box_office=imdb['box_office'],
                localized_title=imdb['localized_title'],
                kind=imdb['kind'],
                imdb_id=imdb["imdb_id"],
                cast=imdb['cast'],
                runtime=imdb['runtime'],
                countries=imdb['countries'],
                certificates=imdb['certificates'],
                languages=imdb['languages'],
                director=imdb['director'],
                writer=imdb['writer'],
                producer=imdb['producer'],
                composer=imdb['composer'],
                cinematographer=imdb['cinematographer'],
                music_team=imdb['music_team'],
                distributors=imdb['distributors'],
                release_date=imdb['release_date'],
                year=imdb['year'],
                genres=imdb['genres'],
                poster=imdb['poster'],
                plot=imdb['plot'] if settings.get('button') else "N/A",
                rating=imdb['rating'],
                url=imdb['url'],
            )
            try:
                temp.IMDB_CAP[uid_for_cap] = TEMPLATE.format(**fmt_kwargs) or None
            except Exception as e:
                logger.error(f"IMDB template error: {e}")
                temp.IMDB_CAP[uid_for_cap] = None
        else:
            temp.IMDB_CAP[uid_for_cap] = None
        cap = await get_cap(settings, remaining_seconds, files, message, total_results, search, offset=1)
        sent = None
        try:
            if imdb and imdb.get('poster'):
                try:
                    if TMDB_POSTER:
                        photo = imdb.get('backdrop') if imdb.get('backdrop') and LANDSCAPE_POSTER else imdb.get('poster')
                    else:
                        photo = imdb.get('poster')
                    sent = await message.reply_photo(photo=photo, caption=cap, reply_markup=InlineKeyboardMarkup(btn), parse_mode=enums.ParseMode.HTML)
                    if m:
                        await m.delete()
                except (MediaEmpty, PhotoInvalidDimensions, WebpageMediaEmpty):
                    pic = imdb.get('poster')
                    poster = pic.replace('.jpg', "._V1_UX360.jpg")
                    sent = await message.reply_photo(photo=poster, caption=cap, reply_markup=InlineKeyboardMarkup(btn), parse_mode=enums.ParseMode.HTML)
                    if m:
                        await m.delete()
                except Exception as e:
                    logger.warning("Failed to send poster, falling back to text: %s", e)
                    sent = await message.reply_text(text=cap, reply_markup=InlineKeyboardMarkup(btn), link_preview_options=LinkPreviewOptions(is_disabled=True), parse_mode=enums.ParseMode.HTML)
                    if m:
                        try:
                            await m.delete()
                        except Exception:
                            pass
            else:
                sent = await message.reply_text(text=cap, reply_markup=InlineKeyboardMarkup(btn), link_preview_options=LinkPreviewOptions(is_disabled=True), parse_mode=enums.ParseMode.HTML)
                if m:
                    await m.delete()
        except Exception as e:
            logger.exception("Failed to send result: %s", e)
            return
        try:
            if settings.get('auto_delete'):
                asyncio.create_task(_schedule_delete(sent, message, DELETE_TIME))
        except KeyError:
            try:
                await save_group_settings(message.chat.id, 'auto_delete', True)
            except Exception:
                pass
            asyncio.create_task(_schedule_delete(sent, message, DELETE_TIME))
        return
    except Exception as e:
        logger.exception("Error in auto_filter: %s", e)
        return

async def ai_spell_check(chat_id, wrong_name):
    async def search_movie(wrong_name):
        search_results = imdb.search_movie(wrong_name)
        if not search_results or not hasattr(search_results, "titles"):
            return []
        movie_list = [movie.title for movie in search_results.titles]
        return movie_list
    movie_list = await search_movie(wrong_name)
    if not movie_list:
        return
    for _ in range(5):
        closest_match = process.extractOne(wrong_name, movie_list)
        if not closest_match or closest_match[1] <= 80:
            return
        movie = closest_match[0]
        files, _, _ = await get_search_results(chat_id=chat_id, query=movie)
        if files:
            return movie
        movie_list.remove(movie)

async def advantage_spell_chok(client, message):
    search = message.text
    query = re.sub(
        r"\b(pl(i|e)*?(s|z+|ease|se|ese|(e+)s(e)?)|((send|snd|giv(e)?|gib)(\sme)?)|movie(s)?|new|latest|br((o|u)h?)*|^h(e|a)?(l)*(o)*|mal(ayalam)?|t(h)?amil|file|that|find|und(o)*|kit(t(i|y)?)?o(w)?|thar(u)?(o)*w?|kittum(o)*|aya(k)*(um(o)*)?|full\smovie|any(one)|with\ssubtitle(s)?)",
        "", message.text, flags=re.IGNORECASE)
    query = query.strip() + " movie"
    try:
        movies = await get_poster(search, bulk=True)
    except Exception as e:
        logger.exception("get_poster failed for query=%s: %s", query, e)
        try:
            k = await message.reply(script.I_CUDNT.format(html.escape(str(search))))
            await asyncio.sleep(60)
            try:
                await k.delete()
            except Exception:
                pass
        except Exception:
            pass
        try:
            await message.delete()
        except Exception:
            pass
        return
    if not movies:
        google = quote_plus(search)
        button = [[InlineKeyboardButton(
            "🔍 Check Spelling on Google 🔍", url=f"https://www.google.com/search?q={google}")]]
        k = await message.reply_text(text=script.I_CUDNT.format(html.escape(str(search))), reply_markup=InlineKeyboardMarkup(button))
        await asyncio.sleep(60)
        try:
            await k.delete()
        except Exception:
            pass
        try:
            await message.delete()
        except Exception:
            pass
        return
    user = message.from_user.id if message.from_user else 0
    buttons = [
        [InlineKeyboardButton(text=movie.title, callback_data=f"spol#{movie.imdb_id}#{user}")
         ] for movie in movies]

    buttons.append([InlineKeyboardButton(
        text="❌ Close", callback_data='close_data')])
    d = await message.reply_text(text=script.CUDNT_FND.format(message.from_user.mention), reply_markup=InlineKeyboardMarkup(buttons))
    await asyncio.sleep(60)
    try:
        await d.delete()
    except Exception:
        pass
    try:
        await message.delete()
    except Exception:
        pass
    
