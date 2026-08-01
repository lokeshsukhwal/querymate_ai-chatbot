# Multi-stage build: compile the widget, then serve the static bundle with
# a tiny nginx image. In production this is typically served by the same
# reverse proxy that fronts the host platform, not run standalone.
FROM node:20-slim AS build
WORKDIR /app
COPY package.json ./
RUN npm install
COPY . .
RUN npm run build

FROM nginx:1.27-alpine
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
