FROM node:22-alpine

WORKDIR /app

COPY package.json package-lock.json ./
RUN npm ci

COPY . .

EXPOSE 5173
# Vite dev server for the local demo. Production builds use `npm run build` (see README).
CMD ["npm", "run", "dev"]
