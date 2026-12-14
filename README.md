# AccuUp Price Finder

تطبيق محلي لمقارنة أسعار الاشتراكات والخدمات الرقمية في مصادر تيليغرام المصرّح بها. يدعم البحث بعدة لغات، وتصفّح قوائم المتاجر، وفصل عروض الضمان عن الحالات غير الواضحة.

[English quick start](#english-quick-start) · [Windows and feature guide](docs/guide.md)

## التشغيل باستخدام Docker

تحتاج إلى Docker Desktop في وضع Linux containers أو Docker Engine مع Compose حديث يدعم `--wait` و`start_interval`. تحتاج إلى الإنترنت لبناء الصورة أول مرة. تطبيق Docker مستقل عن نسخة ويندوز ولا يحتاج إلى تثبيت Python على الجهاز.

~~~sh
git clone https://github.com/Retaj249/Telegram-best-price-scrapper.git
cd Telegram-best-price-scrapper
docker compose up -d --build --wait
docker compose exec -T app cat /tmp/accuup-url
~~~

افتح الرابط الكامل الذي يطبعه الأمر الأخير. يتضمن رمز دخول خاصًا بك بعد `#` ويتغير عند إعادة تشغيل الخدمة. العنوان وحده بدون الرمز لا يكفي. لا تنشر الرابط أو تضعه في لقطة شاشة. على ويندوز يمكنك بدل الأمرين الأخيرين فتح **Start-Docker.cmd** من مجلد المشروع.

### جرّب البحث أولًا

1. أبقِ **Sample ads** محددًا. اكتب `ChatGPT Plus` واختر آخر 12 ساعة ثم اضغط **Start Search**. ستظهر خمسة عروض تجريبية بعد إزالة التكرار. لا تحتاج إلى تيليغرام أو مفتاح AI لهذه التجربة.
2. غيّر المدة إلى يوم واحد لتشاهد عرضًا إضافيًا. استخدم **Filters** لتحديد العملة أو المدة أو نوع الحساب أو المخزون أو أعلى سعر بالدولار.
3. اضغط على العرض لقراءة النص والتفاصيل. يعرض **Review** الحالات غير الواضحة. عند البحث الفعلي يفتح **Open** الرسالة أو محادثة البوت.

### ربط تيليغرام

- شغّل Clash Verge أو بروكسي SOCKS5 يمكن للحاوية الوصول إليه. الإعداد الافتراضي هو `host.docker.internal:7897` على Docker Desktop. لا تحتاج إلى تغيير بروكسي النظام.
- اضغط **Connect Telegram → Clash Verge → Test & save**. غيّر المنفذ إذا كان مختلفًا عن منفذ Mixed أو SOCKS لديك.
- اضغط **Open Telegram Web** واسمح بفتح التبويب المحلي. في تطبيق الهاتف اختر **الإعدادات ← الأجهزة ← ربط جهاز** وامسح رمز QR من نافذة Chromium. أكمل أي تحقق داخل تيليغرام. يمكنك العودة للنافذة من **Telegram Web → View browser**.
- اجعل مجلد **Digital** ظاهرًا في Telegram Web وضع فيه القنوات والمتاجر المطلوبة. ارجع للوحة، واضغط **Select sources** ثم حدّد المصادر و**Done**. استخدم **Refresh** بعد تغيير المجلد. قد يعلّم فتح المحادثة الرسائل كمقروءة.
- افحص كل مصدر قبل استخدام **Select all**. لا تختَر محادثات شخصية. لا تتفاعل مع تبويبات البحث أثناء تشغيله.
- يدعم وضع الويب أربعة مصادر بالتوازي كحد أقصى. خيار **Telegram API** متاح أيضًا لأصحاب API ID وAPI hash، لكن تصفح قوائم البوتات يحتاج إلى وضع الويب.

| الخيار | ما يفعله |
| --- | --- |
| Ads only | يبحث في الرسائل ضمن المدة المختارة. |
| Ads + catalogs | يقرأ أسعار الأزرار الظاهرة دون الضغط عليها. |
| Browse menus | يتنقل في قوائم المتاجر المختارة بعد التأكيد. |
| Menus + keyboard | يسمح أيضًا بإرسال أسماء أزرار القائمة كرسائل. |
| Open menu only | يقرأ القائمة التي فتحتها يدويًا في بوت واحد. |

خيار **Send /start** يرسل الأمر للبوتات المحددة عند التأكيد. أزرار التصفّح قد تغيّر حالة البوت. لا يمكن التراجع عن رسائل أُرسلت بالفعل. افحص مسار البحث من **Search details → Store coverage**. بعض المتاجر أو التطبيقات المصغرة تحتاج إلى مراجعة يدوية. لا تعتمد على لون الزر وحده للتحقق من المخزون.

### الذكاء الاصطناعي اختياري

افتح **Settings → AI connection** وأدخل العنوان والموديل والمفتاح ثم اضغط **Save**. لا تضع المفاتيح في ملفات المشروع. لتفعيل تكامل OpenRouter استخدم العنوان `https://openrouter.ai/api/v1/chat/completions` وموديلًا متاحًا لحسابك مثل `openai/gpt-6-luna`. يستخدم JEV موديل `typesafe/jev-1.14` عبر System One عند توفر مفتاح OpenRouter متوافق.

يرسل توسيع البحث اسم الخدمة إلى مزوّد النموذج. بعد الموافقة على معالجة المحتوى، يراجع JEV مقتطفات العروض الفريدة وقد يتلقى نصوص القوائم وخياراتها. يحاول التطبيق حجب بعض البيانات الشخصية وقد يبقى جزء منها. الطلبات مدفوعة حسب المزوّد، طلب لكل عرض فريد دون حدّ إجمالي، وحتى عشرة طلبات تنقّل لكل بوت. استخدم فقط المحتوى المسموح بمعالجته وبموافقة أصحاب العلاقة. راجع [شروط Telegram](https://core.telegram.org/api/terms) و[سياسة المحتوى](https://telegram.org/tos/content-licensing).

### إدارة الخدمة

~~~sh
docker compose ps
docker compose logs --tail 50 app
docker compose stop
docker compose up -d --wait
docker compose exec -T app cat /tmp/accuup-url
~~~

للتحديث شغّل `git pull --ff-only` ثم أعد أمر البناء والتشغيل. يحتفظ `docker compose down` بوحدات التخزين، بينما يحذف `docker compose down -v` الجلسة والإعدادات والمفاتيح المحلية. لإلغاء صلاحية جلسة تيليغرام استخدم **الأجهزة** داخل تيليغرام نفسه.

## English quick start

Run the four commands at the top from a terminal with Git, Docker and a recent Docker Compose v2 or newer. Open the **full private URL** printed by the last command. Run that last command again after each restart. Windows users can double-click **Start-Docker.cmd** to build, start and print the link. For native Windows use [Start.cmd and the optional launcher build](docs/guide.md).

- **Demo** — Select Sample ads, enter ChatGPT Plus, choose 12 hours and start. Expect five unique sample offers. One day returns six. Rates can use the network. Demo mode sends no Telegram messages or AI requests.
- **Live** — Start your SOCKS5 proxy. Use Connect Telegram → Clash Verge → Test & save. Open Telegram Web and scan the QR in the new tab using Telegram on your phone. Keep the Digital folder visible and pick trusted sources. The Docker browser has its own session. Use View browser to reopen it.
- **Search** — Enter a service and a lookback window. Choose Ads only for history or Ads + catalogs to read visible button prices. Interactive modes can send messages and callbacks. Review recipients before approving. Use Filters, the warranty tabs and Search details. Click rows for evidence. Stock and prices can change.
- **AI** — Optional Settings → AI connection. Live alias expansion sends the service name to the configured provider. OpenRouter JEV can process matching excerpts and eligible menus after confirmation. Use only permitted content with appropriate consent. Costs scale with unique offers and menu steps. See the [feature guide](docs/guide.md).

### Local deployment and troubleshooting

| Symptom | Action |
| --- | --- |
| Dashboard cannot connect | Use the fresh URL from `docker compose exec -T app cat /tmp/accuup-url`, including the fragment. Keep the exact host `127.0.0.1`. Check `docker compose ps`. |
| Telegram is unreachable | Confirm the SOCKS5 or mixed port. On native Linux Engine, set `ACCUUP_PROXY_HOST` in a local ignored `.env` to a hostname or IP reachable from the container, then recreate with `docker compose up -d --wait`. A host service bound only to Linux loopback is unreachable from the bridge. Restrict access to the trusted Docker network. |
| No QR tab | Allow popups for the dashboard, then choose Telegram Web → View browser. Reopen the dashboard with the fresh URL after restarts. |
| Missing channels | Use the exact folder name Digital, switch to Telegram Web K in the container browser and refresh sources. Check Search details for incomplete scans. |
| No AI decisions | Check the endpoint, provider access, model ID, balance and permission. Local parsing remains available. |

The only published port is `127.0.0.1:17464`. The Windows app uses port 17462. Do not expose the container or its internal display service to untrusted networks. The Chromium display is served through a same-origin, single-use WebSocket ticket. No separate VNC port is published.

Compose runs as UID 10001. The data volume holds the browser profile and encrypted API settings. The keys volume holds the Fernet key. Protect both volumes and Docker access. Anyone with Docker administration rights can access both. The browser profile itself is sensitive and is not encrypted by Fernet. Windows DPAPI credentials are separate and are not imported. Search results live in memory. Never commit your keys, login links, Telegram sessions or data backups.

### Test the Linux image

~~~sh
docker build --target test -t accuup-test .
docker run --rm --shm-size=1g accuup-test
~~~

The test image runs the Python suite and a headless Chromium dashboard test with synthetic data. It does not mount the application volumes. The runtime image omits the tests. The Docker build uses an allowlist and pinned Python dependencies in `requirements-linux.lock`. Windows instructions and parser limitations are in the [guide](docs/guide.md).
