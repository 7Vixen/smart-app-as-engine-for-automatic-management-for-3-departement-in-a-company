FROM oven/bun:1 as base

WORKDIR /app

# Copy package.json and nest-cli.json
COPY package.json ./
COPY tsconfig.json ./
COPY nest-cli.json ./

# Install dependencies using bun
RUN bun install

# Copy source code
COPY src ./src

# Expose port
EXPOSE 4000

# Start command
CMD ["bun", "run", "start:dev"]
