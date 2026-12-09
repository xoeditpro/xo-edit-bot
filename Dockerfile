FROM python:3.11-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
        ffmpeg fontconfig fonts-noto-core fonts-dejavu-core \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY edit.py bot.py ./

ENV PORT=10000 DATA_DIR=/tmp/xobot-data OUT_H=1280
EXPOSE 10000
CMD ["python3", "bot.py"]
