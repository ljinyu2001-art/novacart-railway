# 兼容两种仓库结构：
# 1. 根目录已包含 backend/ 和 frontend/
# 2. 源码仅存在于 novacart-railway.zip 中
FROM node:20-alpine AS source
WORKDIR /src
COPY . .
RUN if [ ! -d frontend ] || [ ! -d backend ]; then \
      test -f novacart-railway.zip || (echo "Missing backend/, frontend/ and novacart-railway.zip" && exit 1); \
      unzip -o novacart-railway.zip -d /src; \
    fi && \
    test -f frontend/package.json && \
    test -f backend/requirements.txt

FROM node:20-alpine AS frontend
WORKDIR /app/frontend
COPY --from=source /src/frontend/package.json /src/frontend/package-lock.json ./
RUN npm ci
COPY --from=source /src/frontend/ ./
RUN npm run build

FROM python:3.12-slim AS runtime
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8080
WORKDIR /app
COPY --from=source /src/backend/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt
COPY --from=source /src/backend/ ./backend/
COPY --from=frontend /app/frontend/dist ./backend/static/
WORKDIR /app/backend
EXPOSE 8080
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8080}"]
