# ColPR Software Consultants - AI Sales Assistant

An intelligent chatbot that automates the sales and scoping process for software development projects, handling low-value contracts automatically while escalating high-value opportunities to human sales representatives.

## Features

### 🤖 Intelligent Sales Automation
- **Structured Requirements Gathering**: Step-by-step collection of project requirements
- **Automatic Price Estimation**: AI-powered pricing based on project scope and complexity
- **Threshold Management**: Automatic escalation for projects exceeding $50,000
- **Proposal Generation**: Professional proposals for accepted, rejected, and escalated cases

### 💼 Three-Tier Proposal System
1. **ACCEPTED**: Client agrees with estimate - generates acceptance proposal
2. **REJECTED**: Budget concerns - generates rejection proposal with flexible options
3. **ESCALATED**: High-value projects (>$50k) - automatic escalation to sales team

### 🎯 Smart Conversation Flow
- **Greeting & Service Information**: Quick answers for common questions
- **Requirements Collection**: 6-step structured questionnaire
- **Estimate Presentation**: Clear budget and timeline presentation
- **Agreement Handling**: Button-based user interactions
- **Chat Locking**: Secure session termination after proposals

### 📊 Database Integration
- **User Session Tracking**: Complete conversation logging
- **Proposal Storage**: All proposals stored with full details
- **Analytics Ready**: Built-in analytics for performance monitoring
- **Service Pricing Database**: Configurable pricing reference system

## Quick Start

### 1. Installation

```bash
# Clone the repository
git clone <repository-url>
cd colpr-chatbot

# Install dependencies
pip install -r requirements.txt
```

### 2. Configuration

```bash
# Copy environment template
cp .env.example .env

# Edit .env file with your API key
# Get your API key from: https://openrouter.ai/
API_KEY=your_openrouter_api_key_here
```

### 3. Initialize Database

```bash
# Initialize the SQLite database
python db.py
```

### 4. Run the Application

```bash
# Start the Flask server
python chatbot_improved.py
```

Visit `http://localhost:5000` to access the chatbot interface.

## Project Structure

```
colpr-chatbot/
├── chatbot_improved.py      # Main application file
├── db.py                    # Database operations
├── requirements.txt         # Python dependencies
├── .env.example            # Environment template
├── README.md               # This file
├── colprsc.txt            # Company knowledge base (optional)
└── chatbot_database.db    # SQLite database (created automatically)
```

## Configuration

### Environment Variables

- `API_KEY`: OpenRouter API key for AI model access
- `THRESHOLD_VALUE`: Budget threshold for escalation (default: $50,000)
- `DB_PATH`: Database file path (default: chatbot_database.db)

### Service Pricing

The system includes a comprehensive pricing database with three complexity levels:

- **Basic**: $5,000 - $25,000 (1-4 months)
- **Intermediate**: $15,000 - $55,000 (3-8 months)  
- **Advanced**: $35,000 - $150,000 (5-18 months)

Services covered:
- Custom Web Applications
- Mobile App Development
- AI/ML Solutions
- Data Analytics Platforms
- Cloud Migration
- Digital Transformation

## Usage Flow

### 1. Initial Greeting
- Welcome message with service options
- Quick access buttons for common questions
- "Start Project Discussion" to begin requirements gathering

### 2. Requirements Collection
Six structured questions covering:
1. **Project Type**: Web app, mobile app, AI solution, etc.
2. **Business Goal**: Main objectives and desired outcomes
3. **Target Users**: Who will use the solution
4. **Key Features**: Required functionalities
5. **Timeline**: Preferred project duration
6. **Budget Range**: Approximate budget expectations

### 3. Estimate Generation
- AI analyzes requirements against pricing database
- Generates budget range and timeline estimate
- Automatic threshold check ($50,000 limit)

### 4. Agreement Process
- **Agree**: Generates ACCEPTED proposal → Chat locks
- **Disagree**: Ask for reason (budget vs. requirements)
  - Budget issue → REJECTED proposal → Chat locks
  - Update requirements → Restart collection process

### 5. Escalation Scenarios
- Budget exceeds $50,000 threshold
- Complex/non-standard requirements
- Explicit request for human agent
- All escalations generate ESCALATED proposal → Chat locks

