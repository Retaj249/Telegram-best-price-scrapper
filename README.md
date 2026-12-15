# AccuUp Price Finder

Compare digital subscription offers across authorized Telegram channels and store bots. AccuUp runs locally, matches multilingual service names, removes duplicate offers and groups results by warranty status.

## Docker quick start

Install Git and Docker Desktop in Linux container mode, or Docker Engine with a recent Compose version supporting `--wait` and `start_interval`. The first build needs internet access. Docker includes Python and Chromium.

~~~sh
git clone https://github.com/Retaj249/Telegram-best-price-scrapper.git
cd Telegram-best-price-scrapper
docker compose up -d --build --wait
docker compose exec -T app cat /tmp/accuup-url
~~~

Open the **full private URL** printed by the last command, including the token after `#`. Keep it private and run the last command again after each restart.

On Windows, double-click **Start-Docker.cmd** in the cloned folder instead of running the last two commands. For native Windows installation, see the [Windows and feature guide](docs/guide.md).

## Try a sample search

1. Select **Sample ads**, enter `ChatGPT Plus`, choose the last 12 hours and click **Start Search**. Expect five unique offers. Switching to one day adds a sixth.
2. Use **Filters** to narrow results by currency, duration, account, stock or maximum USD price. **Review** contains offers with unclear terms.
3. Click a row for the excerpt and details. For live offers, **Open** takes you to the original message or bot chat.

Sample searches require no Telegram login or AI key. Exchange rates may use the network.

## Connect Telegram

1. Start Clash Verge or another SOCKS5 proxy reachable from Docker. The default is `host.docker.internal:7897`. Under **Connect Telegram → Clash Verge**, check the mixed or SOCKS port and click **Test & save**.
2. Click **Open Telegram Web** and allow the local browser tab to open. On your phone, use **Settings → Devices → Link Desktop Device** to scan the QR code. Complete verification in Telegram. Use **Telegram Web → View browser** to return to the Docker browser.
3. Keep a folder named **Digital** visible in Telegram Web K. Add the channels and stores you want to search. In AccuUp, click **Select sources**, review the list and click **Done**. Use **Refresh** after changing the folder.
4. Choose a service, time window and search mode. Click **Start Search**. Open **Search details → Store coverage** to inspect menu paths and incomplete scans.

Docker uses a separate browser session from Windows. Telegram Web searches up to four sources concurrently. The alternative **Telegram API** connection requires your own API ID and hash. Interactive bot menus require Telegram Web.

### Search modes

| Mode | Behavior |
| --- | --- |
| Ads only | Search recent messages within the selected window. |
| Ads + catalogs | Also read visible button prices without clicking. |
| Browse menus | Navigate inline store menus after confirmation. |
| Menus + keyboard | Also allow keyboard labels to be sent as messages. |
| Open menu only | Read the menu you opened manually in one selected bot. |

Use only authorized sources. Check for personal chats before using **Select all**. Opening chats may mark messages as read. Leave search tabs untouched while the search runs.

**Send /start** sends the command to each confirmed bot. Menu clicks can change bot state. Stopping a search cannot undo messages already sent. Some stores and Mini Apps require manual review. Verify stock and terms with the seller.

## Optional AI setup

Open **Settings → AI connection**, enter the endpoint, model and key, then click **Save**. For OpenRouter, use `https://openrouter.ai/api/v1/chat/completions` and a model available to your account, such as `openai/gpt-6-luna`. JEV uses `typesafe/jev-1.14` through System One with a compatible OpenRouter key.

Live alias expansion sends the service name to the configured provider. After confirmation, JEV can process matching excerpts, menu text and eligible button labels. Masking may leave personal details. Allow for up to two attempts per uncached offer with no overall cap, plus up to ten navigation requests per bot. Use only permitted content with appropriate consent. Review the [Telegram API terms](https://core.telegram.org/api/terms) and [content licensing rules](https://telegram.org/tos/content-licensing).

## Manage the service

~~~sh
docker compose ps
docker compose logs --tail 50 app
docker compose stop
docker compose up -d --wait
docker compose exec -T app cat /tmp/accuup-url
~~~

To update, run `git pull --ff-only` followed by `docker compose up -d --build --wait`. Retrieve the new dashboard URL.

`docker compose down` preserves volumes. **Running `docker compose down -v` deletes local sessions, settings and encryption keys.** Revoke Telegram access separately under **Settings → Devices** in Telegram.

### Local deployment and troubleshooting

| Symptom | Action |
| --- | --- |
| Dashboard cannot connect | Use the fresh URL from `docker compose exec -T app cat /tmp/accuup-url`, including the fragment. Keep the exact host `127.0.0.1`. Check `docker compose ps`. |
| Telegram is unreachable | Confirm the SOCKS5 or mixed port. On native Linux Engine, set `ACCUUP_PROXY_HOST` in a local ignored `.env` to a hostname or IP reachable from the container, then recreate with `docker compose up -d --wait`. A host service bound only to Linux loopback is unreachable from the bridge. Restrict access to the trusted Docker network. |
| No QR tab | Allow popups for the dashboard, then choose Telegram Web → View browser. Reopen the dashboard with the fresh URL after restarts. |
| Missing channels | Use the exact folder name Digital, switch to Telegram Web K in the container browser and refresh sources. Check Search details for incomplete scans. |
| No AI decisions | Check the endpoint, provider access, model ID, balance and permission. Local parsing remains available. |

The only published port is `127.0.0.1:17464`. The Windows app uses port 17462. Do not expose the container or its internal display service to untrusted networks. The Chromium display is served through a same-origin, single-use WebSocket ticket. No separate VNC port is published.

Compose runs as UID 10001. The data volume holds the browser profile and encrypted API settings. The keys volume holds the Fernet key. Protect both volumes and Docker access. Anyone with Docker administration rights can access both. The browser profile itself is sensitive and is not encrypted by Fernet. Windows DPAPI credentials are separate and are not imported. Search results live in memory. Encrypted JEV answers and successful menu choices are stored in finder.sqlite3 for reuse. See the [cache and verification guide](docs/guide.md#cache-and-verification). Never commit your keys, login links, Telegram sessions or data backups.

### Test the Linux image

~~~sh
docker build --target test -t accuup-test .
docker run --rm --shm-size=1g accuup-test
~~~

The test image runs the Python suite and a headless Chromium dashboard test with synthetic data. It does not mount the application volumes. The runtime image omits the tests. The Docker build uses an allowlist and pinned Python dependencies in `requirements-linux.lock`. Windows instructions and parser limitations are in the [guide](docs/guide.md).
