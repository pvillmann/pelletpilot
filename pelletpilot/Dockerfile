# Same image for the Home Assistant app and for a plain Docker host (LXC, Raspberry Pi, NAS).
# The base is fixed here on purpose: python:3.13-alpine is multi-arch, and recent Supervisor versions
# no longer take the base image from build.yaml (they fall back to an image without Python).
FROM python:3.13-alpine

WORKDIR /app
COPY app/requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt
COPY app/ /app/

ENV PELLETPILOT_DATA_DIR=/data PYTHONUNBUFFERED=1
EXPOSE 8099
VOLUME /data
CMD ["python3", "-m", "pelletpilot"]
