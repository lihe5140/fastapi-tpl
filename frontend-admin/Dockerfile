FROM node:22-bookworm-slim AS build
WORKDIR /srv/web
ENV HUSKY=0
RUN npm install -g pnpm@10.30.3
COPY package.json pnpm-lock.yaml pnpm-workspace.yaml .npmrc ./
RUN pnpm install --frozen-lockfile --ignore-scripts
COPY . .
RUN pnpm exec max setup && pnpm run build && rm -f dist/CNAME
FROM nginx:stable-alpine
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /srv/web/dist/ /usr/share/nginx/html/
