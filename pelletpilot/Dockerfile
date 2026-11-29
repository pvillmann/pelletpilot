# Same image for the Home Assistant app and for a plain Docker host (LXC, Raspberry Pi, NAS).
ARG BUILD_FROM=python:3.13-alpine
FROM ${BUILD_FROM}

WORKDIR /app
COPY app/requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt
COPY app/ /app/

ENV PELLETPILOT_DATA_DIR=/data PYTHONUNBUFFERED=1
EXPOSE 8099
VOLUME /data
CMD ["python3", "-m", "pelletpilot"]
