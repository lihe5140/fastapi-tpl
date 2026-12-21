FROM python:3.12-slim-bookworm
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /srv/backend
COPY requirements.txt .
RUN --mount=type=bind,source=wheels,target=/wheels \
    if ls /wheels/*.whl >/dev/null 2>&1; then export PIP_NO_INDEX=1; fi; \
    pip install --no-cache-dir --find-links=/wheels --no-deps -r requirements.txt && pip check
COPY pyproject.toml alembic.ini ./
COPY app app
COPY migrations migrations
COPY scripts scripts
COPY static/swagger static/swagger
RUN mkdir -p /data/uploads /data/avatars && chown -R 10001:10001 /data
USER 10001:10001
CMD ["python","-m","uvicorn","app.main:app","--host","0.0.0.0","--port","8000"]
