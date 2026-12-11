# Production image of the single-page app: build it with Node, then serve the static files with
# nginx. The app calls the API on its own origin (/api/...), which host nginx routes to the API.

# Debian-based Node, not Alpine: the native builds of TypeScript, Tailwind and Vite's bundler are
# glibc binaries.
FROM node:24-slim AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY . .
# Types are checked in CI before any deploy; the image only needs the bundle.
RUN npx vite build

FROM nginx:alpine
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 80
HEALTHCHECK --interval=10s --timeout=3s --start-period=10s --retries=3 \
    CMD wget -q --spider http://127.0.0.1/ || exit 1
