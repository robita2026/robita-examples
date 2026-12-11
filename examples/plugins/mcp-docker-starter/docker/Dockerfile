# Hardened non-root Docker template for Remote MCP / A2A Custom Code Plugins (Rule 21)
# Deploy on YOUR OWN host or an isolated Plugin Runner — NEVER inside robita-core or robita-net.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PORT=8787

RUN groupadd --gid 10001 plugin && \
    useradd --uid 10001 --gid 10001 --no-create-home --shell /usr/sbin/nologin plugin

WORKDIR /app
COPY --chown=10001:10001 mcp_server.py /app/mcp_server.py

# Drop root privileges permanently
USER 10001:10001

EXPOSE 8787

HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8787/health', timeout=3)" || exit 1

CMD ["python", "/app/mcp_server.py"]
