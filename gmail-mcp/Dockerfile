FROM node:18-alpine

# Install curl for healthchecks
RUN apk add --no-cache curl

# Create app directory
WORKDIR /usr/src/app

# Create secrets directory
RUN mkdir -p /app/secrets

# Copy package files
COPY package*.json ./

# Install dependencies
RUN npm ci --only=production && npm cache clean --force

# Copy application code
COPY index.js ./
COPY setup-auth.js ./

# Create non-root user
RUN addgroup -g 1001 -S nodejs && \
    adduser -S gmail -u 1001 -G nodejs

# Change ownership
RUN chown -R gmail:nodejs /usr/src/app
USER gmail

# Expose port
EXPOSE 8200

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
  CMD curl -f http://localhost:8200/ || exit 1

# Start application
CMD ["npm", "start"]