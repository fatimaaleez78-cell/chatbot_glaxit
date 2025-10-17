# Getting Started with Highlight AI SEO Tool Platform

Welcome to Highlight! This guide will help you get the platform up and running quickly.

## 🎯 What is Highlight?

Highlight is an AI-powered SEO platform that helps companies increase their visibility in AI search engines like ChatGPT, Google AI Overviews, and Perplexity. It provides:

- **AI Prompt Optimization**: Generate optimized prompts for different AI engines
- **SEO Content Generation**: Create AI-friendly, SEO-optimized content
- **Visibility Tracking**: Monitor your brand's presence in AI search results
- **Analytics Dashboard**: Track performance metrics and insights
- **Multi-tenant Architecture**: Secure workspaces with role-based access

## 🚀 Quick Start

### Prerequisites

- Docker and Docker Compose installed
- OpenAI API key (recommended)
- 8GB+ RAM available
- Ports 3000, 8000, 5432, 6379 available

### 1. Clone and Setup

```bash
# Clone the repository
git clone <your-repo-url>
cd highlight

# Run the setup script
./scripts/setup.sh
```

### 2. Configure API Keys

Edit the `.env` file and add your API keys:

```bash
# Essential for full functionality
OPENAI_API_KEY=sk-your-openai-key-here

# Optional but recommended
GOOGLE_API_KEY=your-google-api-key
SEMRUSH_API_KEY=your-semrush-key
AHREFS_API_KEY=your-ahrefs-key
```

### 3. Start the Application

```bash
# Start all services
./scripts/start.sh

# Or manually with docker-compose
docker-compose up -d
```

### 4. Access the Platform

- **Frontend**: http://localhost:3000
- **Backend API**: http://localhost:8000
- **API Documentation**: http://localhost:8000/docs

## 📋 First Steps After Installation

### 1. Create Your Account

1. Go to http://localhost:3000
2. Click "Sign up" 
3. Create your admin account
4. Verify your email (development mode auto-verifies)

### 2. Set Up Your First Workspace

1. Navigate to "Workspaces" in the sidebar
2. Click "New Workspace"
3. Fill in your company details:
   - **Name**: Your company/project name
   - **Website URL**: Your main website
   - **Industry**: Your business sector
   - **Target Keywords**: Main keywords (comma-separated)

### 3. Create Your First Prompt

1. Go to "Prompts" section
2. Click "New Prompt"
3. Enter your base prompt and target keywords
4. Click "Optimize Prompt" to generate AI-engine-specific variants

### 4. Generate SEO Content

1. Navigate to "Content"
2. Click "Generate Content"
3. Choose content type (blog post, FAQ, etc.)
4. Enter topic and keywords
5. Let AI generate optimized content

### 5. Track AI Visibility

1. Go to "Analytics"
2. Click "Track Visibility"
3. Monitor your brand mentions across AI platforms
4. Review performance metrics and recommendations

## 🔧 Configuration Guide

### Environment Variables

Key environment variables you should configure:

```bash
# Database (auto-configured for development)
DATABASE_URL=postgresql://highlight_user:highlight_pass@localhost:5432/highlight_db

# Security (change in production!)
SECRET_KEY=your-very-long-random-secret-key

# AI APIs
OPENAI_API_KEY=sk-your-key-here
ANTHROPIC_API_KEY=your-anthropic-key

# External SEO APIs
GOOGLE_API_KEY=your-google-key
SEMRUSH_API_KEY=your-semrush-key
AHREFS_API_KEY=your-ahrefs-key
```

### User Roles and Permissions

The platform supports role-based access control:

- **Admin**: Full system access
- **SEO Manager**: Manage prompts, content, analytics
- **Writer**: Create and edit content
- **Viewer**: Read-only access to dashboards

### Plan Types and Limits

- **Starter**: 100 prompts/month, 10 content pieces
- **Pro**: 1,000 prompts/month, 100 content pieces  
- **Enterprise**: 10,000 prompts/month, 1,000 content pieces

