import requests
from sentence_transformers import SentenceTransformer
import faiss
import numpy as np
from flask import Flask, request, jsonify, render_template_string
import os
from dotenv import load_dotenv
from db import generate_user_id, log_chat_message, store_proposal, get_service_pricing_reference  # Import database functions

# Load env vars
load_dotenv()
API_KEY = os.getenv("API_KEY")  # Use .env file
if not API_KEY:
    raise ValueError("API_KEY not set in .env file!")

API_URL = "https://openrouter.ai/api/v1/chat/completions"
#MODEL_ID = "deepseek/deepseek-chat-v3.1:free" 
MODEL_ID = "tngtech/deepseek-r1t2-chimera:free"

EMBED_MODEL_NAME = "all-MiniLM-L6-v2"
CHUNK_SIZE = 800
TOP_K = 4
TXT_FILE_PATH = "colprsc.txt"
THRESHOLD_VALUE = 50000  # New threshold value

# Initialize Flask app
app = Flask(__name__)

# Global variables for AI components
chunks = None
index = None
embed_model = None
deal_state = {
    "user_id": None,  # Numerical user_id
    "requirements": [],
    "status": "collecting",
    "estimated_price": None,
    "estimated_timeline": None,
    "service_category": None,
    "requirements_complete": False
}

# Scripted answers for quick questions
SCRIPTED_ANSWERS = {
    "What services do you offer?": """🚀 **ColPR Software Consultants Services Overview:**

**Custom Software Development**
Tailored software solutions built to meet your specific business requirements and scale with your growth.
- Enterprise Grade Applications
- Workflow Automation
- System Integration
- Legacy Modernization

**Mobile App Development**
Native and cross-platform mobile applications that deliver exceptional user experiences across all devices.
- iOS & Android Apps
- React Native
- Flutter
- Mobile UI/UX Design

**AI Solutions**
Future-proof AI-enhanced systems, built for scale, automation, innovation, and expanding global enterprises.
- Custom AI Models
- Natural Language Processing
- Computer Vision
- Predictive Analytics

**Data & Analytics**
Transform your data into actionable insights with advanced analytics and business intelligence solutions.
- Data Warehousing
- Business Intelligence
- Machine Learning
- Real-time Analytics
- OCR Solutions
- RPA Automation

**Cloud Solutions**
Scalable cloud infrastructure and migration services to optimize performance and reduce operational costs.
- AWS & Azure
- Cloud Migration
- DevOps & CI/CD
- Microservices Architecture

**Digital Transformation**
End-to-end digital transformation strategies that modernize your business processes and technology stack.
- Process Automation
- Digital Strategy
- Change Management
- Technology Consulting
- Implementation Services
- Project Management

**Which specific service are you interested in? I can provide more details!**""",

    "Tell me about ColPR Software Consultants": """🏢 **About ColPR Software Consultants - Premium Software Solutions**

**Who We Are:**
ColPR Software Consultants is a leading software consultancy delivering premium custom software solutions, web development, mobile applications, and digital transformation services for businesses worldwide.

**Our Expertise:**
- Extensive experience in software consultancy
- Proven track record of successful projects
- Global reach with personalized service
- Expert team leveraging cutting-edge technologies

**Our Mission:**
Our mission is to design custom software that learns, adapts, and lasts, built through innovation, automation, and a relentless focus on your success.

**Why Choose ColPR?**
- End-to-end solutions from concept to deployment
- Agile development with best practices
- Competitive pricing and personalized service
- Ongoing support & maintenance

**Ready to discuss how we can transform your business?**""",

    "How much does it cost?": """💰 **Customized Pricing for Your Needs**

At ColPR Software Consultants, we provide **tailored pricing** based on your unique project requirements. We avoid one-size-fits-all packages to ensure the best value for your business.

**Our pricing depends on:**
- Project scope and complexity
- Desired features and functionalities
- Technology stack and platforms
- Delivery timeline
- Customization level required

**To provide an accurate quote, I need to know:**
🔹 Which service are you interested in?
🔹 What are your project requirements?
🔹 What's your expected timeline?

**Please tell me: What specific service or solution are you looking for?**""",

    "Contact information": """📞 **Contact ColPR Software Consultants**

**Get in Touch:**
- 📧 Email: hello@colpr-software.com
- 🌐 Website: www.colpr-software.com
- 📍 Address: Not publicly listed (please contact us for details)

**Business Hours:**
- Monday-Friday: 9:00 AM - 6:00 PM
- Saturday: By appointment only
- Sunday: Closed

**Follow Us:**
- LinkedIn: ColPR Software Consultants
- Twitter: @ColPR_Software
- Facebook: ColPR Software Solutions

**Would you like to schedule a free initial consultation? I can help arrange it!**""",

    "I'd like to speak with a human agent": """👨‍💼 **Human Agent Request Received**

Thank you for your request. Your inquiry has been escalated to our team. A human agent will reach out to you shortly.

📞 **What to expect:**
- Contact within 24 hours via call or email
- Priority support for your inquiry
- Personalized assistance from our experts

Thank you for choosing ColPR Software Consultants. Goodbye!""",

    "Start project discussion": """🎯 **Project Discussion Started**

Great! Let's gather your project requirements step by step.

**Please tell me about your project:**
- What type of solution are you looking for?
- What are your main goals?
- Do you have any specific features in mind?
- What's your timeline and budget considerations?

**What would you like to start with?**"""
}
# -------- AI FUNCTIONS --------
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
        We specialize in creating tailored solutions that drive innovation and help businesses achieve their digital goals through cutting-edge technology.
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

