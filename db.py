import sqlite3
import datetime
import json
import os
from typing import Optional, Dict, Any

# Database file path
DB_PATH = "chatbot_database.db"

def init_database():
    """Initialize the database with required tables"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Create users table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_start TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            session_end TIMESTAMP,
            status TEXT DEFAULT 'active'
        )
    ''')
    
    # Create chat_messages table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS chat_messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            message_type TEXT CHECK(message_type IN ('user', 'bot')),
            message_content TEXT NOT NULL,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (user_id)
        )
    ''')
    
    # Create proposals table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS proposals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            proposal_type TEXT CHECK(proposal_type IN ('ACCEPTED', 'REJECTED', 'ESCALATED')),
            requirements TEXT NOT NULL,
            estimated_price TEXT,
            estimated_timeline TEXT,
            proposal_content TEXT,
            rejection_reason TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (user_id)
        )
    ''')
    
    # Create service_pricing table with sample data
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS service_pricing (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            service_type TEXT NOT NULL,
            complexity_level TEXT NOT NULL,
            min_price INTEGER,
            max_price INTEGER,
            min_timeline_months INTEGER,
            max_timeline_months INTEGER,
            description TEXT,
            features TEXT
        )
    ''')
    
    # Insert sample pricing data if table is empty
    cursor.execute('SELECT COUNT(*) FROM service_pricing')
    if cursor.fetchone()[0] == 0:
        sample_pricing = [
            ('Custom Web Application', 'Basic', 5000, 15000, 1, 3, 'Simple web application with basic features', 'User authentication, basic CRUD operations, responsive design'),
            ('Custom Web Application', 'Intermediate', 15000, 35000, 3, 5, 'Complex web application with advanced features', 'Advanced user management, API integrations, payment processing, admin dashboard'),
            ('Custom Web Application', 'Advanced', 35000, 75000, 5, 8, 'Enterprise-level web application', 'Complex business logic, multiple integrations, advanced security, scalable architecture'),
            
            ('Mobile App (iOS/Android)', 'Basic', 8000, 20000, 2, 4, 'Simple mobile app with core features', 'Basic UI, core functionality, app store deployment'),
            ('Mobile App (iOS/Android)', 'Intermediate', 20000, 45000, 4, 6, 'Feature-rich mobile application', 'Advanced UI/UX, push notifications, offline functionality, API integrations'),
            ('Mobile App (iOS/Android)', 'Advanced', 45000, 100000, 6, 10, 'Complex mobile application', 'Advanced features, real-time functionality, complex integrations, enterprise security'),
            
            ('AI/ML Solution', 'Basic', 10000, 25000, 2, 4, 'Basic AI implementation', 'Simple ML models, data processing, basic analytics'),
            ('AI/ML Solution', 'Intermediate', 25000, 55000, 4, 7, 'Advanced AI solution', 'Custom ML models, NLP processing, computer vision, advanced analytics'),
            ('AI/ML Solution', 'Advanced', 55000, 120000, 7, 12, 'Enterprise AI platform', 'Complex AI systems, deep learning, real-time processing, scalable infrastructure'),
            
            ('Data Analytics Platform', 'Basic', 7000, 18000, 2, 3, 'Basic analytics dashboard', 'Data visualization, basic reporting, simple dashboards'),
            ('Data Analytics Platform', 'Intermediate', 18000, 40000, 3, 6, 'Advanced analytics platform', 'Complex dashboards, real-time analytics, data warehousing, custom reports'),
            ('Data Analytics Platform', 'Advanced', 40000, 85000, 6, 9, 'Enterprise analytics solution', 'Big data processing, advanced ML analytics, enterprise integrations, real-time insights'),
            
            ('Cloud Migration', 'Basic', 8000, 20000, 1, 3, 'Simple cloud migration', 'Basic infrastructure migration, simple applications'),
            ('Cloud Migration', 'Intermediate', 20000, 45000, 3, 6, 'Complex cloud migration', 'Multi-service migration, database migration, security implementation'),
            ('Cloud Migration', 'Advanced', 45000, 100000, 6, 12, 'Enterprise cloud transformation', 'Complete infrastructure overhaul, microservices architecture, advanced security, compliance'),
            
            ('Digital Transformation', 'Basic', 10000, 25000, 2, 4, 'Basic digital transformation', 'Process automation, simple integrations, basic modernization'),
            ('Digital Transformation', 'Intermediate', 25000, 55000, 4, 8, 'Comprehensive digital transformation', 'Multiple system integrations, advanced automation, change management'),
            ('Digital Transformation', 'Advanced', 55000, 150000, 8, 18, 'Enterprise digital transformation', 'Complete business transformation, advanced technologies, organization-wide change')
        ]
        
        cursor.executemany('''
            INSERT INTO service_pricing 
            (service_type, complexity_level, min_price, max_price, min_timeline_months, max_timeline_months, description, features)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', sample_pricing)
    
    conn.commit()
    conn.close()
    print("Database initialized successfully!")

def generate_user_id() -> int:
    """Generate a new user ID and create user session"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute('INSERT INTO users (session_start) VALUES (CURRENT_TIMESTAMP)')
    user_id = cursor.lastrowid
    
    conn.commit()
    conn.close()
    
    return user_id

