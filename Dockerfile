# -------------------
# The build container
# -------------------
FROM python:3.14-slim-trixie AS build

RUN apt-get update && \
  apt-get install -y --no-install-recommends \
    build-essential && \
  rm -rf /var/lib/apt/lists/*

WORKDIR /root/tawhiri
COPY . /root/tawhiri

# Compose invokes both gunicorn and ruaumoko-download from /root/.local/bin.
RUN python -m pip install --user --no-cache-dir --no-warn-script-location .

# -------------------------
# The application container
# -------------------------
FROM python:3.14-slim-trixie

EXPOSE 8000/tcp

RUN apt-get update && \
  apt-get install -y --no-install-recommends \
    ca-certificates \
    tini && \
  rm -rf /var/lib/apt/lists/* && \
  mkdir -p /run/tawhiri

COPY --from=build /root/.local /root/.local

WORKDIR /root

ENV PATH="/root/.local/bin:$PATH"

ENTRYPOINT ["/usr/bin/tini", "--"]

CMD ["/root/.local/bin/gunicorn", "-b", "0.0.0.0:8000", "--worker-class", "gevent", "-w", "12", "tawhiri.api:app"]
