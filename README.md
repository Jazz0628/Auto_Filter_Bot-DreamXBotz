# 🎬 Tamil Movies Download — Auto Filter & Streaming Bot

Telegram Auto-Filter + Streaming + Premium Subscription bot for **[Tamil Movies Download](https://t.me/tamilmoviesdownloadtorrent)** with a Netflix-style Mini WebApp, caption-audio indexing & search, and UPI / Telegram Stars premium activation.

- 📢 Official Channel: **[@tamilmoviesdownloadtorrent](https://t.me/tamilmoviesdownloadtorrent)**
- 🌐 Payment Page: **https://tamilmoviesdownload.github.io/payment-page**
- 📦 Repository: **https://github.com/Jazz0628/Auto_Filter_Bot-DreamXBotz**

---

## ✨ Features

| 🎬 Search & Audio | 🌐 Mini WebApp | 💎 Premium & Payments |
| :--- | :--- | :--- |
| Instant Auto-Filter search with quality / language / season filters | Netflix-style TMDB catalog with posters, hero banner & search | UPI / QR plans (₹15–₹360) + Telegram Stars |
| **Audio extracted from caption `🔊` line** (e.g. `🔊 Tamil, Telugu`) | Deep-links directly into bot file delivery (`file_0_<file_id>`) | In-app **Payment WebApp** (`/activate-plan`) with QR, UPI copy & slip upload |
| Searches like `tamil` or `dude tamil` match audio languages | `/watch/...` online streaming & fast download pages | Admin **✅ Accept / ❌ Reject** verification buttons with instant activation |
| Audio track info shown in delivered file caption | Modern dark coral/amber branded theme | `/plan`, `/myplan`, referral points & 5-minute free trial |
| `/update_audio` to backfill audio tags on already-indexed files | Setup notice fallback when `TMDB_API_KEY` is not set | Automatic expiry & premium access checks |

---

## 🚀 Deploy on Render (Recommended)

1. Push all repository files to **`https://github.com/Jazz0628/Auto_Filter_Bot-DreamXBotz`** (`main` branch).
2. In [Render](https://render.com), create a **New Web Service** connected to `Jazz0628/test1`.
3. Configure:
   - **Runtime:** `Python 3`
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `python3 bot.py`
   - **Health Check Path:** `/` *(optional; `/` also serves the Mini WebApp or setup page)*
4. Add the environment variables below and click **Deploy**.
5. Make sure your bot is an **Administrator** in:
   - Your movie file channel(s) (listed in `CHANNELS`) so it can auto-index posts.
   - `LOG_CHANNEL` and `BIN_CHANNEL` (can be the same private channel).

> [!IMPORTANT]
> `.env` files are **not** auto-loaded by `bot.py`. Set every variable in the **Render Environment** dashboard (or Heroku Config Vars).

---

## ⚙️ Environment Variables

### Required
| Variable | Description |
| :--- | :--- |
| `BOT_TOKEN` | Bot token from [@BotFather](https://t.me/BotFather) |
| `API_ID` / `API_HASH` | From [my.telegram.org](https://my.telegram.org) |
| `ADMINS` | Space-separated Telegram numeric user IDs of admins (e.g. `123456789`). **Must be set** (default is empty). |
| `DATABASE_URI` | MongoDB Atlas connection string |
| `LOG_CHANNEL` | Log channel ID (e.g. `-1001234567890`) |
| `BIN_CHANNEL` | Storage/log channel for generating stream links (defaults to `LOG_CHANNEL` if supported; set explicitly to `-100...`) |

### Channels, Web & Streaming
| Variable | Default | Description |
| :--- | :--- | :--- |
| `CHANNELS` | *(empty)* | Space-separated source channel IDs/usernames for **auto-indexing** new posts (bot must be admin) |
| `AUTH_CHANNELS` | *(empty)* | Force-subscribe public channel IDs (space-separated) |
| `AUTH_REQ_CHANNELS` | *(empty)* | Force-subscribe private/request channel IDs |
| `URL` or `FQDN` | *(empty)* | Public HTTPS URL of your Render service, e.g. `URL=https://your-app.onrender.com` (required for `WebAppInfo` buttons & stream links) |
| `HAS_SSL` / `NO_PORT` | `False` | Set `HAS_SSL=True` and `NO_PORT=True` on Render/Heroku when using `FQDN` |
| `STREAM_MODE` | `True` | Enable Watch Online / stream links |
| `PREMIUM_STREAM_MODE` | `False` | If `True`, only Premium users can generate stream links |

### Branding, Images & Links (already defaulted to Tamil Movies Download)
| Variable | Default |
| :--- | :--- |
| `BRAND_NAME` | `Tamil Movies Download` |
| `UPDATE_CHNL_LNK` / `GRP_LNK` / `SUPPORT_CHAT` / `OWNER_LNK` | `https://t.me/tamilmoviesdownloadtorrent` |
| `PICS` | Your `postimg.cc` banners (`1.png` … `10.png`) |
| `QR_CODE` | `https://i.postimg.cc/4xmm21x5/qr-code.jpg` (also accepts `PAYMENT_QR_CODE`) |

### Premium & Payments
| Variable | Default | Notes |
| :--- | :--- | :--- |
| `OWNER_UPI_ID` | `tmd-botz@ptaxis` | **⚠️ Set your real UPI ID here** (also falls back to `PAYMENT_ID` env var) |
| `PAYMENT_SCREENSHOT_LNK` | `https://t.me/Jazzz0628` | Where users send their payment screenshot after paying |
| `PAYMENT_PAGE` | `https://tamilmoviesdownload.github.io/payment-page` | External payment instructions page linked in menus & WebApps |
| `PAYMENT_TYPE` | `UPI` | Label shown next to payment address in Payment WebApp |
| `PREMIUM_PLANS` | `{"7":["₹",15],"30":["₹",39],"60":["₹",75],"90":["₹",110],"180":["₹",199],"365":["₹",360]}` | Optional JSON override `{"Days": ["Currency", Price]}` |
| `STAR_PREMIUM_PLANS` | 20⭐/7d, 50⭐/30d, 95⭐/60d, 140⭐/90d, 250⭐/180d | Edit in `info.py` if needed |
| `PREMIUM_LOGS` | Falls back to `LOG_CHANNEL` if unset in DB config — check `info.py` | Where payment slips & star logs are sent |

---

## 🔊 Audio Indexing & Search

- On indexing (both `/index` and automatic channel post indexing), the bot reads the `🔊` line of the post **caption** (not `💬` subtitle languages), normalizes language aliases, and stores an `audio` field on the MongoDB document.
- Users can search by language alone (`tamil`, `telugu`) or combined with a title (`dude tamil`), or tap the **🗣 Language** filter buttons.
- Delivered files automatically include `🔊 Audio: ...` in their caption when audio info is known (configurable via `CAPTION` `{audio}` placeholder in `Script.py`).
- **After deploying this update for the first time**, send `/update_audio` to the bot as an admin to backfill audio metadata for files already stored in MongoDB. (You can also re-index channels if desired.)

---

## 🌐 Mini WebApp & Payment WebApp

Both run inside the bot's existing `aiohttp` web server (no extra port or worker needed).

- **`GET /`** — Branded Netflix-style TMDB catalog (`/api/tmdb-trending`, `/api/tmdb-search`, `/api/search`). Selecting a file deep-links to `https://t.me/<bot>?start=file_0_<file_id>` so file protection, force-subscribe, and auto-delete stay intact. Without `TMDB_API_KEY`, a branded notice page is served.
- **`GET /activate-plan`** — Native Telegram Payment Mini WebApp (`WebAppInfo`). Users choose a plan, view your QR code, tap-to-copy UPI ID, and upload a payment screenshot. `initData` HMAC-SHA256 is verified with `BOT_TOKEN` (prevents user-ID spoofing), and the slip is forwarded to admins with **✅ Accept / ❌ Reject** buttons (`accept_payment-` / `reject_payment-` callbacks) that update `expiry_time` in the database.
- **Streaming routes** `/{path:\S+}` and `/watch/{path:\S+}` remain registered after WebApp routes so they never shadow each other.

Telegram requires a public **HTTPS** domain (`URL=https://...` or `FQDN=...onrender.com` with `HAS_SSL=True`) for `WebAppInfo` buttons to appear. On plain `http://` URLs, the bot falls back to regular URL buttons so nothing breaks.

---

## 🎮 Useful Commands

| Command | Who | Purpose |
| :--- | :--- | :--- |
| `/start` | Everyone | Main menu with Mini WebApp, Help, About, Premium & Channel buttons |
| `/plan`, `/myplan` | Everyone | View plans / payment options, or check current Premium expiry |
| `/update_audio` | Admin | Extract `🔊` audio tags from stored file captions (or reply to a message / provide post links) |
| `/index`, `/index_set_channel` | Admin | Index channels manually / bind channel |
| `/settings` | Everyone (group) | Group filter settings (button mode, IMDb, caption, welcome, etc.) |
| `/stats`, `/broadcast`, `/ban`, `/add_premium` | Admin | Moderation, broadcast & membership management |

> **Note:** Internal Python package folder `dreamxbotz/` and default MongoDB `COLLECTION_NAME=dreamcinezone_files` are kept unchanged on purpose so all imports and existing indexed database records continue working without migration.

---

## 📜 Credits & License

Licensed under the [MIT License](LICENSE). Built on open-source Telegram bot and streaming components (DreamXBotz Auto Filter, Advance-Filter WebApp, and Kurigram/Pyrogram ecosystem). Special thanks to all upstream open-source contributors.
