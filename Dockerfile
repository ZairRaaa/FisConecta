FROM node:22-bookworm-slim AS frontend
WORKDIR /build
COPY FisConecta-Frontend/package.json FisConecta-Frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY FisConecta-Frontend/ ./
RUN VITE_HASH_ROUTER=true VITE_ENABLE_DEMO=false npm run build

FROM python:3.12-slim-bookworm
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 \
    DJANGO_SETTINGS_MODULE=config.production
WORKDIR /app
COPY FisConecta-Backend/requirements.txt FisConecta-Backend/requirements-render.txt ./
RUN pip install --no-cache-dir -r requirements-render.txt
COPY FisConecta-Backend/ ./
COPY --from=frontend /build/dist /app/frontend
RUN DJANGO_SECRET_KEY="$(python -c 'from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())')" \
    DATABASE_URL=sqlite:///:memory: python manage.py collectstatic --noinput
EXPOSE 10000
CMD ["sh", "start-render.sh"]
