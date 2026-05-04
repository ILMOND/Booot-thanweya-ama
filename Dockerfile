FROM python:3.11-slim

WORKDIR /app

# تثبيت المكتبات أولاً (cache layer)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# نسخ الكود
COPY main.py .

# تشغيل البوت
CMD ["python", "main.py"]
