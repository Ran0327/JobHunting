FROM mcr.microsoft.com/playwright:v1.49.0-jammy

ENV DEBIAN_FRONTEND=noninteractive
ENV DISPLAY=:99

RUN apt-get update \
    && apt-get install -y --no-install-recommends x11vnc xvfb novnc websockify socat \
    && rm -rf /var/lib/apt/lists/*

COPY start-browser.sh /usr/local/bin/start-browser.sh
RUN chmod +x /usr/local/bin/start-browser.sh

EXPOSE 6080 9222

CMD ["/usr/local/bin/start-browser.sh"]
