# camera-sim: pinned Ubuntu 24.04 (apt ffmpeg 6.1.1 with libx264/libx265/drawtext,
# python 3.12.3) + pinned python deps.
FROM ubuntu:24.04@sha256:168a88cc61bdd95c8f871e3903d4e0a525e340c2b28a70dadd6d1503ecc7c391
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg python3 python3-venv fonts-dejavu-core fontconfig curl ca-certificates \
  && rm -rf /var/lib/apt/lists/*
WORKDIR /app
RUN python3 -m venv /opt/venv
COPY requirements.txt /app/requirements.txt
RUN /opt/venv/bin/pip install --no-cache-dir -r /app/requirements.txt
COPY src/camera_sim /app/camera_sim
ENV PYTHONPATH=/app
EXPOSE 8100
CMD ["/opt/venv/bin/python", "-m", "camera_sim.main"]
