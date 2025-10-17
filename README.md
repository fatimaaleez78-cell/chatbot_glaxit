# Highlight - AI SEO Tool Platform

An AI-powered SEO platform that helps companies increase their visibility in ChatGPT, Google AI Overviews, and Perplexity by automating prompt optimization and SEO-focused content generation.

## Features

- 🤖 **AI Prompt Optimization**: Generate optimized prompts for ChatGPT, Google AI Overview, and Perplexity
- 📝 **SEO Content Generation**: Create SEO-rich, AI-ready content with structured data
- 📊 **AI Search Visibility Tracking**: Track brand mentions and content performance in AI search results
- 📈 **Analytics Dashboard**: Real-time analytics with charts and reporting
- 🔗 **Integrations**: Connect with CMS platforms and SEO tools
- 👥 **Multi-tenant Architecture**: Secure workspace isolation with RBAC

## Tech Stack

### Backend
- **FastAPI**: Modern Python web framework
- **PostgreSQL**: Primary database
- **Redis**: Caching and session management
- **SQLAlchemy**: ORM
- **Alembic**: Database migrations

### Frontend
- **React**: UI library
- **TypeScript**: Type safety
- **Tailwind CSS**: Styling
- **Recharts**: Data visualization
- **React Query**: Data fetching

### AI & Integrations
- **OpenAI API**: GPT models for content generation
- **Google Search Console API**: Search data
- **Anthropic Claude**: Alternative AI model
- **Custom SEO analysis engines**

### Infrastructure
- **Docker**: Containerization
- **Docker Compose**: Local development
- **AWS/GCP**: Cloud deployment (configurable)

## Project Structure

```
highlight/
├── backend/                 # FastAPI backend
│   ├── app/
│   │   ├── api/            # API routes
│   │   ├── core/           # Core functionality
│   │   ├── models/         # Database models
│   │   ├── services/       # Business logic
│   │   └── utils/          # Utilities
│   ├── tests/              # Backend tests
│   └── requirements.txt    # Python dependencies
├── frontend/               # React frontend
│   ├── src/
│   │   ├── components/     # React components
│   │   ├── pages/          # Page components
│   │   ├── services/       # API services
│   │   └── utils/          # Utilities
│   ├── public/             # Static assets
│   └── package.json        # Node dependencies
├── docker-compose.yml      # Local development
├── .env.example           # Environment variables template
└── README.md              # This file
```

## Quick Start

1. **Clone and setup**:
   ```bash
   git clone <repository>
   cd highlight
   cp .env.example .env
   ```

2. **Configure environment variables** in `.env`:
   ```
   OPENAI_API_KEY=your_openai_key
   DATABASE_URL=postgresql://user:pass@localhost/highlight
   REDIS_URL=redis://localhost:6379
   SECRET_KEY=your_secret_key
   ```

3. **Start with Docker Compose**:
   ```bash
   docker-compose up -d
   ```

4. **Access the application**:
   - Frontend: http://localhost:3000
   - Backend API: http://localhost:8000
   - API Docs: http://localhost:8000/docs

## Development

### Backend Development
```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Frontend Development
```bash
cd frontend
npm install
npm start
```

### Database Migrations
```bash
cd backend
alembic upgrade head
```

## API Documentation

The API documentation is available at `/docs` when running the backend server.

## License

Copyright (c) 2025 ColPR Software Consultants LLC. All rights reserved.