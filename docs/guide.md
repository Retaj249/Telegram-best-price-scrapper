# Windows setup and search guide

For Docker use the [quick start](../README.md). The search, filter and AI controls are shared by both versions.

## Run on Windows

Use Start.cmd first. To build the optional launcher from source, run the build command below. Then double-click AccuUp Price Finder.exe in this project folder. It opens the dashboard in your browser without a terminal window and reuses the running server. Keep it next to app.py. On a fresh Windows installation with Python 3.11, use Start.cmd once to create the environment under %LOCALAPPDATA%\AccuUp. The optional source and build script for the Windows launcher are in launcher/. To install manually or troubleshoot startup, run these PowerShell commands from this directory.

~~~powershell
python -m venv "$env:LOCALAPPDATA\AccuUp\venv"
$python = "$env:LOCALAPPDATA\AccuUp\venv\Scripts\python.exe"
& $python -m pip install -r requirements.txt
& $python app.py
~~~

To build the optional Windows launcher with the .NET Framework compiler, run `powershell.exe -NoProfile -File .\launcher\build.ps1` from the repository root.

Use the browser tab opened by the app. The plain address on 127.0.0.1 port 17462 lacks the access token. Keep the launch URL private. The launcher reopens a running instance. Closing a tab leaves the server running. Settings → Exit application stops it. Disconnect logs out and removes the saved session. Revoke compromised sessions or failed logouts from Telegram Settings → Devices.

## Clash Verge on Windows

Keep Clash running. Telegram sign-in, session restoration, discovery and searches use SOCKS5 on 127.0.0.1 port 7897 by default. Windows System Proxy is not required. The app never falls back to a direct Telegram connection. Browser traffic, OpenRouter and rates are independent.

Under Connect Telegram → Clash Verge, enter Clash's Mixed or SOCKS port and click Test & save. This checks an unauthenticated MTProto exchange with the default Telegram data center without sending your number or requesting a code. Only a successful port is stored in %LOCALAPPDATA%/AccuUp/clash-port.txt. A previously saved session may reconnect after a successful check. A successful check does not clear login limits on my.telegram.org. If already signed in, the port is locked for the current connection.

Set ACCUUP_TEST_CLASH to 1 before running test_app.py to test the live proxy button when signed out.

## Telegram Web on Windows without API credentials

