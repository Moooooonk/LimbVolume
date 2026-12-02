FROM node:24-bookworm-slim AS web-build
WORKDIR /web
COPY web/package.json web/package-lock.json ./
RUN npm ci --omit=dev
COPY web/scripts/ scripts/
COPY web/src/ src/
RUN npm run build

FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY api/ api/
COPY shared/ shared/
COPY schemas/ schemas/
COPY examples/ examples/
COPY --from=web-build /web/dist/ web/dist/
RUN useradd --create-home app && mkdir -p /data/records && chown app /data/records
USER app
ENV LIMBVOLUME_STORAGE=/data/records
EXPOSE 8000
CMD ["python", "-m", "uvicorn", "api.app:app", "--host", "0.0.0.0", "--port", "8000"]
