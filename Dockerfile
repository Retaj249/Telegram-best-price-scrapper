FROM python:3.12-slim-bookworm AS base
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 \
    ACCUUP_HOME=/data ACCUUP_KEYS=/keys DISPLAY=:99

# Only the static noVNC client is needed. The app handles authenticated WebSockets.
RUN sed -i 's|http://deb.debian.org|https://deb.debian.org|g' /etc/apt/sources.list.d/debian.sources \
 && apt-get update -o APT::Update::Error-Mode=any \
 && apt-get install -y --no-install-recommends chromium xvfb x11vnc libatomic1 fonts-noto-core fonts-noto-color-emoji \
 && cd /tmp && apt-get download novnc \
 && dpkg-deb -x novnc_*.deb client \
 && mv client/usr/share/novnc /usr/share/ \
 && mv client/usr/share/doc/novnc /usr/share/doc/ \
 && rm -rf client novnc_*.deb /var/lib/apt/lists/* \
 && useradd --create-home --uid 10001 accuup \
 && install -d -m 1777 /tmp/.X11-unix \
 && install -d -m 0700 -o accuup -g accuup /data /keys

WORKDIR /app
COPY requirements.txt requirements-linux.lock ./
RUN pip install --no-cache-dir -r requirements.txt -c requirements-linux.lock && pip check
COPY app.py catalog.py clash.py dedup.py extract.py jev.py luna.py telegram_web.py storage.py desktop.py ./
COPY index.html style.css ui.js desktop.html desktop.js entrypoint.sh ./
ENV HOME=/home/accuup
USER accuup

FROM base AS test
COPY test_app.py test_web.py test_prices.py ./
CMD ["sh", "-c", "python -m unittest -q && python test_app.py"]

FROM base AS runtime
EXPOSE 17464
ENTRYPOINT ["sh","entrypoint.sh"]
CMD ["python","app.py"]
