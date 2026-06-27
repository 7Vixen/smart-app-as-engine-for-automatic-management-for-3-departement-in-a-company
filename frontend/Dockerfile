FROM node:20-alpine

WORKDIR /app

COPY package.json package-lock.json* ./
RUN npm install --legacy-peer-deps

COPY . .

# Environment variables
ENV NEXT_PUBLIC_GATEWAY_URL=http://localhost:4000

RUN npm run build

EXPOSE 3000

CMD ["npm", "start"]
