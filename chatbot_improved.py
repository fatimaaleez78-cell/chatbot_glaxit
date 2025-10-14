import requests
from sentence_transformers import SentenceTransformer
import faiss
import numpy as np
from flask import Flask, request, jsonify, render_template_string
import os
import re
from dotenv import load_dotenv
from db import generate_user_id, log_chat_message, store_proposal, get_service_pricing_reference

# Load environment variables
load_dotenv()
API_KEY = os.getenv("API_KEY")
if not API_KEY:
    raise ValueError("API_KEY not set in .env file!")

API_URL = "https://openrouter.ai/api/v1/chat/completions"
MODEL_ID = "tngtech/deepseek-r1t2-chimera:free"

EMBED_MODEL_NAME = "all-MiniLM-L6-v2"
CHUNK_SIZE = 800
TOP_K = 4
TXT_FILE_PATH = r"C:\Users\Aimen\Desktop\glaxit\colprsc.txt"
THRESHOLD_VALUE = 50000  # $50,000 threshold

# Initialize Flask app
app = Flask(__name__)

# Global variables for AI components
chunks = None
index = None
embed_model = None

# Enhanced deal state with proper structure
deal_state = {
    "user_id": None,
    "status": "greeting",  # greeting -> collecting -> estimating -> awaiting_agreement -> completed/escalated
    "current_step": 0,
    "requirements": {},
    "raw_requirements": [],
    "estimated_price": None,
    "estimated_timeline": None,
    "proposal_generated": False
}

# Structured requirement gathering questions
REQUIREMENT_QUESTIONS = [
    {
        "key": "project_type",
        "question": "What type of software solution are you looking for?",
        "options": [
            "Custom Web Application",
            "Mobile App (iOS/Android)",
            "AI/ML Solution",
            "Data Analytics Platform",
            "Cloud Migration",
            "Digital Transformation",
            "Other (please specify)"
        ]
    },
    {
        "key": "business_goal",
        "question": "What is the main business goal you want to achieve?",
        "help": "For example: automate processes, improve efficiency, reach more customers, analyze data, etc."
    },
    {
        "key": "target_users",
        "question": "Who will be using this solution?",
        "help": "For example: employees, customers, partners, general public, etc."
    },
    {
        "key": "key_features",
        "question": "What are the key features you need?",
        "help": "Please list the main functionalities you require"
    },
    {
        "key": "timeline",
        "question": "What is your preferred timeline?",
        "options": [
            "1-2 months",
            "3-4 months", 
            "5-6 months",
            "6+ months",
            "Flexible"
        ]
    },
    {
        "key": "budget_range",
        "question": "What is your approximate budget range?",
        "options": [
            "$5,000 - $15,000",
            "$15,000 - $30,000",
            "$30,000 - $50,000",
            "$50,000+",
            "Not sure"
        ]
    }
]

# Scripted answers for quick questions
SCRIPTED_ANSWERS = {
    "What services do you offer?": """🚀 **ColPR Software Consultants Services Overview:**

**Custom Software Development**
Tailored software solutions built to meet your specific business requirements and scale with your growth.

**Mobile App Development**
Native and cross-platform mobile applications that deliver exceptional user experiences.

**AI Solutions**
Future-proof AI-enhanced systems, built for scale, automation, and innovation.

**Data & Analytics**
Transform your data into actionable insights with advanced analytics solutions.

**Cloud Solutions**
Scalable cloud infrastructure and migration services to optimize performance.

**Digital Transformation**
End-to-end digital transformation strategies that modernize your business processes.

Would you like to start discussing your specific project requirements?""",

    "Tell me about ColPR Software Consultants": """🏢 **About ColPR Software Consultants**

ColPR Software Consultants is a leading software consultancy delivering premium custom software solutions, web development, mobile applications, and digital transformation services for businesses worldwide.

**Our Mission:** Design custom software that learns, adapts, and lasts, built through innovation, automation, and a relentless focus on your success.

**Why Choose ColPR?**
- End-to-end solutions from concept to deployment
- Agile development with best practices
- Competitive pricing and personalized service
- Ongoing support & maintenance

Ready to discuss how we can transform your business?""",

    "Contact information": """📞 **Contact ColPR Software Consultants**

- 📧 Email: hello@colpr-software.com
- 🌐 Website: www.colpr-software.com
- 📞 Phone: Available upon request

**Business Hours:** Monday-Friday: 9:00 AM - 6:00 PM

Would you like to schedule a consultation or discuss your project requirements?"""
}

