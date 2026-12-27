FROM node:22-alpine AS frontend
WORKDIR /build
COPY package.json package-lock.json tsconfig.json vite.config.ts ./
RUN npm ci
COPY frontend ./frontend
RUN npm run build

FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY helpdesk ./helpdesk
COPY tests ./tests
COPY --from=frontend /build/web ./web
EXPOSE 8000
CMD ["uvicorn","helpdesk.api:app","--host","0.0.0.0","--port","8000"]

