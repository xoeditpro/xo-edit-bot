FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY *.py *.json *.txt ./

ENV PORT=10000 DATA_DIR=/tmp/craftmods
EXPOSE 10000
CMD ["python3", "main.py"]