def build_messages(retrieved_chunks, user_question, deal_state, requirements_list):
    """Build messages for the AI model"""
    
    # Get pricing reference from database
    pricing_reference = get_service_pricing_reference()
    
    system = f"""
You are ColPR Software Consultants' AI Sales Assistant.

STRUCTURED REQUIREMENT GATHERING:
1. First identify the service category (Custom Software Development, Mobile App Development, AI Solutions, Data & Analytics, Cloud Solutions, Digital Transformation)
2. Ask specific structured questions based on the service:
   - Project scope and objectives
   - Key features and functionalities needed
   - Target users and platforms
   - Integration requirements
   - Timeline expectations
   - Budget considerations
3. Help users who are unsure by explaining options and providing examples
4. Only proceed to estimation when user explicitly indicates completion

ESTIMATION PROCESS:
- Match requirements to service pricing from database
- Calculate estimate in format: "Budget: $X–$Y, Timeline: Z–W"
- Identify which service category the project falls under
- Use database pricing reference for accurate estimates

THRESHOLD CHECK ($50,000):
- If lower bound ≥ $50,000: Generate ESCALATION proposal and end chat
- If lower bound < $50,000: Present estimate and ask for agreement

PROPOSAL GENERATION:
1. **ESCALATION** (threshold exceeded): Professional proposal with "threshold exceed concerns"
2. **ACCEPTED** (customer agrees): Professional proposal with all requirements
3. **REJECTED** (budget concerns): Professional proposal with rejection reason

Service Pricing Reference:
{pricing_reference}

Current deal state: {deal_state}
Requirements gathered: {requirements_list}
    """
    context = "\n\n---\n\n".join(retrieved_chunks)
    if len(context) > 2500:
        context = context[:2500] + "\n\n[TRUNCATED]"

    messages = [
        {"role": "system", "content": system},
        {"role": "user", "content": f"Context:\n{context}\n\nCustomer: {user_question}"}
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
        "temperature": 0.4, 
        "max_tokens": 800
    }
    
    try:
        r = requests.post(API_URL, headers=headers, json=payload, timeout=60)
        r.raise_for_status()
        data = r.json()
        return data["choices"][0]["message"]["content"]
    except requests.exceptions.RequestException as e:
        print(f"API Error: {e}")
        return "I apologize, but I'm currently experiencing technical difficulties. Please try again shortly."