def load_and_chunk(txt_path, chunk_size=CHUNK_SIZE):
    """Load text file and split into chunks"""
    try:
        with open(txt_path, "r", encoding="utf-8") as f:
            text = f.read()
    except FileNotFoundError:
        print(f"Warning: File {txt_path} not found. Using default text.")
        text = """
        ColPR Software Consultants is a leading software consultancy delivering premium custom software solutions, 
        mobile app development, digital transformation services, and IT consulting. 
        We specialize in creating tailored solutions that drive innovation and help businesses achieve their digital goals.
        """
    
    chunks = []
    for i in range(0, len(text), chunk_size):
        chunk = text[i:i+chunk_size].strip()
        if chunk:
            chunks.append(chunk)
    return chunks

def build_faiss_index(chunks, model_name=EMBED_MODEL_NAME):
    """Build FAISS index from text chunks"""
    model = SentenceTransformer(model_name)
    if not chunks:
        chunks = ["ColPR Software Consultants provides IT services and software development."]
    
    embeddings = model.encode(chunks, show_progress_bar=True, convert_to_numpy=True)
    d = embeddings.shape[1]
    index = faiss.IndexFlatL2(d)
    index.add(embeddings.astype(np.float32))
    return index, model

def retrieve_top_k(query, index, chunks, embed_model, k=TOP_K):
    """Retrieve top k relevant chunks for a query"""
    q_emb = embed_model.encode([query], convert_to_numpy=True)
    D, I = index.search(q_emb.astype(np.float32), k)
    
    valid_indices = [idx for idx in I[0] if idx < len(chunks)]
    return [chunks[idx] for idx in valid_indices]

def extract_price_from_text(text):
    """Extract price range from text and return lower bound as integer"""
    # Look for patterns like $X,XXX-$X,XXX or $XK-$XK
    price_patterns = [
        r'\$(\d{1,3}(?:,\d{3})*)\s*[-–]\s*\$(\d{1,3}(?:,\d{3})*)',  # $50,000-$75,000
        r'\$(\d+)k\s*[-–]\s*\$(\d+)k',  # $50k-$75k
        r'\$(\d{1,3}(?:,\d{3})*)',  # Single price $50,000
        r'\$(\d+)k'  # Single price $50k
    ]
    
    for pattern in price_patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            try:
                if 'k' in pattern.lower():
                    # Handle k format (thousands)
                    lower_price = int(match.group(1)) * 1000
                else:
                    # Handle full number format
                    lower_price = int(match.group(1).replace(',', ''))
                return lower_price
            except (ValueError, IndexError):
                continue
    
    return 0

def build_messages_for_estimation(requirements):
    """Build messages specifically for price estimation"""
    pricing_reference = get_service_pricing_reference()
    
    requirements_text = "\n".join([f"- {key}: {value}" for key, value in requirements.items()])
    
    system_prompt = f"""
You are a pricing specialist for ColPR Software Consultants. Based on the client requirements, provide ONLY a budget estimate and timeline in this EXACT format:

Budget: $X,XXX-$X,XXX
Timeline: X-X months

Use this pricing reference from our database:
{pricing_reference}

Requirements to estimate:
{requirements_text}

Provide ONLY the budget and timeline estimate. Do not include any other text or explanations.
"""
    
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": "Please provide the budget and timeline estimate for these requirements."}
    ]
    return messages

def build_messages_for_conversation(retrieved_chunks, user_question, deal_state):
    """Build messages for general conversation"""
    current_step = deal_state.get("current_step", 0)
    status = deal_state.get("status", "greeting")
    
    if status == "greeting":
        system_prompt = """
You are ColPR Software Consultants' AI Sales Assistant. 

Your role is to:
1. Greet new visitors warmly and professionally
2. Briefly introduce ColPR's services
3. Ask if they'd like to discuss a specific project or need general information
4. Guide them to start the requirements gathering process

Keep responses concise and friendly. Always end by asking what specific service they're interested in or if they'd like to start discussing their project requirements.
"""
    elif status == "collecting":
        system_prompt = f"""
You are ColPR Software Consultants' AI Sales Assistant helping gather project requirements.

Current step: {current_step + 1} of {len(REQUIREMENT_QUESTIONS)}

Your role is to:
1. Ask clear, structured questions to understand the client's needs
2. Provide helpful explanations when clients are unsure
3. Guide them through the requirements gathering process
4. Be encouraging and professional

Current requirements gathered: {deal_state.get('requirements', {})}

Ask questions one at a time and help clarify when needed. Keep responses focused and helpful.
"""
    else:
        system_prompt = """
You are ColPR Software Consultants' AI Sales Assistant. 

Provide helpful, professional responses while staying focused on the client's software development needs.
"""
    
    context = "\n\n---\n\n".join(retrieved_chunks)
    if len(context) > 2000:
        context = context[:2000] + "\n\n[TRUNCATED]"

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": f"Context:\n{context}\n\nClient: {user_question}"}
    ]
    return messages

