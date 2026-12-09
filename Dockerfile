FROM python:3.11-slim

WORKDIR /app
COPY bot.py mcpack.py ./

ENV PORT=10000 DATA_DIR=/tmp/craftmods
EXPOSE 10000
CMD ["python3", "bot.py"]