## 🛠️ Development Guide

### Project Structure

```
highlight/
├── backend/                 # FastAPI backend
│   ├── app/
│   │   ├── api/            # API routes
│   │   ├── core/           # Core functionality
│   │   ├── models/         # Database models
│   │   ├── services/       # Business logic
│   │   └── schemas/        # Pydantic schemas
│   └── alembic/            # Database migrations
├── frontend/               # React frontend
│   ├── src/
│   │   ├── components/     # React components
│   │   ├── pages/          # Page components
│   │   ├── services/       # API services
│   │   └── contexts/       # React contexts
└── scripts/                # Setup and deployment scripts
```

### Running in Development Mode

```bash
# Backend only
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload

# Frontend only  
cd frontend
npm install
npm start

# Full stack with Docker
docker-compose up
```

### Database Migrations

```bash
# Create new migration
docker-compose run --rm backend alembic revision --autogenerate -m "Description"

# Apply migrations
docker-compose run --rm backend alembic upgrade head

# Rollback migration
docker-compose run --rm backend alembic downgrade -1
```

## 🔍 Understanding the AI SEO Features

### 1. Prompt Optimization

The platform analyzes your base prompts and generates optimized variants for different AI engines:

- **ChatGPT**: Conversational, detailed responses
- **Google AI Overview**: Factual, structured information
- **Perplexity**: Research-focused with citations
- **Claude**: Thoughtful, nuanced analysis

### 2. Content Generation

AI-powered content creation with SEO optimization:

- **Blog Posts**: Long-form, SEO-optimized articles
- **FAQs**: Question-answer format for AI parsing
- **Product Descriptions**: Feature-rich, keyword-optimized
- **Meta Descriptions**: Search-engine-friendly snippets
- **Schema Markup**: Structured data for better AI understanding

### 3. Visibility Tracking

Monitor your brand's presence in AI search results:

- **Mention Tracking**: Find when AI engines mention your brand
- **Position Monitoring**: Track ranking positions in AI responses
- **Sentiment Analysis**: Understand how your brand is portrayed
- **Competitor Analysis**: Compare against competitors

### 4. Analytics and Reporting

Comprehensive performance metrics:

- **Visibility Scores**: Overall AI search presence
- **Performance Trends**: Historical data and improvements
- **Engine Breakdown**: Performance by AI platform
- **Actionable Recommendations**: Data-driven optimization suggestions

## 🚨 Troubleshooting

### Common Issues

1. **Services won't start**
   ```bash
   # Check if ports are available
   netstat -tulpn | grep -E ':(3000|8000|5432|6379)'
   
   # Restart Docker services
   docker-compose down && docker-compose up -d
   ```

2. **Database connection errors**
   ```bash
   # Reset database
   docker-compose down -v
   docker-compose up -d postgres
   ./scripts/setup.sh
   ```

3. **API key errors**
   - Verify your OpenAI API key is valid
   - Check if you have sufficient API credits
   - Ensure the key has the right permissions

4. **Frontend build issues**
   ```bash
   # Clear node modules and reinstall
   cd frontend
   rm -rf node_modules package-lock.json
   npm install
   ```

### Getting Help

- Check the logs: `docker-compose logs -f`
- Review the API documentation: http://localhost:8000/docs
- Check the GitHub issues for known problems
- Contact support: support@colprsc.com

## 🎯 Next Steps

Once you have the platform running:

1. **Explore the Dashboard**: Familiarize yourself with the interface
2. **Set Up Integrations**: Connect Google Search Console, SEMrush, etc.
3. **Create Content**: Start generating AI-optimized content
4. **Track Performance**: Monitor your AI search visibility
5. **Optimize Regularly**: Use analytics to improve your strategy

## 📚 Additional Resources

- **API Documentation**: http://localhost:8000/docs
- **User Guide**: See individual page help sections
- **Best Practices**: Check the analytics recommendations
- **Community**: Join our Discord/Slack for discussions

---

**Need help?** Contact ColPR Software Consultants at contact@colprsc.com