def call_deepseek_chat(messages):
    """Call the OpenRouter API for AI responses"""
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }
    payload = {
        "model": MODEL_ID,
        "messages": messages,
        "temperature": 0.3,
        "max_tokens": 600
    }
    
    try:
        r = requests.post(API_URL, headers=headers, json=payload, timeout=60)
        r.raise_for_status()
        data = r.json()
        return data["choices"][0]["message"]["content"]
    except requests.exceptions.RequestException as e:
        print(f"API Error: {e}")
        return "I apologize, but I'm currently experiencing technical difficulties. Please try again shortly."

def generate_proposal(proposal_type, requirements, estimated_price, estimated_timeline, rejection_reason=None):
    """Generate a professional proposal based on type"""
    requirements_text = "\n".join([f"• {key.replace('_', ' ').title()}: {value}" for key, value in requirements.items()])
    
    if proposal_type == "ACCEPTED":
        proposal = f"""
✅ **ACCEPTED PROPOSAL**

**Project Requirements:**
{requirements_text}

**Estimated Investment:** {estimated_price}
**Estimated Timeline:** {estimated_timeline}

**Next Steps:**
- Detailed project planning and technical specification
- Contract preparation and signing
- Project kickoff and development timeline
- Regular progress updates and milestone reviews

**What to Expect:**
- Our team will contact you within 24 hours to finalize details
- Dedicated project manager assignment
- Agile development process with regular check-ins
- Quality assurance and testing throughout development

Thank you for choosing ColPR Software Consultants! We're excited to bring your vision to life.
"""
    elif proposal_type == "REJECTED":
        proposal = f"""
❌ **PROPOSAL SUMMARY - BUDGET CONCERNS**

**Project Requirements:**
{requirements_text}

**Estimated Investment:** {estimated_price}
**Estimated Timeline:** {estimated_timeline}

**Reason for Escalation:** {rejection_reason}

**Next Steps:**
- Our Sales Team will review your requirements and budget constraints
- They will explore flexible payment options and alternative solutions
- Potential scope adjustments to meet your budget requirements
- Discussion of phased development approach

Our Sales Team will contact you within 24 hours to discuss customized options that work within your budget.
"""
    else:  # ESCALATED
        proposal = f"""
🚀 **HIGH-VALUE PROJECT ESCALATION**

**Project Requirements:**
{requirements_text}

**Estimated Investment:** {estimated_price}
**Estimated Timeline:** {estimated_timeline}

**Escalation Reason:** Project value exceeds our automated processing threshold ($50,000)

**Premium Service Benefits:**
- Dedicated senior project manager
- Direct access to our technical leadership team
- Enhanced quality assurance and testing
- Priority support and faster delivery options
- Flexible payment and milestone structures

Our specialized Sales Team will contact you within 24 hours to discuss your high-value project and provide personalized service options.
"""
    
    return proposal

