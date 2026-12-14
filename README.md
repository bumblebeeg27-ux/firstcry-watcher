# FirstCry Restock Watcher 🚗

Get a **Telegram alert the moment a sold-out FirstCry item comes back in stock**, so you can buy it before it sells out again.

It runs for free on GitHub Actions every 5 minutes. No computer needs to stay on.

---

## How it works

```
every 5 min ──► GitHub Actions runs watch.py
                   │
                   ├─ opens each product page in products.json
                   ├─ works out: in stock / out of stock
                   ├─ compares with last time (state.json)
                   │
                   ├─ out ➜ in ?  ──► 📲 Telegram alert with "Buy now" link
                   └─ saves the new state.json back to the repo
```

- You get **one alert** when an item comes back in stock, not a message every 5 minutes.
- Stock is read from the page's product data (schema.org `availability`) when it's there. Otherwise the script looks for words on the page like *Add to Cart*, *Buy Now*, *Out of Stock*, *Sold Out* or *Notify Me*.

---

## Files

| File | What it is |
|---|---|
| `watch.py` | The watcher script (Python 3; no packages to install) |
| `products.json` | **Your list of items to watch**: edit this |
| `state.json` | Last known stock status of each item; updated automatically, don't edit |
| `.github/workflows/watch.yml` | Runs the watcher every 5 minutes |
| `.github/workflows/test-telegram.yml` | Sends one test message to Telegram (run it by hand) |

---

## Setup

### 1. Create a Telegram bot

1. In Telegram, search for **@BotFather** (it has a blue tick) and open it.
2. Send `/newbot`.
3. Give it a **name**, e.g. `My Restock Alerts`.
4. Give it a **username** that ends in `bot`, e.g. `my_restock_alert_bot`.
5. BotFather replies with a **bot token** like:
   ```
   1234567890:AAH-ExampleTokenXyz_abc123
   ```
   Keep it private: anyone with it can control your bot.
   (Lost it? In BotFather send `/mybots` → choose your bot → **API Token**.)

### 2. Find your Telegram chat ID

1. Open **your new bot** in Telegram (tap the `t.me/...` link BotFather gave you) and tap **Start**, or send `/start`.
2. Open this address in a browser, with your token in place of `<TOKEN>` (remove the `< >`):
   ```
   https://api.telegram.org/bot<TOKEN>/getUpdates
   ```
3. Find `"chat":{"id":123456789`. That number is your **chat ID**.

| You see | Meaning |
|---|---|
| `{"ok":true,"result":[]}` | The bot hasn't got a message yet. Send it `/start` or `hi`, then reload |
| `"chat":{"id":...` | ✅ That's your chat ID |
| `error_code: 401 / 404` | The token is wrong. Copy it from BotFather again |

### 3. Add the secrets to GitHub

In this repository: **Settings → Secrets and variables → Actions → Secrets tab → New repository secret**

| Name | Value |
|---|---|
| `TELEGRAM_BOT_TOKEN` | your bot token |
| `TELEGRAM_CHAT_ID` | your chat ID |

> Use **Secrets**, not *Variables*. The workflow reads `secrets.*`, and secrets stay hidden even though this repo is public.

### 4. Test Telegram

**Actions → Test Telegram → Run workflow.**
You should get *"✅ FirstCry watcher is connected"* in Telegram.

### 5. Add the items to watch

Edit `products.json`. Each item gets its own `{ ... }`, with a comma between items and **no comma after the last one**:

```json
[
  {"name": "Hot Wheels Car 1", "url": "https://www.firstcry.com/...link-1"},
  {"name": "Hot Wheels Car 2", "url": "https://www.firstcry.com/...link-2"}
]
```

- To get a link: in the FirstCry app or website, open the item → **Share → Copy link**.
- `name` is only the label shown in your Telegram alert. If you leave it out, the page title is used.

Commit and push. That's it.

### 6. Check it's working

**Actions → FirstCry restock watch → Run workflow**, then open the run → **Check stock**:

```
[out    ] Hot Wheels Car 1  (text: ['out of stock', 'notify me'])
[in     ] Hot Wheels Car 2  (schema.org InStock)
```

Check each status against the FirstCry app. If an item shows `unknown` or `error`, see *Troubleshooting* below.

---

## Day-to-day

- **Add or remove items:** edit `products.json` and push. The next run picks it up.
- **See recent checks:** go to the **Actions** tab and open a run's *Check stock* step.
- **Pause the watcher:** **Actions → FirstCry restock watch → ⋯ → Disable workflow**. Choose *Enable workflow* to resume.
- **When an alert comes in:** tap the link → Buy Now → pay. It helps to stay logged in to the FirstCry app with your address and UPI saved.

---

## Good to know

- **Timing:** GitHub runs scheduled jobs "about" every 5 minutes. When it's busy they can be 5 to 15 minutes late.
- **The schedule pauses after 60 days without changes.** If the repo has no changes for 60 days, GitHub turns the schedule off and emails you first. Turn it back on under **Actions → Enable workflow**, or just edit `products.json`.
- **Cost:** free, because the repo is public. A private repo running every 5 minutes would use more than the free monthly Actions minutes.
- **It never buys anything.** It only alerts you. No FirstCry login or payment details are stored anywhere.

---

## Running on your own computer (optional)

Needs Python 3. In the project folder:

```bash
read -s TELEGRAM_BOT_TOKEN && export TELEGRAM_BOT_TOKEN   # paste the token, press Enter (it stays hidden)
export TELEGRAM_CHAT_ID=123456789                       # your chat ID

python3 watch.py --test-telegram     # send a test message
python3 watch.py --check "URL"       # show what the script sees on one product page
python3 watch.py                     # check every item once
python3 watch.py --loop 2            # keep checking every 2 minutes (until you press Ctrl+C)
```

---

## Troubleshooting

| Problem | Fix |
|---|---|
| No test message on Telegram | Check both secrets are under **Secrets** (not Variables) and spelled exactly `TELEGRAM_BOT_TOKEN` / `TELEGRAM_CHAT_ID`. Check you tapped **Start** on your bot |
| `HTTP Error 401` / `404` from Telegram | The bot token is wrong or cut short. Copy it from BotFather again |
| `HTTP Error 400: chat not found` | The chat ID is wrong, or you haven't sent `/start` to your bot |
| Item shows `[unknown]` | The script couldn't find stock words on the page. FirstCry may have changed its page layout, so the stock check needs updating |
| Item shows `[error] ... 403` | FirstCry blocked the request. Try running it on your own computer with `--loop` |
| `CERTIFICATE_VERIFY_FAILED` on a Mac | A VPN, antivirus or office network is inspecting secure connections. Only your Mac is affected, not GitHub. Turn the VPN or web protection off, or just use GitHub. **Don't** turn off certificate checking |
| `URL can't contain control characters` | You pasted a command instead of the token after `read -s`. Run `read -s ...` again and paste only the token |
| No more automatic runs | GitHub paused the schedule (60 days without changes). Go to **Actions → Enable workflow** |
| Alert didn't come for an item already in stock | Expected: alerts only fire when an item goes from **out → in** |
