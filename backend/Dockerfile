FROM python:3.14-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
# entrypoint.sh, сохранённый в Windows с CRLF, в Linux не запускается ("no such file or directory")
RUN sed -i 's/\r$//' entrypoint.sh

EXPOSE 8000
CMD ["sh", "entrypoint.sh"]