@app.route('/')
def home():
    """Serve the main chat interface"""
    global deal_state
    if deal_state["user_id"] is None:
        deal_state["user_id"] = generate_user_id()
        print(f"New session started with user_id: {deal_state['user_id']}")
    
    return render_template_string("""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>ColPR Software Consultants - AI Sales Assistant</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            height: 100vh;
            display: flex;
            justify-content: center;
            align-items: center;
        }
        
        .chat-container {
            width: 90%;
            max-width: 800px;
            height: 80vh;
            background: white;
            border-radius: 20px;
            box-shadow: 0 20px 40px rgba(0,0,0,0.1);
            display: flex;
            flex-direction: column;
            overflow: hidden;
        }
        
        .chat-header {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 20px;
            text-align: center;
        }
        
        .chat-header h1 {
            font-size: 24px;
            margin-bottom: 5px;
        }
        
        .chat-header p {
            opacity: 0.9;
            font-size: 14px;
        }
        
        .chat-messages {
            flex: 1;
            padding: 20px;
            overflow-y: auto;
            background: #f8f9fa;
        }
        
        .message {
            margin-bottom: 15px;
            display: flex;
            align-items: flex-start;
        }
        
        .message.user {
            justify-content: flex-end;
        }
        
        .message.bot {
            justify-content: flex-start;
        }
        
        .message-content {
            max-width: 70%;
            padding: 12px 16px;
            border-radius: 18px;
            word-wrap: break-word;
        }
        
        .message.user .message-content {
            background: #667eea;
            color: white;
        }
        
        .message.bot .message-content {
            background: white;
            color: #333;
            border: 1px solid #e0e0e0;
        }
        
        .chat-input-area {
            padding: 20px;
            background: white;
            border-top: 1px solid #e0e0e0;
        }
        
        .input-container {
            display: flex;
            gap: 10px;
        }
        
        #messageInput {
            flex: 1;
            padding: 12px 16px;
            border: 2px solid #e0e0e0;
            border-radius: 25px;
            outline: none;
            font-size: 14px;
        }
        
        #messageInput:focus {
            border-color: #667eea;
        }
        
        #sendButton {
            padding: 12px 24px;
            background: #667eea;
            color: white;
            border: none;
            border-radius: 25px;
            cursor: pointer;
            font-weight: 600;
        }
        
        #sendButton:hover {
            background: #5a6fd8;
        }
        
        #sendButton:disabled {
            background: #ccc;
            cursor: not-allowed;
        }
        
        .button-group {
            display: flex;
            flex-wrap: wrap;
            gap: 10px;
            margin-top: 10px;
        }
        
        .option-button {
            padding: 8px 16px;
            background: #f0f0f0;
            border: 2px solid #e0e0e0;
            border-radius: 20px;
            cursor: pointer;
            font-size: 14px;
            transition: all 0.3s;
        }
        
        .option-button:hover {
            background: #667eea;
            color: white;
            border-color: #667eea;
        }
        
        .agreement-buttons {
            display: flex;
            gap: 15px;
            margin-top: 15px;
        }
        
        .agree-btn {
            padding: 12px 24px;
            background: #28a745;
            color: white;
            border: none;
            border-radius: 25px;
            cursor: pointer;
            font-weight: 600;
        }
        
        .disagree-btn {
            padding: 12px 24px;
            background: #dc3545;
            color: white;
            border: none;
            border-radius: 25px;
            cursor: pointer;
            font-weight: 600;
        }
        
        .complete-btn {
            padding: 10px 20px;
            background: #17a2b8;
            color: white;
            border: none;
            border-radius: 20px;
            cursor: pointer;
            font-weight: 600;
            margin-top: 10px;
        }
        
        .typing-indicator {
            display: none;
            align-items: center;
            gap: 5px;
            color: #666;
            font-style: italic;
            margin-bottom: 10px;
        }
        
        .typing-dots {
            display: flex;
            gap: 2px;
        }
        
        .typing-dot {
            width: 6px;
            height: 6px;
            background: #666;
            border-radius: 50%;
            animation: typing 1.4s infinite;
        }
        
        .typing-dot:nth-child(2) { animation-delay: 0.2s; }
        .typing-dot:nth-child(3) { animation-delay: 0.4s; }
        
        @keyframes typing {
            0%, 60%, 100% { transform: translateY(0); }
            30% { transform: translateY(-10px); }
        }
        
        .locked-message {
            text-align: center;
            padding: 20px;
            background: #f8f9fa;
            border-radius: 10px;
            margin-top: 10px;
            color: #666;
            font-style: italic;
        }
    </style>
</head>
<body>
    <div class="chat-container">
        <div class="chat-header">
            <h1>ColPR Software Consultants</h1>
            <p>AI Sales Assistant - Let's discuss your project requirements</p>
        </div>
        
        <div class="chat-messages" id="chatMessages">
            <div class="message bot">
                <div class="message-content">
                    👋 Welcome to ColPR Software Consultants! I'm your AI Sales Assistant.<br><br>
                    I'm here to help you explore our software development services and gather your project requirements.<br><br>
                    <strong>How can I help you today?</strong>
                    <div class="button-group">
                        <button class="option-button" onclick="sendQuickMessage('Start project discussion')">Start Project Discussion</button>
                        <button class="option-button" onclick="sendQuickMessage('What services do you offer?')">Our Services</button>
                        <button class="option-button" onclick="sendQuickMessage('Tell me about ColPR Software Consultants')">About Us</button>
                        <button class="option-button" onclick="sendQuickMessage('Contact information')">Contact Info</button>
                    </div>
                </div>
            </div>
        </div>
        
        <div class="typing-indicator" id="typingIndicator">
            <span>AI Assistant is typing</span>
            <div class="typing-dots">
                <div class="typing-dot"></div>
                <div class="typing-dot"></div>
                <div class="typing-dot"></div>
            </div>
        </div>
        
        <div class="chat-input-area">
            <div class="input-container">
                <input type="text" id="messageInput" placeholder="Type your message here..." disabled>
                <button id="sendButton" onclick="sendMessage()" disabled>Send</button>
            </div>
            <div id="lockedMessage" class="locked-message" style="display: none;">
                This chat session has ended. Thank you for your interest in ColPR Software Consultants!
            </div>
        </div>
    </div>

    <script>
        let isInputLocked = false;
        let isWaitingForResponse = false;
        
        // Enable input after page loads
        window.onload = function() {
            document.getElementById('messageInput').disabled = false;
            document.getElementById('sendButton').disabled = false;
            document.getElementById('messageInput').focus();
        };
        
        // Send message on Enter key
        document.getElementById('messageInput').addEventListener('keypress', function(e) {
            if (e.key === 'Enter' && !isInputLocked && !isWaitingForResponse) {
                sendMessage();
            }
        });
        
        function sendMessage() {
            if (isInputLocked || isWaitingForResponse) return;
            
            const input = document.getElementById('messageInput');
            const message = input.value.trim();
            
            if (!message) return;
            
            addMessage(message, 'user');
            input.value = '';
            
            sendToServer(message);
        }
        
        function sendQuickMessage(message) {
            if (isInputLocked || isWaitingForResponse) return;
            
            addMessage(message, 'user');
            sendToServer(message);
        }
        
        function sendToServer(message) {
            isWaitingForResponse = true;
            showTypingIndicator();
            disableInput();
            
            fetch('/chat', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({ message: message })
            })
            .then(response => response.json())
            .then(data => {
                hideTypingIndicator();
                handleResponse(data);
            })
            .catch(error => {
                hideTypingIndicator();
                console.error('Error:', error);
                addMessage('Sorry, I encountered an error. Please try again.', 'bot');
                enableInput();
            })
            .finally(() => {
                isWaitingForResponse = false;
            });
        }
        
        function handleResponse(data) {
            addMessage(data.response, 'bot');
            
            // Handle different response types
            if (data.input_locked || data.proposal_status) {
                lockInput();
            } else if (data.requires_agreement) {
                addAgreementButtons();
            } else if (data.requires_reason) {
                addReasonButtons();
            } else if (data.show_options && data.options) {
                addOptionButtons(data.options);
            } else if (data.show_complete_button) {
                addCompleteButton();
            } else {
                enableInput();
            }
        }
        
        function addMessage(content, sender) {
            const messagesContainer = document.getElementById('chatMessages');
            const messageDiv = document.createElement('div');
            messageDiv.className = `message ${sender}`;
            
            const contentDiv = document.createElement('div');
            contentDiv.className = 'message-content';
            contentDiv.innerHTML = content.replace(/\n/g, '<br>');
            
            messageDiv.appendChild(contentDiv);
            messagesContainer.appendChild(messageDiv);
            messagesContainer.scrollTop = messagesContainer.scrollHeight;
        }
        
        function addAgreementButtons() {
            const messagesContainer = document.getElementById('chatMessages');
            const lastMessage = messagesContainer.lastElementChild;
            const contentDiv = lastMessage.querySelector('.message-content');
            
            const buttonContainer = document.createElement('div');
            buttonContainer.className = 'agreement-buttons';
            
            const agreeBtn = document.createElement('button');
            agreeBtn.className = 'agree-btn';
            agreeBtn.textContent = '✓ Yes, I agree';
            agreeBtn.onclick = () => {
                buttonContainer.remove();
                sendQuickMessage('Yes, I agree with this estimate');
            };
            
            const disagreeBtn = document.createElement('button');
            disagreeBtn.className = 'disagree-btn';
            disagreeBtn.textContent = '✗ No, I need changes';
            disagreeBtn.onclick = () => {
                buttonContainer.remove();
                sendQuickMessage('No, I need to make changes');
            };
            
            buttonContainer.appendChild(agreeBtn);
            buttonContainer.appendChild(disagreeBtn);
            contentDiv.appendChild(buttonContainer);
        }
        
        function addReasonButtons() {
            const messagesContainer = document.getElementById('chatMessages');
            const lastMessage = messagesContainer.lastElementChild;
            const contentDiv = lastMessage.querySelector('.message-content');
            
            const buttonContainer = document.createElement('div');
            buttonContainer.className = 'button-group';
            
            const budgetBtn = document.createElement('button');
            budgetBtn.className = 'option-button';
            budgetBtn.textContent = '💰 Budget Issue';
            budgetBtn.onclick = () => {
                buttonContainer.remove();
                sendQuickMessage('Budget issue - the price is too high for me');
            };
            
            const requirementsBtn = document.createElement('button');
            requirementsBtn.className = 'option-button';
            requirementsBtn.textContent = '📝 Update Requirements';
            requirementsBtn.onclick = () => {
                buttonContainer.remove();
                sendQuickMessage('I want to update my requirements');
            };
            
            buttonContainer.appendChild(budgetBtn);
            buttonContainer.appendChild(requirementsBtn);
            contentDiv.appendChild(buttonContainer);
        }
        
        function addOptionButtons(options) {
            const messagesContainer = document.getElementById('chatMessages');
            const lastMessage = messagesContainer.lastElementChild;
            const contentDiv = lastMessage.querySelector('.message-content');
            
            const buttonContainer = document.createElement('div');
            buttonContainer.className = 'button-group';
            
            options.forEach(option => {
                const btn = document.createElement('button');
                btn.className = 'option-button';
                btn.textContent = option;
                btn.onclick = () => {
                    buttonContainer.remove();
                    sendQuickMessage(option);
                };
                buttonContainer.appendChild(btn);
            });
            
            contentDiv.appendChild(buttonContainer);
        }
        
        function addCompleteButton() {
            const messagesContainer = document.getElementById('chatMessages');
            const lastMessage = messagesContainer.lastElementChild;
            const contentDiv = lastMessage.querySelector('.message-content');
            
            const buttonContainer = document.createElement('div');
            buttonContainer.style.textAlign = 'center';
            
            const completeBtn = document.createElement('button');
            completeBtn.className = 'complete-btn';
            completeBtn.textContent = '✓ Complete Requirements & Get Estimate';
            completeBtn.onclick = () => {
                buttonContainer.remove();
                sendQuickMessage('I have completed all my requirements. Please provide the estimate.');
            };
            
            buttonContainer.appendChild(completeBtn);
            contentDiv.appendChild(buttonContainer);
        }
        
        function showTypingIndicator() {
            document.getElementById('typingIndicator').style.display = 'flex';
        }
        
        function hideTypingIndicator() {
            document.getElementById('typingIndicator').style.display = 'none';
        }
        
        function disableInput() {
            document.getElementById('messageInput').disabled = true;
            document.getElementById('sendButton').disabled = true;
        }
        
        function enableInput() {
            if (!isInputLocked) {
                document.getElementById('messageInput').disabled = false;
                document.getElementById('sendButton').disabled = false;
                document.getElementById('messageInput').focus();
            }
        }
        
        function lockInput() {
            isInputLocked = true;
            document.getElementById('messageInput').style.display = 'none';
            document.getElementById('sendButton').style.display = 'none';
            document.getElementById('lockedMessage').style.display = 'block';
        }
    </script>
</body>
</html>
""")

