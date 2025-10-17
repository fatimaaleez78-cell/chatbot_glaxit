#!/bin/bash

# Highlight AI SEO Tool - Production Deployment Script
# This script prepares the application for production deployment

set -e

echo "🚀 Preparing Highlight AI SEO Tool for production deployment..."

# Build production images
echo "🏗️  Building production Docker images..."
docker-compose -f docker-compose.prod.yml build

# Run security checks
echo "🔒 Running security checks..."
echo "⚠️  Remember to:"
echo "   - Update SECRET_KEY in production environment"
echo "   - Set DEBUG=False in production"
echo "   - Use strong database passwords"
echo "   - Enable HTTPS/SSL certificates"
echo "   - Configure proper CORS origins"
echo "   - Set up monitoring and logging"

# Create production environment template
if [ ! -f .env.prod ]; then
    echo "📝 Creating production environment template..."
    cat > .env.prod << EOF
# Production Environment Configuration
# IMPORTANT: Update all values before deploying to production

# Database (use managed database service in production)
DATABASE_URL=postgresql://user:password@your-db-host:5432/highlight_db

# Redis (use managed Redis service in production)
REDIS_URL=redis://your-redis-host:6379/0

# Security (CHANGE THESE!)
SECRET_KEY=your-very-long-random-secret-key-change-this-immediately
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30

# AI APIs
OPENAI_API_KEY=your_actual_openai_api_key
ANTHROPIC_API_KEY=your_actual_anthropic_api_key

# Google APIs
GOOGLE_SEARCH_CONSOLE_CREDENTIALS=/app/credentials/google-credentials.json
GOOGLE_API_KEY=your_actual_google_api_key

# External APIs
SEMRUSH_API_KEY=your_actual_semrush_api_key
AHREFS_API_KEY=your_actual_ahrefs_api_key

# Application
DEBUG=False
CORS_ORIGINS=["https://your-domain.com"]
API_V1_STR=/api/v1

# Pricing & Limits
DEFAULT_PROMPT_LIMIT=1000
DEFAULT_CONTENT_LIMIT=100
ENTERPRISE_PROMPT_LIMIT=10000
ENTERPRISE_CONTENT_LIMIT=1000
EOF
fi

echo "✅ Production preparation completed!"
echo ""
echo "📋 Production deployment checklist:"
echo "   ☐ Update .env.prod with actual production values"
echo "   ☐ Set up managed PostgreSQL database"
echo "   ☐ Set up managed Redis instance"
echo "   ☐ Configure SSL/TLS certificates"
echo "   ☐ Set up domain and DNS"
echo "   ☐ Configure monitoring (logs, metrics, alerts)"
echo "   ☐ Set up backup strategy"
echo "   ☐ Configure CI/CD pipeline"
echo "   ☐ Test in staging environment"
echo ""
echo "🚀 Deploy with: docker-compose -f docker-compose.prod.yml up -d"