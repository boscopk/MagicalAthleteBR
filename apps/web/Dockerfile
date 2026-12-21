FROM node:20-alpine AS build

WORKDIR /app
COPY package.json package-lock.json* ./
RUN npm install
COPY . .
# "local" is reserved by Vite (.env.local), so the self-hosted build uses its own mode name.
RUN npm run build -- --mode selfhost

FROM caddy:2-alpine
COPY --from=build /app/dist /srv
COPY Caddyfile /etc/caddy/Caddyfile
