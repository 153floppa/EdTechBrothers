FROM python:3.12-alpine3.23@sha256:9a7b46da82fe49a9118e0aa7e35ac3b831aa53ad4f4ebf3e16654732bc958a62
RUN apk upgrade --no-cache
WORKDIR /srv
COPY requirements.txt constraints.txt .
# Runtime needs only the installed packages, not the installer.
RUN python -m pip install --no-cache-dir --upgrade pip==26.3.1 \
    && python -m pip install --no-cache-dir -c constraints.txt -r requirements.txt \
    && python -m pip check \
    && python -m pip uninstall -y pip
COPY app ./app
COPY migrations ./migrations
RUN adduser -D -u 10001 api
USER api
EXPOSE 8000
CMD ["sh", "-c", "python -m app.migrate && uvicorn app.main:app --host 0.0.0.0 --port 8000"]