Choose Connect Telegram → Open Telegram Web. Keep Clash running. AccuUp uses Playwright with the installed Microsoft Edge and SOCKS5 on the saved port. It opens the official [Telegram Web K](https://web.telegram.org/k/) in a dedicated visible Edge profile under %LOCALAPPDATA%/AccuUp/TelegramWeb. This is separate from Telegram Desktop, the Telethon vault and your main Edge profile. The browser manages the signed-in session. Protect that directory as sensitive data. Never share or sync it. Close Web and Exit keep the session. To sign out, log out inside this Telegram Web window or revoke it through Telegram Settings → Devices. Close Web returns you to the Telethon option.

Scan the QR using Telegram on your phone under Settings → Devices → Link Desktop Device. Complete any additional sign-in only inside Telegram. If the three-minute wait expires, finish sign-in then click Open Telegram Web again. AccuUp reads the visible Digital folder list. Keep that folder name and tab available. Select only sources you are authorized to search. Verify that any positive-ID source is a store bot before selecting it, since the web list may include personal chats. Web selections are temporary. Keep the window on Telegram Web K throughout a search, without navigating manually. Reading a chat may mark it as read.

The connector reads text from rendered incoming messages for selected peers, skips marked protected and sponsored bubbles, goes to the bottom, then scrolls backward until it sees a post at or before the cutoff. It reports partial results if that boundary cannot be confirmed, including for a new chat with little history. Group and channel links use message IDs where available. Bot links open the chat. Refresh Digital after changes. If the browser is closed, use Close Web then reopen it. Telegram interface changes can affect detection. Ads only and Ads + catalogs do not send messages. Review the interaction details before using the other modes.

## Deep Search and Select All

Click the sources button below the query to switch between Telegram and sample ads. Select all checks every discovered source. Enter a name to narrow the list and use Select matches to add only the visible entries. Check the list for personal chats or sources you may not process, then uncheck them. Select All never enables bot interaction. Clear resets the selection. Click Done to return to search.

Telegram Web adds a Deep Search selector. Ads only is the default. Ads + catalogs reads matching prices on message buttons in the search window without pressing them. Browse menus can request navigation inside selected store bots. Menus + keyboard also permits the keyboard to send the displayed menu label as a message. These two modes require confirmation for each search. Only use them with verified, trusted stores. Even navigation callbacks are visible to bots and their effects depend on the store.

Navigation looks for known catalog, category, service, back and next labels. It skips payment buttons, price choices, external links, Mini Apps, permissions and unlabeled icons. It stops after 20 menu clicks per store plus the optional /start, or sooner on unresponsive menus. Search details → Store coverage shows the number of pages examined and actions taken. A bot can update its menu in place. Newly returned menu prices use observation time. Historical prices use the original message time. Use Filters → Offer type to select Catalog. Open an offer row to see its menu path. If a menu requires manual navigation, open the product section yourself in the dedicated Telegram Web K window. Select that single bot and Open menu only, then Start Search. This reads recently rendered chat content in the chosen time window, not the contents of an external app. Previous results are replaced.

## Search

1. Try ChatGPT Plus in Sample ads for 12 hours and then 1 day. Sample links are disabled.
2. Connect Telegram → Telegram API requires [your own app credentials](https://my.telegram.org/apps), international phone number, Telegram code and two-step password if enabled. Enter them locally only. Use Start over if the code expires.
3. Discovery lists eligible subscribed broadcast channels plus explicitly included or pinned bots and supergroups in the Digital folder. Automatic folder rules and legacy groups are not expanded. Personal chats are excluded. Bot chat links open the bot, not the exact private message. No outgoing messages are scanned for offers. Telegram dialog responses can include other chat metadata and previews. History scans are limited to selected channels. Protected, restricted and left channels are excluded. Use Refresh to rediscover sources. Select only channels whose terms and owners authorize processing. Membership alone is insufficient.
4. Enter any service. Separate aliases with a vertical bar, e.g. Disney+ | Disney Plus. Choose 1–8760 hours or 1–365 days. The browser remembers your choice. The default is 12 hours. The cutoff uses publication time at search start and excludes posts exactly on the lower boundary.
5. Start Search scans from newest to oldest, with up to four sources at once in Telegram Web. Long windows take longer. Stop search keeps partial results. Retry after any Telegram wait interval. Check skipped counts and errors. Rerun to update a snapshot.
6. All offers shows combined results. Select a warranty tab or use Filters to narrow the list. Click a filter chip to remove it. Click the Price heading to reverse the order. Review includes missing and ambiguous warranties. Click a row for the excerpt, original price, stock, terms and publication time. Open takes you to the original in Telegram. Private links require membership. Verify seller, price and terms there.

## Multilingual search and Luna

Use GPT or ChatGPT for broad matching across plans. GPT Plus also matches GPT+ and common Russian and Arabic spellings. A bare GPT does not establish a Plus plan. FW, fullwarrantly and full warranty indicate full coverage unless negated or ambiguous. Check original wording. Some explicit buying requests are excluded.

Under Settings → AI connection, save an OpenAI-compatible HTTPS endpoint, model and API key. Windows DPAPI encrypts the settings. Live searches automatically send only the service name to Luna for aliases. Provider failures use local matching. Sample searches stay local.

dedup.py normalizes service names, price expressions, warranty shorthand and common durations before comparing word sets with repetition counts and structured fields. The newest matching copy survives. Different sellers posting identical text can be merged. Restock counters on separate lines are ignored. Reworded offers can remain. From marks a lower bound. NW and KBH are treated as no warranty, BHF as full warranty and W3D as three days of warranty. Check shorthand with the seller.

## JEV review

Start Search asks for one confirmation covering the selected live sources and any interactive menu actions. Only confirm with permission for AI processing from Telegram and everyone involved. JEV reviews incoming batches while discovery continues, prioritizing uncertain prices within each batch. A newer listing can replace a previously reviewed offer. There is no offer count cap. Stop interrupts pending work. Requests already sent may be billed.

Automatic analysis sends up to two requests per uncached offer to [OpenRouter System One](https://openrouter.ai/docs/guides/community/typesafe-sdk) using typesafe/jev-1.14. The provider receives typed questions and a masked excerpt of up to 450 characters. Common links, handles and long phone numbers are masked. Personal details may remain. Structured channel names, message links, Telegram credentials and other posts are excluded. The OpenRouter key is shared with Luna only when its configured URL is https://openrouter.ai/api/v1/chat/completions and the key matches OpenRouter format. Use openai/gpt-6-luna for suggestions. Removing settings disconnects both. No plaintext key file is needed at runtime.

Click an offer and expand JEV analysis to see the decisions and model confidence for ad intent, warranty, duration and account. The percentages show model confidence for each field. Below 80% the decision is marked unknown. Explicit conflicts, unclear warranty or uncertain sales go to Review. JEV can fill missing details. Supported subscription choices include 1, 2, 3, 6 and 12 months and lifetime. Other durations rely on local extraction. Monthly USD is the converted total divided by known months. Sort order remains total USD. Check the original before relying on any estimate. A failed request leaves that offer with local extraction. Other offers continue.



## Interpretation

extract.py handles Unicode normalization, aliases, prices, warranty, account and duration patterns. Extend services, symbols, duration and types there. Generic names work across scripts. Arabic, English and Russian have the most rules. Other languages have partial coverage. No OCR or translation. Captions and text only. Catalogs, price ranges, unusual punctuation, unrelated prices and split terms can produce omissions or incorrect matches. Matching normalized posts and fields collapse to the newest copy. Reworded duplicates can remain.

Each tab sorts by total USD independent of duration. Dollar signs default to USD. Ambiguous currencies or missing rates appear after comparable offers and are excluded by a USD ceiling. [ExchangeRate-API](https://www.exchangerate-api.com/) receives a generic USD request. Rates cache in memory for six hours. Offline searches use cached rates or USD only. USDT uses a separate generic Coinbase USDT-USD spot request. No queries or channel content go to the rate providers.

## Windows privacy

app.py uses aiohttp, Telethon and Windows current-user DPAPI. Encrypted account.bin holds the API credentials, session and selected IDs outside OneDrive. launch.bin holds the encrypted local URL. Search results remain in process and browser memory. The app does not save login codes or passwords. Protect your Windows account and browser profile. Programs running as your user can access your session.

Local matching works without an AI key. Follow [Telegram API terms](https://core.telegram.org/api/terms) and [content licensing rules](https://telegram.org/tos/content-licensing). This personal search utility opens originals in Telegram. It has no full channel viewer or sponsored-message display. Review applicable obligations before distribution.

## Tests

Tests use simulated channel history, a mock Luna response and a temporary Edge profile on port 17463.

~~~powershell
$python = "$env:LOCALAPPDATA\AccuUp\venv\Scripts\python.exe"
& $python -m unittest -v
& $python -m pip install playwright==1.66.0
& $python test_app.py
~~~

For live verification, select one authorized channel with a recent known ad. Compare the extracted details and link with Telegram. Narrow the window below that post's age and confirm exclusion.



## Adaptive catalog search

Use Python 3.11 or newer. Web searches use up to four separate Telegram Web K pages in the dedicated Clash profile. Extra pages close after search. Open and Bot chat use separate viewer tabs in that profile. Standard browser proxy settings are unchanged. Exiting AccuUp closes its dedicated browser.

In either interactive Deep Search mode, select verified stores and review their names and IDs in the confirmation. Send /start applies once to each listed bot, with a two-minute cooldown per bot in this process. A verified header and native Start button or an empty composer with bot indicators are required. Stop cannot undo interactions. Never type or navigate in worker tabs during a search.

JEV menu navigation runs automatically in interactive modes when authorized and configured. Each search requires permission for the listed bots. The model receives the query, up to 450 masked characters of the current menu and up to 12 eligible navigation labels per request. When JEV rejects a group, the navigator can continue with later groups in the same menu. No screenshots or full chat exports. Limit 10 paid navigation decisions per bot. Known folder and arrow icons are supported. A changed menu interrupts the click. Low confidence or provider failure uses local priorities. Check Store coverage for missing stores and fallback.

Review excludes ambiguous totals from USD ranking. JEV chooses among source amounts at 85% confidence or higher. Savings, previous prices and recognized credit amounts are excluded locally. Two displayed prices followed by savings matching the difference use the lower displayed price. Savings alone never generate a calculated selling price. API / credits is a separate filter. Check units in the original ad.

## Bot catalog verification

Sold-out offers are hidden by default. Choose Filters → Stock → Sold out to inspect them. Stock unverified means no explicit availability evidence was found. A price or button color alone does not confirm availability.

During a Web session, named stock updates survive menu replacements and repeated searches within the selected time window. Closing the Web session clears this in-memory history. A shorter search can expire earlier updates.

Search for `Claude API` or `API Claude` to inspect API packages. A plain subscription search skips explicitly labeled API catalog items. Store coverage identifies related API categories. In a menu such as `100$ API Claude 30days — 2.16`, the leading amount describes the package. The selling price is 2.16 with unspecified currency. In `500M Token - 6day`, the term is six days.

When a menu changes before a click, AccuUp can re-evaluate it twice. For unfamiliar inline menus with multiple numbered categories, eligible labels can also be considered by JEV. A model decision cannot bypass button safety checks. If a store only exposes prices after selecting a purchase action, check it manually.

AccuUp matches explicit stock replies to a normalized product label within the same bot. Named restock messages can reverse an earlier stock warning. For 90 seconds after you open a Web bot from an offer, AccuUp checks that tab locally for visible replies. It does not press product buttons or forward those updates to AI. Rerun the search for replies outside that period. Unnamed replies, unsupported wording or changed product names may not match.

Numbered categories such as CHAT GPT (18) are navigable. Numeric separators are ignored. DIGIHUP prices displayed without a currency are labeled UNSPECIFIED and receive no USD conversion. Dz Store duration tables include per-plan stock counts. Explicit sold-out labels sort last. Button color alone never proves availability. The Dobrovski store adapter selects Russian on the two-language welcome screen and recognizes its catalog entry only on its specific unpriced welcome menu. No priced product or favorites action is part of this traversal. Direct service matches and single paths use local navigation. JEV can choose between ambiguous routes when authorized.

## Cross-store navigation

Menu routing uses the current visible options. Language-only selectors prefer the script of the search when supported, then English. Recognized service aliases include Luna expansions and numbered headings. Exact service matches take priority. The established Russian welcome-screen adapter is still scoped to that specific store.

For ambiguous menus, JEV can compare up to 12 filtered choices per step. Unfamiliar section headings with catalog terms, folder icons or grouped counts are considered only for inline menus and require an explicit model choice at confidence 0.85 or higher. When uncertain, local routing can still use known navigation labels. Search details → Store coverage shows the actual path. This does not support every bot. Unknown actions, external apps, unsupported icons and purchase flows may need manual review. A bot controls what happens when it receives a click.

## Cache and verification

The Web search uses up to four Telegram workers. Up to three JEV offer checks run concurrently during discovery. A single priced, in-stock service with a known account type, duration, warranty category and converted total can use local extraction alone. The search summary separates live checks, cached decisions and local results. Transient offer failures can trigger one retry. The local SQLite file `finder.sqlite3` lives under `%LOCALAPPDATA%\AccuUp` on Windows or the app data volume in Docker. Keys are hashes. Values use Windows DPAPI or the Docker Fernet key. The database stores model answers for 24 hours and successful navigation choices for seven days. Expired entries are ignored and removed on later writes. Stop the app and remove just this file to reset both caches.

An unchanged analysis request can reuse an answer. The app recomputes currency conversion and stock independently. Route reuse requires the same bot, query, mode and eligible menu choices. Buttons are located by label and type and checked again before each action. Changing menus, unsupported actions and uncertain results may still require manual review. Store coverage shows route reuse. Offer details show analysis source and explicit attributes such as activation, quota and warranty period where available.

Stock counts in catalog rows and adjacent availability lines take precedence over quantities added in a restock announcement. Positive stock observations older than 24 hours at search time are marked Stale. A named sold-out notice remains a warning until newer evidence or the end of the search window. The newest matching offer is kept within each source. Identical prices at different stores remain separate.
