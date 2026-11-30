#FROM baseImage
FROM python:3.12.16-slim

LABEL org.opencontainers.image.source="https://github.com/ptobarra/docker-tests" \
      org.opencontainers.image.description="Flask service containerized with Docker and uv"

# Install uv (pinned to match local uv that generated uv.lock)
COPY --from=ghcr.io/astral-sh/uv:0.13.10 /uv /usr/local/bin/uv

WORKDIR /app

# Install dependencies first (better layer caching)
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-install-project

# Copy the app and install it
COPY . .
RUN uv sync --frozen

EXPOSE 5000
CMD ["uv", "run", "python", "src/docker_tests/app.py"]

# docker build -t welcome-app .
# docker run -p 5000:5000 welcome-app

#  * Running on all addresses (0.0.0.0)
#  * Running on http://127.0.0.1:5000 # IP of my localhost
#  * Running on http://172.17.0.2:5000 # IP present inside my container and we cannot access it.

# Since in app.py I assgined `host="0.0.0.0", port=5000`, then http://192.168.4.66:5000 will run in my iPhone, not on my WSL because in mirrored mode, Windows can't reach WSL through the host's own LAN IP (192.168.4.66) by default.
# Since in app.py I assgined `host="0.0.0.0", port=5000`, we will be able to acces this container with the help of my localhost or 127.0.00.1 or I can also use the local IP address (from the iphone) for accessing it.

# http://localhost:5000/ will also work in my WSL