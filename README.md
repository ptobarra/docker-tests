# docker-tests — Containerizing a Python Web Service

A small Flask service packaged as a reproducible Docker image, built with
[uv](https://docs.astral.sh/uv/) and published to Docker Hub. The application is
intentionally minimal ("Hello World"); the focus of this repository is the
**container engineering** around it: deterministic builds, efficient layer
caching, image lifecycle management, and networking across WSL2, Windows and
other devices on the LAN.

These are the same building blocks used to ship ML models as services: a
pinned runtime, a locked dependency set, a slim image, and a container that can
be reached reliably from wherever the client lives.

**Docker Hub:** [`ptobarra/welcome-app`](https://hub.docker.com/r/ptobarra/welcome-app)

---

## What this project demonstrates

| Area | What was done |
|---|---|
| **Reproducible builds** | Base image pinned to an exact patch release (`python:3.12.16-slim`), uv pinned to an exact version (`0.13.10`), dependencies installed from `uv.lock` with `--frozen` so the build fails rather than silently resolving new versions. |
| **Build performance** | Dependency manifests are copied and installed *before* the source code, so code edits reuse the cached dependency layer instead of reinstalling everything. |
| **Lean build context** | `.dockerignore` excludes `.venv`, `.git` and every `__pycache__` folder (`**/__pycache__`) from the image. |
| **Correct process handling** | Exec-form `CMD` so the app runs as PID 1 without a shell wrapper and receives `SIGTERM` from `docker stop` / Ctrl+C directly. |
| **Base image selection** | Chose Debian-based `slim` over `alpine`: glibc compatibility with prebuilt Python wheels, which matters for scientific / ML packages (NumPy, PyTorch, etc.) that otherwise compile from source or misbehave on musl. Also moved off EOL Python 3.8. |
| **Networking** | Service binds to `0.0.0.0` so the published port is reachable from outside the container; diagnosed and fixed access across WSL2 mirrored networking, the Hyper-V firewall and Windows Defender Firewall. |
| **Registry workflow** | Tagging, pushing and pulling images to/from Docker Hub. |
| **Image & container hygiene** | Managing stopped containers, dangling images and safe pruning. |

## Tech stack

- **Python 3.12** · **Flask 3**
- **uv** for dependency management and locking (`pyproject.toml` + `uv.lock`)
- **Docker** (multi-source `COPY --from` to pull the uv binary from its official image)
- **WSL2 (Ubuntu)** on Windows 11 with mirrored networking
- **Docker Hub** as the image registry

## Project structure

```
docker_tests/
├── Dockerfile              # Image definition
├── .dockerignore           # Keeps .venv, .git and __pycache__ out of the build context
├── pyproject.toml          # Project metadata and dependencies (requires Python >= 3.12)
├── uv.lock                 # Locked, reproducible dependency versions
├── .python-version         # Local Python version (3.12)
└── src/
    └── docker_tests/
        ├── __init__.py
        └── app.py          # Flask application (GET / -> "Hello World")
```

## Quickstart

### 1. Run locally (no Docker)

```bash
uv run python ./src/docker_tests/app.py
```

Open <http://localhost:5000/>.

### 2. Build and run the container

```bash
docker build -t welcome-app .
docker run --rm -p 5000:5000 welcome-app
```

`--rm` removes the container automatically when it stops, so test runs do not
pile up as stopped containers.

### 3. Run the published image from Docker Hub

```bash
docker pull ptobarra/welcome-app:latest
docker run -d -p 5000:5000 ptobarra/welcome-app:latest
```

`-d` runs the container in the background; stop it with `docker stop <name>`
and remove it with `docker rm <name>` (or `docker rm -f <name>` to do both).

## Dockerfile walkthrough

```dockerfile
FROM python:3.12.16-slim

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
```

Design notes:

- **Pinned versions everywhere.** `latest` tags make builds change underneath
  you. The base image and uv are pinned, and the uv version matches the one used
  locally to generate `uv.lock`; when uv is upgraded locally, the tag here is
  upgraded with it.
- **Two-stage dependency install.** `uv sync --no-install-project` installs only
  third-party dependencies from the lock file; that layer stays cached until
  `pyproject.toml` or `uv.lock` changes. The second `uv sync` installs the
  project itself after the source is copied.
- **`EXPOSE` is documentation only.** The port is actually published at run
  time with `-p 5000:5000`.
- **Compared with a typical tutorial Dockerfile** (`FROM python:3.8-alpine`,
  `COPY . /app`, `pip install -r requirements.txt`, `CMD python app.py`), this
  version is functionally equivalent but uses a supported Python version, a
  locked dependency set, cache-friendly layer ordering, a `.dockerignore`, and
  exec-form `CMD`.

## Networking notes (WSL2 + Docker)

When the app starts it reports:

```
 * Running on all addresses (0.0.0.0)
 * Running on http://127.0.0.1:5000   # localhost
 * Running on http://172.17.0.2:5000  # the container's own IP on the Docker bridge, not reachable from the host
```

`0.0.0.0` means "listen on every interface". Inside a container this is
required: binding to `127.0.0.1` would only accept connections from inside the
container, and `docker run -p 5000:5000` could not reach it.

**WSL2 networking modes**

- By default WSL2 runs behind a virtual NAT; `ip addr` inside WSL shows the VM's
  own internal address on `eth0` (often `172.x.x.x`), not the Windows host's LAN
  IP. The Windows host's IP as seen from WSL:
  `ip route show default | awk '{print $3}'`.
- This machine uses **mirrored networking** (`networkingMode=mirrored` in
  `%UserProfile%\.wslconfig`). WSL then shares the host's interfaces and IPs and
  shares `localhost` with Windows. To verify: compare `ip a` in WSL with
  `ipconfig` in Windows (or run `ipconfig.exe` directly from WSL); if the IPs
  match, mirrored mode is active.

**Where the service is reachable**

| Client | URL | Works? |
|---|---|---|
| WSL / Windows on the same PC | `http://localhost:5000/` or `http://127.0.0.1:5000/` | Yes (mirrored loopback bypasses the firewall) |
| Another device on the LAN (e.g. a phone) | `http://<host-LAN-IP>:5000/` | Yes, once the firewall rules below are in place |
| The same PC via its own LAN IP | `http://<host-LAN-IP>:5000/` | No by default: in mirrored mode Windows cannot reach WSL through the host's own LAN IP unless `hostAddressLoopback=true` is set under `[experimental]` in `.wslconfig` |

**Firewall rules**

WSL2's Hyper-V firewall blocks inbound traffic by default, which shows up as a
connection *timeout* (packets silently dropped) rather than "connection refused".

Run this in PowerShell as Administrator on Windows to allow inbound TCP 5000 into WSL:
```bash
New-NetFirewallHyperVRule -Name "WSL-Flask-5000" -DisplayName "WSL Flask 5000" -Direction Inbound -VMCreatorId '{40E0AC32-46A5-438A-A0B2-2B479E8F2E90}' -Protocol TCP -LocalPorts 5000
```

If it still times out, the regular Windows Defender Firewall may also need a rule:
```bash
New-NetFirewallRule -DisplayName "WSL Flask 5000" -Direction Inbound -Protocol TCP -LocalPort 5000 -Action Allow -Profile Private
```

To remove the rules later:
```bash
Remove-NetFirewallHyperVRule -Name "WSL-Flask-5000"
Remove-NetFirewallRule -DisplayName "WSL Flask 5000"
```

The Defender rule is scoped to the **Private** profile, so the service is not
exposed on public networks or VPN interfaces that Windows classifies as Public.

## Docker Hub workflow

```bash
docker build -t ptobarra/welcome-app .       # build with the registry namespace
docker tag ptobarra/welcome-app ptobarra/welcome-app1   # add another name to the same image
docker push ptobarra/welcome-app:latest
docker pull ptobarra/welcome-app:latest
```

When a tag is omitted, `docker tag`, `docker push` and `docker pull` all assume
`:latest`. An image built as `wine-quality-server:1` therefore must be referenced
with its tag (`docker tag wine-quality-server:1 ptobarra/wine-quality-server:1`),
otherwise Docker reports `No such image: wine-quality-server:latest`.

Pushing every local `ptobarra/` image except one:

```bash
docker images --format '{{.Repository}}:{{.Tag}}' \
  | grep '^ptobarra/' \
  | grep -vx 'ptobarra/welcome-app:latest' \
  | xargs -n1 docker push
```

## Image and container housekeeping

| Task | Command |
|---|---|
| List images | `docker images` |
| List running containers | `docker ps` |
| List all containers, including stopped | `docker ps -a` |
| Remove an image | `docker image rm -f welcome-app` / `docker rmi <image>` |
| Remove one container | `docker rm <container>` |
| Stop and remove in one step | `docker rm -f <container>` |
| Remove all stopped containers | `docker container prune` |
| Show dangling (untagged) images | `docker images -f dangling=true` |
| Remove dangling images | `docker image prune` |
| Remove every image not used by a container | `docker image prune -a` |

Things worth knowing:

- An image marked **In Use** (`U` in `docker images`) has at least one container
  created from it, *running or stopped*. Docker refuses to `docker rmi` it until
  the container is removed; `docker rmi -f` forces it but leaves the container
  behind without its image.
- `docker image prune` only removes **dangling** images (no tag, no container).
  `docker image prune -a` removes **every** image not used by a container; with
  no containers, that is all of them. Only use it when everything you care about
  is pushed to a registry or easy to rebuild.
- Deleting all images except one:

  ```bash
  docker images --format '{{.Repository}}:{{.Tag}}' \
    | grep -vx 'ptobarra/welcome-app:latest' \
    | xargs -r docker rmi
  ```

## Roadmap

Planned next steps toward a production-grade ML serving image:

- [ ] Serve with a production WSGI server (e.g. Gunicorn) instead of Flask's
      development server, and turn off `debug=True` in the container.
- [ ] Run as a non-root user inside the image.
- [ ] Add a `/health` endpoint and a Docker `HEALTHCHECK`.
- [ ] Multi-stage build to ship only the virtual environment and app code.
- [ ] Replace the "Hello World" route with a model inference endpoint
      (load a trained model at startup, validate input, return predictions).
- [ ] `docker compose` setup and a CI workflow (GitHub Actions) that builds,
      tests and pushes the image on every commit.
