FROM debian:bookworm-slim

RUN apt-get update \
    && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
        ca-certificates gdal-bin python3-yaml tzdata \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /opt/soleil-direct
COPY installer.py calcul.py profil_relief.py fenetres_relief.py ensoleillement.yaml ./
ENTRYPOINT ["/usr/bin/python3", "-u", "/opt/soleil-direct/installer.py"]