def log_chat_message(user_id: int, user_message: str, bot_response: str = None):
    """Log chat messages to database"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Log user message
    cursor.execute('''
        INSERT INTO chat_messages (user_id, message_type, message_content)
        VALUES (?, ?, ?)
    ''', (user_id, 'user', user_message))
    
    # Log bot response if provided
    if bot_response:
        cursor.execute('''
            INSERT INTO chat_messages (user_id, message_type, message_content)
            VALUES (?, ?, ?)
        ''', (user_id, 'bot', bot_response))
    
    conn.commit()
    conn.close()

def store_proposal(user_id: int, proposal_type: str, requirements: str, 
                  estimated_price: str = None, estimated_timeline: str = None,
                  proposal_content: str = None, rejection_reason: str = None):
    """Store proposal in database"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute('''
        INSERT INTO proposals 
        (user_id, proposal_type, requirements, estimated_price, estimated_timeline, 
         proposal_content, rejection_reason)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', (user_id, proposal_type, requirements, estimated_price, estimated_timeline,
          proposal_content, rejection_reason))
    
    # Update user session status
    cursor.execute('''
        UPDATE users SET status = ?, session_end = CURRENT_TIMESTAMP 
        WHERE user_id = ?
    ''', (proposal_type.lower(), user_id))
    
    conn.commit()
    conn.close()
    
    print(f"Stored {proposal_type} proposal for user {user_id}")

def get_service_pricing_reference() -> str:
    """Get service pricing reference for AI model"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT service_type, complexity_level, min_price, max_price, 
               min_timeline_months, max_timeline_months, description, features
        FROM service_pricing
        ORDER BY service_type, min_price
    ''')
    
    pricing_data = cursor.fetchall()
    conn.close()
    
    if not pricing_data:
        return "No pricing data available"
    
    # Format pricing data for AI model
    pricing_text = "SERVICE PRICING REFERENCE:\n\n"
    
    current_service = ""
    for row in pricing_data:
        service_type, complexity, min_price, max_price, min_timeline, max_timeline, description, features = row
        
        if service_type != current_service:
            pricing_text += f"\n**{service_type}:**\n"
            current_service = service_type
        
        pricing_text += f"  • {complexity}: ${min_price:,}-${max_price:,} ({min_timeline}-{max_timeline} months)\n"
        pricing_text += f"    {description}\n"
        if features:
            pricing_text += f"    Features: {features}\n"
    
    pricing_text += "\n**PRICING GUIDELINES:**\n"
    pricing_text += "- Basic: Simple requirements, standard features\n"
    pricing_text += "- Intermediate: Moderate complexity, custom features\n"
    pricing_text += "- Advanced: High complexity, enterprise features\n"
    pricing_text += "- Prices include development, testing, and deployment\n"
    pricing_text += "- Timeline includes planning, development, and delivery\n"
    
    return pricing_text

def get_chat_history(user_id: int) -> list:
    """Get chat history for a user"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT message_type, message_content, timestamp
        FROM chat_messages
        WHERE user_id = ?
        ORDER BY timestamp
    ''', (user_id,))
    
    messages = cursor.fetchall()
    conn.close()
    
    return [{"type": msg[0], "content": msg[1], "timestamp": msg[2]} for msg in messages]

def get_user_proposals(user_id: int) -> list:
    """Get all proposals for a user"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT proposal_type, requirements, estimated_price, estimated_timeline,
               proposal_content, rejection_reason, created_at
        FROM proposals
        WHERE user_id = ?
        ORDER BY created_at DESC
    ''', (user_id,))
    
    proposals = cursor.fetchall()
    conn.close()
    
    return [{
        "type": prop[0],
        "requirements": prop[1],
        "estimated_price": prop[2],
        "estimated_timeline": prop[3],
        "content": prop[4],
        "rejection_reason": prop[5],
        "created_at": prop[6]
    } for prop in proposals]

def get_analytics_data() -> Dict[str, Any]:
    """Get analytics data for admin dashboard"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Total users
    cursor.execute('SELECT COUNT(*) FROM users')
    total_users = cursor.fetchone()[0]
    
    # Total proposals by type
    cursor.execute('''
        SELECT proposal_type, COUNT(*) 
        FROM proposals 
        GROUP BY proposal_type
    ''')
    proposals_by_type = dict(cursor.fetchall())
    
    # Average session duration (for completed sessions)
    cursor.execute('''
        SELECT AVG(
            (julianday(session_end) - julianday(session_start)) * 24 * 60
        ) as avg_duration_minutes
        FROM users 
        WHERE session_end IS NOT NULL
    ''')
    avg_duration = cursor.fetchone()[0] or 0
    
    # Recent activity (last 7 days)
    cursor.execute('''
        SELECT DATE(session_start) as date, COUNT(*) as sessions
        FROM users 
        WHERE session_start >= datetime('now', '-7 days')
        GROUP BY DATE(session_start)
        ORDER BY date
    ''')
    recent_activity = cursor.fetchall()
    
    conn.close()
    
    return {
        "total_users": total_users,
        "proposals_by_type": proposals_by_type,
        "avg_session_duration_minutes": round(avg_duration, 2),
        "recent_activity": [{"date": row[0], "sessions": row[1]} for row in recent_activity]
    }

# Initialize database when module is imported
if __name__ == "__main__":
    init_database()
else:
    # Check if database exists, if not create it
    if not os.path.exists(DB_PATH):
        init_database()