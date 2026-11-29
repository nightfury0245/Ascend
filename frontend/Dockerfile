# Build the website, then serve it from nginx together with the /api proxy.
FROM node:20-alpine AS build
WORKDIR /src
COPY package.json package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY . .
ARG APP_BASE=/
ARG CSRF_COOKIE_NAME=ps_csrf
ENV VITE_CSRF_COOKIE_NAME=${CSRF_COOKIE_NAME}
RUN npm run build -- --base=${APP_BASE}

FROM nginx:1.27-alpine
COPY --from=build /src/dist /usr/share/nginx/html
# nginx.conf is mounted from deploy/ by docker compose so it can change without a rebuild.
EXPOSE 80
HEALTHCHECK --interval=30s --timeout=5s --retries=3 CMD wget -q -O /dev/null http://127.0.0.1/healthz || exit 1
