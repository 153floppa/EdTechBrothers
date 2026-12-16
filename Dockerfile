FROM python:3.12-alpine3.23
RUN apk upgrade --no-cache && python -m pip install --no-cache-dir --upgrade pip==26.3.1
WORKDIR /srv
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app ./app
COPY migrations ./migrations
RUN adduser -D -u 10001 api
USER api
EXPOSE 8000
CMD ["sh", "-c", "python -m app.migrate && uvicorn app.main:app --host 0.0.0.0 --port 8000"]
