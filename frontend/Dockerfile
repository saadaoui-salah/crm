# Frontend image — node:22-alpine (package.json declares no engines field; node 22 LTS is the default).
# Stage 1: dependency install (cached until package-lock.json changes).
FROM node:22-alpine AS deps
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci

# Stage 2: dev server. node_modules comes from the deps stage; the compose file
# bind-mounts ./frontend over /app and keeps a named volume on /app/node_modules
# so the container's installed deps are not shadowed by the host mount.
FROM node:22-alpine AS dev
WORKDIR /app
COPY --from=deps /app/node_modules ./node_modules
COPY package.json package-lock.json ./
COPY . .

EXPOSE 5173

CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0", "--port", "5173"]