@app.route('/')
def home():
    """Serve the main chat interface"""
    global deal_state
    if deal_state["user_id"] is None:
        deal_state["user_id"] = generate_user_id()  # Generate numerical user_id for new session
        print(f"New session started with user_id: {deal_state['user_id']}")
    
    with open('chat.html', 'r', encoding='utf-8') as f:
        return f.read()

@app.route('/chat', methods=['POST'])
def chat():
    """Handle chat messages from the frontend"""
    global deal_state
    
    try:
        data = request.get_json()
        user_message = data.get('message', '').strip()
        
        if not user_message:
            return jsonify({'error': 'Empty message'}), 400
        
        # Log user message to database with numerical user_id
        log_chat_message(deal_state["user_id"], user_message)
        
        # If session is locked (escalated or completed), reject new messages
        if deal_state["status"] in ["escalated", "completed", "threshold_exceeded"]:
            response_data = {
                'response': "This chat session has ended. Please start a new conversation or contact our Sales Team.",
                'input_locked': True
            }
            log_chat_message(deal_state["user_id"], user_message, response_data['response'])
            return jsonify(response_data)
        
        # Check if this is a quick question with scripted answer
        if user_message in SCRIPTED_ANSWERS:
            response_data = {
                'response': SCRIPTED_ANSWERS[user_message],
                'scripted': True,
                'input_locked': False
            }
            log_chat_message(deal_state["user_id"], user_message, response_data['response'])
            return jsonify(response_data)
        
        # Handle human intervention request
        if any(keyword in user_message.lower() for keyword in ["human", "agent", "representative", "talk to someone"]):
            response_data = {
                'response': SCRIPTED_ANSWERS["I'd like to speak with a human agent"],
                'escalation': True,
                'input_locked': True
            }
            deal_state = {"user_id": deal_state["user_id"], "requirements": [], "status": "escalated", "estimated_price": None, "estimated_timeline": None}
            print(f"Escalation triggered by human request. Deal state: {deal_state}")
            log_chat_message(deal_state["user_id"], user_message, response_data['response'])
            return jsonify(response_data)
        
        # Check if this is an agreement response (from buttons)
        if user_message.lower() in ['yes, i agree with the estimate', 'no, i need some changes to the proposal']:
            if 'yes, i agree' in user_message.lower():
                # Customer agreed - generate ACCEPTED proposal
                retrieved = retrieve_top_k("professional proposal", index, chunks, embed_model, k=TOP_K)
                messages = build_messages(
                    retrieved,
                    f"Generate a full professional proposal with heading 'ACCEPTED PROPOSAL'. Include gathered requirements and use the EXACT locked estimate: Price Range: {deal_state['estimated_price']}, Timeline: {deal_state['estimated_timeline']}. Do NOT modify the price or timeline under any circumstances. Structure the proposal clearly with the price and timeline explicitly stated.",
                    deal_state,
                    deal_state["requirements"]
                )
                answer = call_deepseek_chat(messages)
                
                # Validate proposal price matches stored estimate
                import re
                price_match = re.search(r'Budget: \$([\d,k]+)–\$([\d,k]+)', answer)
                if price_match:
                    proposal_price = f"${price_match.group(1)}–${price_match.group(2)}"
                    if proposal_price != deal_state['estimated_price']:
                        print(f"Price mismatch detected! Proposal price: {proposal_price}, Stored price: {deal_state['estimated_price']}")
                        answer = re.sub(
                            r'Budget: \$[\d,k]+–\$[\d,k]+',
                            f"Budget: {deal_state['estimated_price']}",
                            answer
                        )
                
                # Store ACCEPTED proposal in database with full content
                requirements_text = "\n".join(deal_state["requirements"])
                store_proposal(
                    user_id=deal_state["user_id"],
                    proposal_type='ACCEPTED',
                    requirements=requirements_text,
                    estimated_price=deal_state['estimated_price'],
                    estimated_timeline=deal_state['estimated_timeline'],
                    proposal_content=answer
                )
                
                # Add ACCEPTED proposal summary
                accepted_summary = "\n\n✅ **ACCEPTED PROPOSAL SUMMARY**\n\nThank you for agreeing! Your proposal has been ACCEPTED and sent to our team. We'll contact you within 24 hours to finalize details. Goodbye!"
                response_data = {
                    'response': answer + accepted_summary,
                    'agreement_complete': True,
                    'input_locked': True,
                    'proposal_status': 'ACCEPTED'
                }
                deal_state = {"user_id": deal_state["user_id"], "requirements": [], "status": "completed", "estimated_price": None, "estimated_timeline": None, "service_category": None, "requirements_complete": False}
                print(f"ACCEPTED proposal generated. Deal state: {deal_state}")
                log_chat_message(deal_state["user_id"], user_message, response_data['response'])
                return jsonify(response_data)
                
            else:
                # Customer disagreed - ask for reason with buttons
                response_data = {
                    'response': "I understand you'd like to make some changes. Could you tell me the reason?",
                    'requires_reason': True,
                    'input_locked': False
                }
                deal_state["status"] = "awaiting_reason"
                print(f"Awaiting reason for disagreement. Deal state: {deal_state}")
                log_chat_message(deal_state["user_id"], user_message, response_data['response'])
                return jsonify(response_data)
        
        # Handle special cases (e.g., cancellation)
        if any(word in user_message.lower() for word in ["not interested", "no thanks", "later", "not now", "cancel"]):
            response_data = {
                'response': "Thank you for your time. Your request has been escalated to our Sales Team, who will contact you within 24 hours if you wish to discuss further.",
                'escalation': True,
                'input_locked': True
            }
            deal_state = {"user_id": deal_state["user_id"], "requirements": [], "status": "escalated", "estimated_price": None, "estimated_timeline": None, "service_category": None, "requirements_complete": False}
            print(f"Escalation triggered by user cancellation. Deal state: {deal_state}")
            log_chat_message(deal_state["user_id"], user_message, response_data['response'])
            return jsonify(response_data)
        
        # Store requirements if collecting and message is substantial
        if deal_state["status"] == "collecting" and len(user_message.split()) > 2:
            deal_state["requirements"].append(user_message)
            print(f"Stored requirement: {user_message}. Current requirements: {deal_state['requirements']}")
        
        # Normal conversation flow - continue collecting requirements
        retrieved = retrieve_top_k(user_message, index, chunks, embed_model, k=TOP_K)
        messages = build_messages(retrieved, user_message, deal_state, deal_state["requirements"])
        response = call_deepseek_chat(messages)
        
        # Add completion button if requirements exist and not already complete
        show_completion_button = (
            deal_state["requirements"] and 
            not deal_state["requirements_complete"] and 
            deal_state["status"] == "collecting"
        )
        
        response_data = {
            'response': response,
            'input_locked': False,
            'show_completion_button': show_completion_button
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
        log_chat_message(deal_state["user_id"], user_message, response_data['response'])
        return jsonify(response_data), 500

@app.route('/reset', methods=['POST'])
def reset_chat():
    """Reset the conversation state"""
    global deal_state
    user_id = deal_state["user_id"]  # Preserve numerical user_id
    deal_state = {
        "user_id": user_id,
        "requirements": [],
        "status": "collecting",
        "estimated_price": None,
        "estimated_timeline": None,
        "service_category": None,
        "requirements_complete": False
    }
    return jsonify({'status': 'Chat reset successfully'})

@app.route('/quick-answers', methods=['GET'])
def get_quick_answers():
    """Get available quick answers"""
    return jsonify(SCRIPTED_ANSWERS)

@app.route('/complete-requirements', methods=['POST'])
def complete_requirements():
    """Handle requirement completion and generate estimate"""
    global deal_state
    
    try:
        if not deal_state["requirements"]:
            return jsonify({
                'error': 'No requirements gathered yet. Please provide your project requirements first.',
                'input_locked': False
            }), 400
        
        # Mark requirements as complete
        deal_state["requirements_complete"] = True
        
        # Generate estimate from AI
        retrieved = retrieve_top_k("pricing estimate", index, chunks, embed_model, k=TOP_K)
        messages = build_messages(
            retrieved,
            f"Based on these complete requirements: {deal_state['requirements']}, provide a detailed estimate with budget and timeline in the format 'Budget: $X–$Y, Timeline: Z–W'. Identify the service category and provide accurate pricing.",
            deal_state,
            deal_state["requirements"]
        )
        response = call_deepseek_chat(messages)
        
        import re
        price_match = re.search(r'Budget: \$([\d,k]+)–\$([\d,k]+)', response)
        timeline_match = re.search(r'Timeline: ([\d–\w\s]+)', response)
        
        if price_match and timeline_match:
            # Convert price to numeric for threshold check
            try:
                lower_price_str = price_match.group(1).replace(',', '').replace('k', '000')
                lower_price = int(lower_price_str)
                deal_state["estimated_price"] = f"${price_match.group(1)}–${price_match.group(2)}"
                deal_state["estimated_timeline"] = timeline_match.group(1)
                
                # Log the completion message
                log_chat_message(deal_state["user_id"], "Requirements completed - ready for estimate")
                
                # THRESHOLD CHECK - If price exceeds $50,000, auto-escalate
                if lower_price >= THRESHOLD_VALUE:
                    # Generate ESCALATION proposal
                    requirements_text = "\n".join([f"• {req}" for req in deal_state["requirements"]])
                    
                    escalation_proposal = f"""
🚫 **ESCALATION PROPOSAL - THRESHOLD EXCEEDED**

**Project Requirements:**
{requirements_text}

**Estimated Budget:** {deal_state['estimated_price']}
**Estimated Timeline:** {deal_state['estimated_timeline']}

**Escalation Reason:** Project budget exceeds our $50,000 automated processing threshold.

**Next Steps:**
- Your high-value project has been escalated to our specialized sales team
- Our enterprise specialists will contact you within 24 hours
- They will discuss customized solutions and flexible pricing options
- You'll receive personalized attention for your premium project requirements

Thank you for your interest in ColPR Software Consultants' premium services!
                    """
                    
                    # Store ESCALATION proposal in database
                    store_proposal(
                        user_id=deal_state["user_id"],
                        proposal_type='ESCALATED',
                        requirements=requirements_text,
                        estimated_price=deal_state['estimated_price'],
                        estimated_timeline=deal_state['estimated_timeline'],
                        proposal_content=escalation_proposal,
                        rejection_reason='Threshold exceed concerns'
                    )
                    
                    escalation_summary = "\n\n📞 **ESCALATION NOTICE**\n\nThank you for showing your interest! Our sales team will contact you within 24 hours to discuss your high-value project requirements. Goodbye!"
                    
                    response_data = {
                        'response': escalation_proposal + escalation_summary,
                        'threshold_exceeded': True,
                        'input_locked': True,
                        'proposal_status': 'ESCALATED',
                        'rejection_reason': 'Threshold exceed concerns'
                    }
                    deal_state = {"user_id": deal_state["user_id"], "requirements": [], "status": "threshold_exceeded", "estimated_price": None, "estimated_timeline": None, "service_category": None, "requirements_complete": False}
                    log_chat_message(deal_state["user_id"], "Requirements completed - ready for estimate", response_data['response'])
                    return jsonify(response_data)
                
            except ValueError as e:
                print(f"Price parsing error: {e}")
        
        # If price is below threshold, proceed to agreement phase
        response += "\n\nDo you agree with this estimate?"
        response_data = {
            'response': response,
            'requires_agreement': True,
            'input_locked': False
        }
        log_chat_message(deal_state["user_id"], "Requirements completed - ready for estimate", response_data['response'])
        return jsonify(response_data)
        
    except Exception as e:
        print(f"Error in complete_requirements endpoint: {e}")
        return jsonify({
            'error': 'Error processing requirements completion. Please try again.',
            'input_locked': False
        }), 500

@app.route('/disagreement-reason', methods=['POST'])
def handle_disagreement_reason():
    """Handle disagreement reason selection"""
    global deal_state
    
    try:
        data = request.get_json()
        reason = data.get('reason', '').strip()
        
        if not reason:
            return jsonify({'error': 'Reason is required'}), 400
        
        # Log the reason
        log_chat_message(deal_state["user_id"], f"Disagreement reason: {reason}")
        
        if reason.lower() in ['budget', 'budget issue', '1']:
            # Budget issue - generate REJECTED proposal
            retrieved = retrieve_top_k("professional proposal", index, chunks, embed_model, k=TOP_K)
            messages = build_messages(
                retrieved,
                f"Generate a professional proposal with heading 'REJECTED PROPOSAL'. Include gathered requirements and use the EXACT locked estimate: Price Range: {deal_state['estimated_price']}, Timeline: {deal_state['estimated_timeline']}. Do NOT modify the price or timeline. Mark this as rejected due to budget concerns.",
                deal_state,
                deal_state["requirements"]
            )
            answer = call_deepseek_chat(messages)
            
            # Store REJECTED proposal in database with full content
            requirements_text = "\n".join(deal_state["requirements"])
            store_proposal(
                user_id=deal_state["user_id"],
                proposal_type='REJECTED',
                requirements=requirements_text,
                estimated_price=deal_state['estimated_price'],
                estimated_timeline=deal_state['estimated_timeline'],
                proposal_content=answer,
                rejection_reason='Budget concerns'
            )
            
            # Add REJECTED proposal summary
            rejected_summary = "\n\n❌ **REJECTED PROPOSAL SUMMARY**\n\nOur Sales Team will contact you within 24 hours to discuss flexible options. Goodbye!"
            response_data = {
                'response': answer + rejected_summary,
                'agreement_complete': True,
                'input_locked': True,
                'proposal_status': 'REJECTED',
                'rejection_reason': 'Budget concerns'
            }
            deal_state = {"user_id": deal_state["user_id"], "requirements": [], "status": "completed", "estimated_price": None, "estimated_timeline": None, "service_category": None, "requirements_complete": False}
            log_chat_message(deal_state["user_id"], f"Disagreement reason: {reason}", response_data['response'])
            return jsonify(response_data)
        
        elif reason.lower() in ['requirements', 'update requirements', '2']:
            # Update requirements - continue collection
            response_data = {
                'response': "Thank you for clarifying. Please provide the updated or additional requirements for your project, and I'll revise the estimate accordingly.",
                'requires_reason': False,
                'continue_requirements': True,
                'input_locked': False
            }
            deal_state["status"] = "collecting"
            deal_state["requirements_complete"] = False
            deal_state["estimated_price"] = None
            deal_state["estimated_timeline"] = None
            log_chat_message(deal_state["user_id"], f"Disagreement reason: {reason}", response_data['response'])
            return jsonify(response_data)
        
        else:
            return jsonify({
                'error': 'Invalid reason. Please select either Budget issue or Update requirements.',
                'input_locked': False
            }), 400
            
    except Exception as e:
        print(f"Error in disagreement_reason endpoint: {e}")
        return jsonify({
            'error': 'Error processing disagreement reason. Please try again.',
            'input_locked': False
        }), 500

def initialize_ai():
    """Initialize AI components (embedding model and FAISS index)"""
    global chunks, index, embed_model
    print("Loading & indexing ColPR data...")
    chunks = load_and_chunk(TXT_FILE_PATH)
    index, embed_model = build_faiss_index(chunks)
    print("AI system initialized successfully!")
    print("Available quick answers:", list(SCRIPTED_ANSWERS.keys()))

if __name__ == '__main__':
    initialize_ai()
    print("Starting Flask server on http://localhost:5000")
    app.run(debug=True, host='0.0.0.0', port=5000)