FROM node:22-bookworm-slim
WORKDIR /srv
# The browser that draws the frames, and the libraries it needs.
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates curl unzip \
      libnss3 libdbus-1-3 libatk1.0-0 libatk-bridge2.0-0 libasound2 libxrandr2 libxkbcommon0 \
      libxfixes3 libxcomposite1 libxdamage1 libgbm1 libcups2 libpango-1.0-0 libcairo2 \
    && curl -fsSLo /tmp/browser.zip https://storage.googleapis.com/chrome-for-testing-public/158.0.8127.2/linux64/chrome-headless-shell-linux64.zip \
    && echo "240e3389b065d5b2f7fe3487d7940f5e2f0c52a257d7338cf89f80a6664d407d  /tmp/browser.zip" | sha256sum -c - \
    && unzip -q /tmp/browser.zip -d /opt && rm /tmp/browser.zip \
    && rm -rf /var/lib/apt/lists/*
COPY package.json package-lock.json ./
RUN npm ci --omit=dev
COPY . .
RUN npm run build
ENV RENDERER_HOST=0.0.0.0 \
    RENDERER_BROWSER=/opt/chrome-headless-shell-linux64/chrome-headless-shell
USER node
CMD ["node", "server.mjs"]
