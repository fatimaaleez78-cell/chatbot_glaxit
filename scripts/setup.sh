#!/bin/bash

# Highlight AI SEO Tool - Setup Script
# This script sets up the development environment

set -e

echo "🚀 Setting up Highlight AI SEO Tool Platform..."

# Check if Docker is installed
if ! command -v docker &> /dev/null; then
    echo "❌ Docker is not installed. Please install Docker first."
    exit 1
fi

# Check if Docker Compose is installed
if ! command -v docker-compose &> /dev/null; then
    echo "❌ Docker Compose is not installed. Please install Docker Compose first."
    exit 1
fi

# Create .env file if it doesn't exist
if [ ! -f .env ]; then
    echo "📝 Creating .env file from template..."
    cp .env.example .env
    echo "⚠️  Please update the .env file with your actual API keys before running the application."
fi

# Build and start services
echo "🏗️  Building Docker containers..."
docker-compose build

echo "🗄️  Starting database and cache services..."
docker-compose up -d postgres redis

# Wait for database to be ready
echo "⏳ Waiting for database to be ready..."
sleep 10

# Run database migrations
echo "📊 Running database migrations..."
docker-compose run --rm backend alembic upgrade head

# Create initial database migration if it doesn't exist
if [ ! -d "backend/alembic/versions" ] || [ -z "$(ls -A backend/alembic/versions)" ]; then
    echo "🔧 Creating initial database migration..."
    docker-compose run --rm backend alembic revision --autogenerate -m "Initial migration"
    docker-compose run --rm backend alembic upgrade head
fi

echo "✅ Setup completed successfully!"
echo ""
echo "🎯 Next steps:"
echo "1. Update your API keys in the .env file"
echo "2. Run 'docker-compose up' to start all services"
echo "3. Access the application at:"
echo "   - Frontend: http://localhost:3000"
echo "   - Backend API: http://localhost:8000"
echo "   - API Documentation: http://localhost:8000/docs"
echo ""
echo "📚 For more information, see the README.md file"