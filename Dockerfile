FROM python:3.11-slim

WORKDIR /app

# Установить системные зависимости для Tkinter
RUN apt-get update && apt-get install -y \
    python3-tk \
    python3-dev \
    x11-apps \
    && rm -rf /var/lib/apt/lists/*

# Копировать файлы приложения
COPY main.py models.py utils.py /app/

# Создать директории для данных и логов
RUN mkdir -p /app/data /app/logs

# Запустить приложение
CMD ["python", "main.py"]