## Database Schema

### Users Table
- `user_id`: Unique session identifier
- `session_start/end`: Session timestamps
- `status`: Session status (active, completed, escalated)

### Chat Messages Table
- `user_id`: Links to user session
- `message_type`: user/bot message classification
- `message_content`: Full message text
- `timestamp`: Message timestamp

### Proposals Table
- `user_id`: Links to user session
- `proposal_type`: ACCEPTED/REJECTED/ESCALATED
- `requirements`: Collected project requirements
- `estimated_price/timeline`: AI-generated estimates
- `proposal_content`: Full proposal text
- `rejection_reason`: Reason for rejection/escalation

### Service Pricing Table
- Configurable pricing matrix
- Service types and complexity levels
- Price ranges and timeline estimates
- Feature descriptions

## API Endpoints

### Main Routes
- `GET /`: Chat interface (HTML)
- `POST /chat`: Message processing
- `POST /reset`: Reset conversation state

### Response Format
```json
{
  "response": "AI response text",
  "input_locked": false,
  "requires_agreement": false,
  "show_options": false,
  "options": ["option1", "option2"],
  "proposal_status": "ACCEPTED/REJECTED/ESCALATED"
}
```

## Customization

### Adding New Services
Edit the `service_pricing` table in `db.py`:

```python
# Add new service pricing
cursor.execute('''
    INSERT INTO service_pricing 
    (service_type, complexity_level, min_price, max_price, ...)
    VALUES (?, ?, ?, ?, ...)
''', ('New Service', 'Basic', 10000, 25000, 2, 4, 'Description', 'Features'))
```

### Modifying Questions
Update `REQUIREMENT_QUESTIONS` in `chatbot_improved.py`:

```python
REQUIREMENT_QUESTIONS = [
    {
        "key": "new_question",
        "question": "Your question text?",
        "options": ["Option 1", "Option 2"],  # Optional
        "help": "Helper text"  # Optional
    }
]
```

### Changing Threshold
Update `THRESHOLD_VALUE` in the code or environment:

```python
THRESHOLD_VALUE = 75000  # New threshold: $75,000
```

## Technical Details

### AI Model
- **Provider**: OpenRouter AI
- **Model**: `tngtech/deepseek-r1t2-chimera:free`
- **Embedding**: `all-MiniLM-L6-v2` (SentenceTransformers)
- **Vector Search**: FAISS for document retrieval

### Frontend Features
- **Responsive Design**: Works on desktop and mobile
- **Interactive Buttons**: Streamlined user experience
- **Real-time Updates**: Instant message processing
- **Visual Indicators**: Typing indicators and status updates
- **Session Management**: Automatic chat locking after completion

### Security Features
- **Input Validation**: All user inputs validated
- **Session Isolation**: Each conversation is isolated
- **Data Encryption**: Secure data storage
- **API Rate Limiting**: Built-in request throttling

## Troubleshooting

### Common Issues

1. **API Key Error**
   ```
   ValueError: API_KEY not set in .env file!
   ```
   Solution: Add your OpenRouter API key to `.env` file

2. **Database Error**
   ```
   sqlite3.OperationalError: no such table: users
   ```
   Solution: Run `python db.py` to initialize database

3. **Import Error**
   ```
   ModuleNotFoundError: No module named 'sentence_transformers'
   ```
   Solution: Install dependencies with `pip install -r requirements.txt`

4. **Port Already in Use**
   ```
   OSError: [Errno 98] Address already in use
   ```
   Solution: Change port in `app.run(port=5001)` or kill existing process

### Performance Optimization

- **Caching**: Implement Redis for session caching
- **Database**: Use PostgreSQL for production
- **Load Balancing**: Deploy with Gunicorn + Nginx
- **Monitoring**: Add logging and error tracking

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## License

This project is proprietary software developed for ColPR Software Consultants LLC.

## Support

For technical support or questions:
- Email: hello@colpr-software.com
- Documentation: [Internal Wiki]
- Issues: [GitHub Issues]

---

**ColPR Software Consultants LLC** - Transforming businesses through innovative software solutions.