@app.route('/chat', methods=['POST'])
def chat():
    """Handle chat messages with improved structure"""
    global deal_state
    
    try:
        data = request.get_json()
        user_message = data.get('message', '').strip()
        
        if not user_message:
            return jsonify({'error': 'Empty message'}), 400
        
        # Log user message
        log_chat_message(deal_state["user_id"], user_message)
        
        # Check if session is locked
        if deal_state["status"] in ["completed", "escalated", "threshold_exceeded"]:
            response_data = {
                'response': "This chat session has ended. Please refresh the page to start a new conversation.",
                'input_locked': True
            }
            log_chat_message(deal_state["user_id"], user_message, response_data['response'])
            return jsonify(response_data)
        
        # Handle scripted answers
        if user_message in SCRIPTED_ANSWERS:
            response_data = {
                'response': SCRIPTED_ANSWERS[user_message],
                'input_locked': False
            }
            log_chat_message(deal_state["user_id"], user_message, response_data['response'])
            return jsonify(response_data)
        
        # Handle human agent request
        if any(keyword in user_message.lower() for keyword in ["human", "agent", "representative", "talk to someone"]):
            response_data = {
                'response': "I understand you'd like to speak with a human representative. Your request has been escalated to our Sales Team, who will contact you within 24 hours. Thank you for your interest in ColPR Software Consultants!",
                'input_locked': True
            }
            deal_state["status"] = "escalated"
            log_chat_message(deal_state["user_id"], user_message, response_data['response'])
            return jsonify(response_data)
        
        # Handle start project discussion
        if "start project discussion" in user_message.lower():
            deal_state["status"] = "collecting"
            deal_state["current_step"] = 0
            
            question = REQUIREMENT_QUESTIONS[0]
            response = f"Great! Let's gather your project requirements step by step.\n\n**Step 1 of {len(REQUIREMENT_QUESTIONS)}:**\n\n{question['question']}"
            
            if 'options' in question:
                response_data = {
                    'response': response,
                    'show_options': True,
                    'options': question['options'],
                    'input_locked': False
                }
            else:
                response += f"\n\n💡 *Tip: {question.get('help', 'Please provide as much detail as possible.')}*"
                response_data = {
                    'response': response,
                    'input_locked': False
                }
            
            log_chat_message(deal_state["user_id"], user_message, response_data['response'])
            return jsonify(response_data)
        
        # Handle requirements collection
        if deal_state["status"] == "collecting":
            current_step = deal_state["current_step"]
            
            if current_step < len(REQUIREMENT_QUESTIONS):
                # Store current answer
                question_key = REQUIREMENT_QUESTIONS[current_step]["key"]
                deal_state["requirements"][question_key] = user_message
                deal_state["raw_requirements"].append(user_message)
                
                # Move to next question
                deal_state["current_step"] += 1
                
                if deal_state["current_step"] < len(REQUIREMENT_QUESTIONS):
                    # Ask next question
                    next_question = REQUIREMENT_QUESTIONS[deal_state["current_step"]]
                    response = f"**Step {deal_state['current_step'] + 1} of {len(REQUIREMENT_QUESTIONS)}:**\n\n{next_question['question']}"
                    
                    if 'options' in next_question:
                        response_data = {
                            'response': response,
                            'show_options': True,
                            'options': next_question['options'],
                            'input_locked': False
                        }
                    else:
                        response += f"\n\n💡 *Tip: {next_question.get('help', 'Please provide as much detail as possible.')}*"
                        response_data = {
                            'response': response,
                            'input_locked': False
                        }
                else:
                    # All questions completed, show summary and complete button
                    summary = "Perfect! I've gathered all your requirements:\n\n"
                    for key, value in deal_state["requirements"].items():
                        summary += f"• **{key.replace('_', ' ').title()}:** {value}\n"
                    
                    summary += "\n**Would you like to add anything else or shall I prepare your estimate?**"
                    
                    response_data = {
                        'response': summary,
                        'show_complete_button': True,
                        'input_locked': False
                    }
                
                log_chat_message(deal_state["user_id"], user_message, response_data['response'])
                return jsonify(response_data)
        
        # Handle estimate completion request
        completion_phrases = [
            "complete", "estimate", "done", "finished", "ready", "calculate", 
            "provide estimate", "get estimate", "show estimate", "completed all my requirements"
        ]
        
        if any(phrase in user_message.lower() for phrase in completion_phrases) and deal_state["requirements"]:
            # Generate estimate
            messages = build_messages_for_estimation(deal_state["requirements"])
            estimate_response = call_deepseek_chat(messages)
            
            # Extract price and timeline
            price_match = re.search(r'Budget: \$([\d,k]+(?:\.\d+)?)\s*[-–]\s*\$([\d,k]+(?:\.\d+)?)', estimate_response)
            timeline_match = re.search(r'Timeline: ([\d–\w\s]+)', estimate_response)
            
            if price_match and timeline_match:
                deal_state["estimated_price"] = f"${price_match.group(1)}–${price_match.group(2)}"
                deal_state["estimated_timeline"] = timeline_match.group(1)
                
                # Check threshold
                lower_price = extract_price_from_text(deal_state["estimated_price"])
                
                if lower_price >= THRESHOLD_VALUE:
                    # Generate escalation proposal
                    proposal = generate_proposal(
                        "ESCALATED",
                        deal_state["requirements"],
                        deal_state["estimated_price"],
                        deal_state["estimated_timeline"]
                    )
                    
                    # Store escalated proposal
                    requirements_text = "\n".join([f"{key}: {value}" for key, value in deal_state["requirements"].items()])
                    store_proposal(
                        user_id=deal_state["user_id"],
                        proposal_type='ESCALATED',
                        requirements=requirements_text,
                        estimated_price=deal_state['estimated_price'],
                        estimated_timeline=deal_state['estimated_timeline'],
                        proposal_content=proposal,
                        rejection_reason='Threshold exceed concerns'
                    )
                    
                    response = estimate_response + "\n\n" + proposal + "\n\n📞 **Thank you for your interest! Our Sales Team will contact you within 24 hours. Goodbye!**"
                    
                    response_data = {
                        'response': response,
                        'input_locked': True,
                        'proposal_status': 'ESCALATED'
                    }
                    deal_state["status"] = "threshold_exceeded"
                else:
                    # Show estimate and ask for agreement
                    response = estimate_response + "\n\n**Do you agree with this estimate?**"
                    response_data = {
                        'response': response,
                        'requires_agreement': True
                    }
                    deal_state["status"] = "awaiting_agreement"
            else:
                response_data = {
                    'response': "I apologize, but I couldn't generate a proper estimate. Let me try again with your requirements.",
                    'input_locked': False
                }
            
            log_chat_message(deal_state["user_id"], user_message, response_data['response'])
            return jsonify(response_data)
        
        # Handle agreement responses
        if deal_state["status"] == "awaiting_agreement":
            if "yes" in user_message.lower() and "agree" in user_message.lower():
                # Generate accepted proposal
                proposal = generate_proposal(
                    "ACCEPTED",
                    deal_state["requirements"],
                    deal_state["estimated_price"],
                    deal_state["estimated_timeline"]
                )
                
                # Store accepted proposal
                requirements_text = "\n".join([f"{key}: {value}" for key, value in deal_state["requirements"].items()])
                store_proposal(
                    user_id=deal_state["user_id"],
                    proposal_type='ACCEPTED',
                    requirements=requirements_text,
                    estimated_price=deal_state['estimated_price'],
                    estimated_timeline=deal_state['estimated_timeline'],
                    proposal_content=proposal
                )
                
                response = proposal + "\n\n✅ **Thank you for agreeing! Your proposal has been ACCEPTED. We'll contact you within 24 hours. Goodbye!**"
                
                response_data = {
                    'response': response,
                    'input_locked': True,
                    'proposal_status': 'ACCEPTED'
                }
                deal_state["status"] = "completed"
                
            elif "no" in user_message.lower() or "changes" in user_message.lower():
                response_data = {
                    'response': "I understand you'd like to make changes. Could you tell me the reason?\n\n**Is it:**",
                    'requires_reason': True
                }
                deal_state["status"] = "awaiting_reason"
            else:
                response_data = {
                    'response': "Please let me know if you agree with the estimate or if you need changes.",
                    'requires_agreement': True
                }
            
            log_chat_message(deal_state["user_id"], user_message, response_data['response'])
            return jsonify(response_data)
        
        # Handle reason for disagreement
        if deal_state["status"] == "awaiting_reason":
            if any(keyword in user_message.lower() for keyword in ["budget", "price", "cost", "expensive", "too much", "high"]):
                # Generate rejected proposal
                proposal = generate_proposal(
                    "REJECTED",
                    deal_state["requirements"],
                    deal_state["estimated_price"],
                    deal_state["estimated_timeline"],
                    "Budget concerns"
                )
                
                # Store rejected proposal
                requirements_text = "\n".join([f"{key}: {value}" for key, value in deal_state["requirements"].items()])
                store_proposal(
                    user_id=deal_state["user_id"],
                    proposal_type='REJECTED',
                    requirements=requirements_text,
                    estimated_price=deal_state['estimated_price'],
                    estimated_timeline=deal_state['estimated_timeline'],
                    proposal_content=proposal,
                    rejection_reason='Budget concerns'
                )
                
                response = proposal + "\n\n💼 **Our Sales Team will contact you within 24 hours to discuss flexible options. Goodbye!**"
                
                response_data = {
                    'response': response,
                    'input_locked': True,
                    'proposal_status': 'REJECTED'
                }
                deal_state["status"] = "completed"
                
            elif any(keyword in user_message.lower() for keyword in ["update", "requirements", "change", "modify"]):
                # Reset to requirements gathering
                deal_state["status"] = "collecting"
                deal_state["current_step"] = 0
                deal_state["requirements"] = {}
                deal_state["raw_requirements"] = []
                
                response_data = {
                    'response': "Of course! Let's update your requirements. I'll ask the questions again so you can provide updated information.\n\n**Step 1 of 6:**\n\nWhat type of software solution are you looking for?",
                    'show_options': True,
                    'options': REQUIREMENT_QUESTIONS[0]['options']
                }
            else:
                response_data = {
                    'response': "I didn't quite understand. Is the issue with the budget/price, or do you want to update your requirements?",
                    'requires_reason': True
                }
            
            log_chat_message(deal_state["user_id"], user_message, response_data['response'])
            return jsonify(response_data)
        
        # Handle general conversation
        retrieved = retrieve_top_k(user_message, index, chunks, embed_model, k=TOP_K)
        messages = build_messages_for_conversation(retrieved, user_message, deal_state)
        response = call_deepseek_chat(messages)
        
        response_data = {
            'response': response,
            'input_locked': False
        }
        
        log_chat_message(deal_state["user_id"], user_message, response_data['response'])
        return jsonify(response_data)
        
    except Exception as e:
        print(f"Error in chat endpoint: {e}")
        response_data = {
            'response': 'I apologize, but I encountered an error. Please try again.',
            'error': True,
            'input_locked': False
        }
        return jsonify(response_data), 500

@app.route('/reset', methods=['POST'])
def reset_chat():
    """Reset the conversation state"""
    global deal_state
    user_id = deal_state["user_id"]
    deal_state = {
        "user_id": user_id,
        "status": "greeting",
        "current_step": 0,
        "requirements": {},
        "raw_requirements": [],
        "estimated_price": None,
        "estimated_timeline": None,
        "proposal_generated": False
    }
    return jsonify({'status': 'Chat reset successfully'})

def initialize_ai():
    """Initialize AI components"""
    global chunks, index, embed_model
    print("Loading & indexing ColPR data...")
    chunks = load_and_chunk(TXT_FILE_PATH)
    index, embed_model = build_faiss_index(chunks)
    print("AI system initialized successfully!")

if __name__ == '__main__':
    initialize_ai()
    print("Starting Flask server on http://localhost:5000")
    app.run(debug=True, host='0.0.0.0', port=5000)