class script(object):
    START_TXT = """👋 <b>Hey {0}, {1}</b>

<blockquote>🎬 <b>Welcome to <a href="https://t.me/tamilmoviesdownloadtorrent">Tamil Movies Download</a></b> — your instant Movie &amp; Web Series Auto-Filter, Stream &amp; Download bot!

🔍 Search any title directly here or add me to your group for instant results with <b>Language, Quality &amp; Season</b> filters.</blockquote>

💎 <b>Go Premium</b> for zero ads, no verification &amp; high-speed direct links.
🤖 <b>Bot</b> : <a href="https://t.me/{2}">{3}</a>"""

    GSTART_TXT = """👋 <b>Hello {0}, welcome!</b>

<blockquote>🤖 I am <a href="https://t.me/{1}">{2}</a> — official bot of <b><a href="https://t.me/tamilmoviesdownloadtorrent">Tamil Movies Download</a></b>.

🔍 Just type a <b>Movie</b> or <b>Web Series</b> name in this group and I'll bring the files instantly with Audio &amp; Quality filters!</blockquote>

💡 <b>Try:</b> <code>Dude Tamil</code> or <code>Series Name S01</code>"""

    HELP_TXT = """📖 <b>How to Use — Tamil Movies Download</b>

<blockquote>✨ <b>Welcome to Tamil Movies Download!</b>
Your all-in-one Movie, Web Series, Streaming &amp; Fast Download assistant.</blockquote>

🎬 <b>How to Search</b>
• Send the exact movie/series name in the group or bot PM.
• For best results, check the correct title &amp; year on Google first.

📝 <b>Search Formats That Work Best</b>
• 🎥 <b>Movies</b> : <code>Jawan 2023</code> or <code>Dude Tamil</code>
• 🎧 <b>By Audio</b> : <code>Movie Name Tamil</code>, <code>Title Hindi</code>, <code>Title Telugu</code>
• 📺 <b>Web Series</b> : <code>Series Name S01</code> or <code>Series Name S01E04</code>

🎯 <b>Smart Filter Buttons</b>
After searching, tap the filter buttons on top of results:
• 🗣 <b>Language</b> — Tamil, Telugu, Hindi, English, Malayalam, Kannada &amp; more
• 🎞 <b>Quality</b> — 480p, 720p, 1080p, 4K
• 📀 <b>Season</b> — Pick a specific season for series

⚡ <b>Stream &amp; Download</b>
Open any file to get <b>Watch Online</b> and <b>Fast Download</b> buttons (where enabled). Files auto-delete after a few minutes — forward them to <b>Saved Messages</b>!

💎 <b>User Commands</b>
• /start — Start the bot / open home menu
• /plan — View Premium plans &amp; benefits
• /myplan — Check your active Premium status
• /settings — Group filter settings (admins)

🔗 <b>Links</b>
🎬 <a href="https://t.me/tamilmoviesdownloadtorrent">Official Channel</a> • 💳 <a href="https://tamilmoviesdownload.github.io/payment-page">Payment Page</a>"""

    ABOUT_TXT = """🤖 <b>About {1}</b>

<blockquote>🎬 <b>Brand</b> : <a href="https://t.me/tamilmoviesdownloadtorrent">Tamil Movies Download</a>
🤖 <b>Bot</b> : <a href="https://t.me/{0}">{1}</a>
👨‍💻 <b>Owner / Support</b> : <a href="{2}">Tamil Movies Download</a>
⚡ <b>Framework</b> : <a href="https://kurigram.icu/">Kurigram Async</a>
🐍 <b>Language</b> : <a href="https://www.python.org/">Python 3</a>
🗄️ <b>Database</b> : <a href="https://www.mongodb.com/">MongoDB</a>
🌐 <b>Server</b> : <a href="https://render.com/">Render Cloud</a>
🏷️ <b>Version</b> : <code>v2.0 • Premium</code></blockquote>

⚡ <b>Powered By:</b> <a href="https://t.me/tamilmoviesdownloadtorrent"><b>Tamil Movies Download</b></a>"""

    RESTART_TXT = """✅ <b>Bot Restarted &amp; Online!</b>

<blockquote>🤖 <b>Bot</b> : {0}
📅 <b>Date</b> : <code>{1}</code>
⏰ <b>Time</b> : <code>{2}</code>
🌐 <b>Timezone</b> : <code>{3}</code>
🛠️ <b>Build Status</b> : <code>v2.0 [ Stable ]</code></blockquote>

⚡ <a href="https://t.me/tamilmoviesdownloadtorrent">Tamil Movies Download</a>"""

    MULTI_STATUS_TXT = """📊 <b>System Statistics — Tamil Movies Download</b>

<blockquote>👥 <b>Community</b>
• Total Users : <code>{0}</code>
• Total Groups : <code>{1}</code>
• Premium Users : <code>{2}</code></blockquote>

<blockquote>🗄 <b>Database 1</b>
• Total Files : <code>{3}</code>
• DB Storage Used : <code>{4}</code>
• Cluster Used : <code>{5}</code> / 512.00 MB
• Free Storage : <code>{6}</code></blockquote>

<blockquote>🗄 <b>Database 2</b>
• Total Files : <code>{7}</code>
• DB Storage Used : <code>{8}</code>
• Cluster Used : <code>{9}</code> / 512.00 MB
• Free Storage : <code>{10}</code></blockquote>

<blockquote>⚙️ <b>Bot Health</b>
• Uptime : <code>{11}</code>
• RAM Usage : <code>{12}%</code>
• CPU Usage : <code>{13}%</code></blockquote>

📦 <b>Combined Total Files</b> : <code>{14}</code>"""

    STATUS_TXT = """📊 <b>System Statistics — Tamil Movies Download</b>

<blockquote>👥 <b>Community</b>
• Total Users : <code>{0}</code>
• Total Groups : <code>{1}</code>
• Premium Users : <code>{2}</code></blockquote>

<blockquote>🗄 <b>Files Database</b>
• Total Files : <code>{3}</code>
• DB Storage Used : <code>{4}</code>
• Cluster Used : <code>{5}</code> / 512.00 MB
• Free Storage : <code>{6}</code></blockquote>

<blockquote>⚙️ <b>Bot Health</b>
• Uptime : <code>{7}</code>
• RAM Usage : <code>{8}%</code>
• CPU Usage : <code>{9}%</code></blockquote>"""

    LOG_TEXT_G = """🆕 <b>#NewGroup Connected</b>

<blockquote>🏷 <b>Group</b> : {0}
🆔 <b>ID</b> : <code>{1}</code>
👥 <b>Total Members</b> : <code>{2}</code>
➕ <b>Added By</b> : {3}</blockquote>"""

    LOG_TEXT_P = """👤 <b>#NewUser Started Bot</b>

<blockquote>🆔 <b>ID</b> : <code>{0}</code>
🙋 <b>Name</b> : {1}</blockquote>"""

    NT_ADMIN_ALRT_TXT = """⚠️ You must be an admin in this group to use this button!"""

    NT_ALRT_TXT = """⚠️ Not for you! Please make your own request."""

    ALRT_TXT = """👋 Hello {0},

This search was requested by someone else. Please type your own movie name to get results! 🎬"""

    OLD_ALRT_TXT = """⏰ Hey {0},

This search message has expired. Please send your movie request again. 🔄"""

    PRE_STREAM = """🔒 <b>Premium Feature</b>

<blockquote>✨ Streaming / Watch Online for this file is reserved for <b>Premium Members</b>.

💎 Upgrade now to unlock instant streaming, ad-free downloads &amp; more!</blockquote>

👉 Check plans with /plan"""

    PRE_STREAM_ALERT = """⚠️ Premium content! Upgrade to Premium to unlock Watch Online."""

    CUDNT_FND = SPELLING_ERROR_TXT = """🤔 <b>Hey {0}, did you mean one of these?</b>

<blockquote>✏️ We couldn't find an exact match, but we found similar titles below. Tap the correct one!</blockquote>"""

    DEL_MSG = """⏳ <b>This file will be deleted in {0}.</b>

<blockquote>📥 Please forward it to <b>Saved Messages</b> or your personal chat and download it from there before it expires.</blockquote>"""

    I_CUDNT = """❌ <b>No files found for:</b> <code>{0}</code>

<blockquote>🔎 <b>Try these quick tips:</b>
• Check spelling &amp; exact title on Google
• 🎥 Movies : <code>Jawan 2023</code> or <code>Leo Tamil</code>
• 📺 Series : <code>Mirzapur S01</code> or <code>Loki S01E04</code>
• Avoid special symbols like <code>: ( ) ! , . /</code></blockquote>"""

    MVE_NT_FND = NOT_FOUND_TXT = """😔 <b>This title is not available in our database yet.</b>

<blockquote>🔎 Double-check the spelling, or try searching with year / season.

📢 Stay tuned to <a href="https://t.me/tamilmoviesdownloadtorrent">Tamil Movies Download</a> — new movies are uploaded regularly!</blockquote>"""

    ALREADY_AVAILABLE_TXT = """👋 <b>Hey {0}, your requested files are available!</b>

<blockquote>📂 <b>Files Found</b> : <code>{1}</code>
🔍 <b>Search</b> : <code>{2}</code></blockquote>

⚠️ <b>This is a support group</b> — files cannot be delivered here directly.

👉 <b>Search in our bot PM or movie group:</b> <a href="https://t.me/tamilmoviesdownloadtorrent">Tamil Movies Download</a>"""

    MAINTENANCE_TXT = """🛠️ <b>Scheduled Maintenance</b>

<blockquote>Hey {0}, we are currently upgrading our servers to serve you better.

⏳ Please try again after a short while. Thank you for your patience! 💛</blockquote>"""

    PM_SEARCH_DISABLED_TXT = """🙋 <b>Hey {0},</b>

<blockquote>🔒 Direct search in bot PM is currently disabled.

🎬 Please join our movie group / channel and search there to get instant files 👇</blockquote>"""

    PM_LOG_TXT = """💬 <b>#PM_Message</b>

<blockquote>👤 <b>Name</b> : {0}
🆔 <b>ID</b> : <code>{1}</code>
📝 <b>Message</b> : {2}</blockquote>"""

    LINK_EXPIRED_TXT = """⏰ <b>This link has expired!</b> Please request the file again."""

    REFER_TXT = """🎁 <b>Invite Friends &amp; Earn Premium</b>

<blockquote>🔗 <b>Your Referral Link:</b>
<code>https://t.me/{0}?start=reff_{1}</code>

🪙 Get <b>10 points</b> for every friend who joins.
🏆 Reach <b>100 points</b> to earn <b>1 Month Premium</b> free!</blockquote>"""

    REFER_SELF_ALRT = """🤣 <b>You can't refer yourself!</b> Share your link with friends."""

    REFER_ALREADY_ALRT = """⚠️ <b>You have already been invited!</b>"""

    REFER_ALREADY_JOINED_ALRT = """ℹ️ <b>You have already started/joined before — referral not counted.</b>"""

    REFER_CONGRATS_ALRT = """🎉 <b>Congratulations!</b> You earned <b>10 referral points</b> for inviting {0}!"""

    REFER_INVITED_ALRT = """✅ <b>You were successfully invited by {0}!</b>"""

    FORCESUB_TXT = """🔐 <b>Hey {0}, join required channel(s) to continue</b>

<blockquote>📢 You must join our official channel(s) below to unlock this file.

✅ After joining, tap <b>Try Again</b> (or click your link again).</blockquote>"""

    BOT_ADD_TXT = """❤️ <b>Thank you for adding me to {0}!</b>

<blockquote>🔍 Send any movie or series name in this group to get instant files.

💬 Questions or issues? Contact <a href="https://t.me/tamilmoviesdownloadtorrent">Tamil Movies Download</a></blockquote>"""

    CHAT_RESTRICTED_TXT = """🚫 <b>Chat Restricted</b>

<blockquote>This group has been restricted by my admin. For more info, contact support.</blockquote>

👉 <a href="https://t.me/tamilmoviesdownloadtorrent">Contact Support</a>"""

    LEAVE_CHAT_TXT = """👋 <b>Goodbye friends!</b>

<blockquote>My admin asked me to leave this group. Contact support if you want me back.</blockquote>"""

    SEARCHING_TXT = """🔎 <i>Searching for</i> <code>{0}</code> ..."""

    TOP_ALRT_MSG = """🔍 Searching top trending queries..."""

    MELCOW_ENG = """👋 <b>Welcome {0}!</b>

<blockquote>🎬 Glad to have you in <b>{1}</b>!

🔍 Type any movie or series name below to get instant download &amp; stream links.</blockquote>

💬 <b>Need help?</b> <a href="https://t.me/tamilmoviesdownloadtorrent">Contact here</a>"""

    DISCLAIMER_TXT = """⚖️ <b>Disclaimer</b>

<blockquote>This bot only indexes files already publicly available on Telegram — it does not host, upload, or own any content.

All files belong to their respective owners/channels. We respect copyright laws and DMCA. If any content infringes your copyright, please contact us on our official channel and it will be removed promptly.</blockquote>

📢 <b>Contact:</b> <a href="https://t.me/tamilmoviesdownloadtorrent">Tamil Movies Download</a>"""

    DREAMXBOTZ_DONATION = DONATE_TXT = """💖 <b>Support Tamil Movies Download</b>

<blockquote>👋 Hey {0},

Help us keep servers running fast and bring new movies &amp; web series non-stop in high quality! Any small donation means a lot. 🙏</blockquote>

💳 <b>Payment Options</b>
• 📷 <a href="{1}">Scan QR Code</a>
• 💸 <b>UPI ID</b> : <code>{2}</code>
• 🌐 <a href="https://tamilmoviesdownload.github.io/payment-page">Official Payment Page</a>

⚠️ <b>After donating, please send a screenshot to</b> <a href="https://t.me/tamilmoviesdownloadtorrent">Tamil Movies Download</a>"""

    NORSLTS = """🔕 <b>#NoResults</b>

<blockquote>🆔 <b>ID</b> : <code>{0}</code>
👤 <b>Name</b> : {1}
💬 <b>Message</b> : {2}</blockquote>"""

    CAPTION = """📁 <b><a href="https://t.me/tamilmoviesdownloadtorrent">{file_name}</a></b>

<blockquote>
💾 <b>Size:</b> <code>{file_size}</code>
🔊 <b>Audio:</b> <b>{audio}</b>
</blockquote>

⚜️ <b>Powered By:</b> <a href="https://t.me/tamilmoviesdownloadtorrent"><b>Tamil Movies Download</b></a>"""

    MOVIE_UPDATE_NOTIFY_TXT = """🎬 <b><a href="{imdb_url}">New {tag} Added!</a></b> <a href="{poster_url}">📥</a>

<blockquote>✨ <b>Title</b> : <code>{filename} {year}</code>
🎭 <b>Genres</b> : {genres}
📺 <b>OTT</b> : {ott}
🎞️ <b>Quality</b> : {quality}
🔊 <b>Audio</b> : {language}
⭐️ <b>Rating</b> : {rating}{episodes}</blockquote>

🔍 <b>Search Now</b> → {search_link}

⚡ <a href="https://t.me/tamilmoviesdownloadtorrent">Tamil Movies Download</a>"""

    IMDB_TEMPLATE_TXT = """🎬 <b><a href="{url}">{title}</a></b> (<a href="{url}/releaseinfo">{year}</a>)

<blockquote>⭐️ <b>Rating</b> : <a href="{url}/ratings">{rating}</a>
🎭 <b>Genres</b> : {genres}
🔊 <b>Audio</b> : {languages}
⏱️ <b>Duration</b> : {runtime}
⏳ <b>Shown in</b> : {remaining_seconds} <i>sec</i></blockquote>

🙋 <b>Requested By</b> : {message.from_user.mention}
⚡ <b>Powered By</b> : <a href="https://t.me/tamilmoviesdownloadtorrent">Tamil Movies Download</a>"""

    LOGO = r"""
    ============================================================
       _____        __  __ ___ _    ___
      |_   _|_ _  _|  \/  (_) | _(_) _/ __|
        | || ' \ / _ \ |\/| | | |/ /  \__ \
        |_||_||_|_\___/_|  |_|_|_\_\_|___/

        TAMIL MOVIES DOWNLOAD - AUTO FILTER BOT
        https://t.me/tamilmoviesdownloadtorrent
    ============================================================
            BOT WORKING PROPERLY... (v2.0 PREMIUM)
    """

    # PLANS

    PREMIUM_TEXT = """💎 <b>Choose Your Payment Method</b>

<blockquote>🎟 <b>Available Plans (Tamil Movies Download)</b>
• 1 Week (7 Days) — <b>₹15</b>
• 1 Month (30 Days) — <b>₹39</b>
• 2 Months (60 Days) — <b>₹75</b>
• 3 Months (90 Days) — <b>₹110</b>
• 6 Months (180 Days) — <b>₹199</b>
• 12 Months (365 Days) — <b>₹360</b></blockquote>

🌐 <a href="https://tamilmoviesdownload.github.io/payment-page">Official Payment Page</a>

👇 <b>Select UPI / WebApp or Telegram Stars below:</b>"""

    PREMIUM_STAR_TEXT = """⭐ <b>Pay with Telegram Stars</b>

<blockquote>Tap any Star package button below to pay instantly with Telegram Stars. Premium activates automatically right after payment!

💬 Facing any payment issue? Contact <a href="https://t.me/tamilmoviesdownloadtorrent">Tamil Movies Download</a> with a screenshot.</blockquote>"""

    PREMIUM_UPI_TEXT = """💳 <b>UPI Payment — Tamil Movies Download</b>

<blockquote>Pay securely using GPay, PhonePe, Paytm or any UPI app.

🔑 <b>UPI ID:</b> <code>{0}</code>
📷 Scan the QR shown or tap below to pay via our WebApp / Payment Page.

🌐 <a href="https://tamilmoviesdownload.github.io/payment-page">Official Payment Page</a></blockquote>

📝 <b>Steps after payment:</b>
1️⃣ Take a screenshot of successful payment.
2️⃣ Tap <b>Pay Using WebApp</b> below to upload your slip instantly, or send it to <a href="https://t.me/tamilmoviesdownloadtorrent">Tamil Movies Download</a>.
3️⃣ Admin will verify &amp; activate your Premium plan. ✅"""

    PREMIUM_END_TEXT = """👋 <b>Hey {0},</b>

<blockquote>⌛ Your <b>Premium membership has expired</b>. Thank you for supporting Tamil Movies Download! 💛

Renew anytime to keep enjoying ad-free direct files and high-speed streaming.</blockquote>

👉 Use /plan to view plans and renew.

🎬 <a href="https://t.me/tamilmoviesdownloadtorrent">Tamil Movies Download</a>"""

    BPREMIUM_TXT = """💎 <b>Upgrade to Premium — Tamil Movies Download</b>

<blockquote>✨ <b>Premium Benefits:</b>
• 🚫 No Ads &amp; No Shortener Verification
• ⚡ Instant Direct Files
• 🎬 Watch Online / Multi-Player Streaming
• ⚡ High-Speed Download Links
• 🔓 Bypass Force-Sub &amp; Premium Features
• 💬 Priority Support</blockquote>

<blockquote>🏷️ <b>Plans &amp; Pricing:</b>
• 7 Days — <b>₹15</b>
• 30 Days (1 Month) — <b>₹39</b>
• 60 Days (2 Months) — <b>₹75</b>
• 90 Days (3 Months) — <b>₹110</b>
• 180 Days (6 Months) — <b>₹199</b>
• 365 Days (1 Year) — <b>₹360</b></blockquote>

🧾 Check active plan → /myplan
💳 <a href="https://tamilmoviesdownload.github.io/payment-page">Official Payment Page</a>

👇 <b>Tap below to activate your plan:</b>"""

    PREPLANS_TXT = """👋 <b>Hey {0},</b>

<blockquote>💎 <b>Tamil Movies Download — Premium Plans</b>
• 7 Days — <b>₹15</b>
• 30 Days — <b>₹39</b>
• 60 Days — <b>₹75</b>
• 90 Days — <b>₹110</b>
• 180 Days — <b>₹199</b>
• 365 Days — <b>₹360</b></blockquote>

<blockquote>💳 <b>Payment Details</b>
• <b>UPI ID</b> : <code>{1}</code>
• <b>QR Code</b> : <a href="{2}">Tap to Scan</a>
• <b>Payment Page</b> : <a href="https://tamilmoviesdownload.github.io/payment-page">Open Payment Page</a></blockquote>

✅ Pay according to your chosen plan and send the payment screenshot for instant activation.
🔍 Check your plan anytime with /myplan"""

    PREMIUM_TXT = PREPLANS_TXT

    SOURCE_TXT = """🎬 <b>Tamil Movies Download</b>

<blockquote>Official Movie, Web Series &amp; Auto-Filter Bot.

🔹 <b>Official Channel</b> : <a href="https://t.me/tamilmoviesdownloadtorrent">Tamil Movies Download</a>
🔹 <b>Maintained By</b> : <a href="https://t.me/tamilmoviesdownloadtorrent">@tamilmoviesdownloadtorrent</a></blockquote>"""

    VERIFICATION_TEXT = """🔐 <b>Hey {0}, verification required</b>

<blockquote>Please complete today's verification to get <b>unlimited access</b> until your next verification.

🛡️ <b>Verification Progress :</b> <code>1/3</code> ✓</blockquote>

💎 <b>Tired of verifying?</b> Buy Premium with /plan for direct files without verification!"""

    VERIFY_COMPLETE_TEXT = """✅ <b>Verification 1/3 Complete!</b>

<blockquote>🎉 Nice work {0}!

You now have unlimited access until your next verification.</blockquote>"""

    SECOND_VERIFICATION_TEXT = """🔐 <b>Hey {0}, step 2 verification</b>

<blockquote>Tap the verify button below to continue getting files.

🛡️ <b>Verification Progress :</b> <code>2/3</code> ✓</blockquote>

💎 Want to skip this? Get Premium via /plan!"""

    SECOND_VERIFY_COMPLETE_TEXT = """✅ <b>Verification 2/3 Complete!</b>

<blockquote>🎉 Great going {0}!

You now have unlimited access until your next verification.</blockquote>"""

    THIRDT_VERIFICATION_TEXT = """🔐 <b>Hey {0}, final verification</b>

<blockquote>One last step! Complete this verification to enjoy files for the rest of today.

🛡️ <b>Verification Progress :</b> <code>3/3</code> ✓</blockquote>

💎 Want zero verification forever? Get Premium via /plan!"""

    THIRDT_VERIFY_COMPLETE_TEXT = """✅ <b>All Verifications Complete!</b>

<blockquote>🎉 Awesome {0}! You have unlimited access for the rest of today. Enjoy watching! 🍿</blockquote>"""

    VERIFIED_LOG_TEXT = """✅ <b>#User_Verified</b>

<blockquote>👤 <b>User</b> : {0} [<code>{1}</code>]
📅 <b>Date</b> : <code>{2}</code>
🛡️ <b>Step</b> : <code>{3}</code> Completed</blockquote>

#Verification_{3}_Completed"""

    ADMIN_CMD = """🛡️ <b>Admin Commands Panel</b>

<blockquote>⚙️ <b>Bot &amp; Database</b>
• /start - Check bot status
• /stats - Users, groups, files &amp; DB stats
• /alive - Check if bot is alive
• /restart - Restart the bot
• /logs - Recent bot error logs
• /maintenance - Toggle maintenance mode
• /index - Index a channel (reply to message)
• /update_audio - Backfill audio tags for old files
• /del_msg - Remove file delete notifications
• /movie_update - Toggle movie update posts
• /pm_search - Toggle PM search
• /verify - Toggle group verification</blockquote>

<blockquote>👥 <b>Users, Chats &amp; Broadcast</b>
• /users - List bot users
• /chats - List connected groups
• /leave - Leave a chat
• /disable - Disable a chat
• /ban - Ban a user
• /unban - Unban a user
• /broadcast - Broadcast message to all users
• /grp_broadcast - Broadcast to all groups
• /send - Send message to a specific user
• /delete - Delete specific files from DB
• /deletefiles - Delete CamRip / PreDVD files</blockquote>

<blockquote>💎 <b>Premium Management</b>
• /add_premium - Grant premium to a user
• /remove_premium - Remove user premium
• /premium_users - List premium users
• /get_premium - Check a user's premium status</blockquote>

💡 Audio backfill tip: run <code>/update_audio</code> once after deploy to tag existing files."""

    GROUP_CMD = """⚙️ <b>Group Commands &amp; Settings</b>

<blockquote>• /settings - Open group settings panel
• /connect - Connect group to manage from PM
• /details - View current group settings
• /set_caption - Set custom file caption (supports <code>{file_name}</code>, <code>{file_size}</code>, <code>{audio}</code>)
• /set_shortner - Set 1st shortener website &amp; API
• /set_shortner_2 - Set 2nd shortener
• /set_shortner_3 - Set 3rd shortener
• /set_tutorial - Set 1st verification tutorial link
• /set_tutorial_2 - Set 2nd tutorial link
• /set_tutorial_3 - Set 3rd tutorial link
• /set_time - Set 1st verification time gap
• /set_time_2 - Set 2nd verification time gap
• /set_log_channel - Set verification log channel
• /set_fsub - Set force-subscribe channel
• /remove_fsub - Remove force-subscribe channel
• /reset_group - Reset group settings to default</blockquote>

📢 <b>Official Channel:</b> <a href="https://t.me/tamilmoviesdownloadtorrent">Tamil Movies Download</a>"""
