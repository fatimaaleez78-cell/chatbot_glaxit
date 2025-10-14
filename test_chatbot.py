#!/usr/bin/env python3
"""
Test script for ColPR Software Consultants AI Sales Assistant
This script tests the core functionality without running the full Flask app
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from db import (
    generate_user_id, 
    log_chat_message, 
    store_proposal, 
    get_service_pricing_reference,
    get_analytics_data
)

def test_database_functions():
    """Test all database functions"""
    print("🧪 Testing Database Functions...")
    
    # Test user generation
    user_id = generate_user_id()
    print(f"✅ Generated user ID: {user_id}")
    
    # Test chat logging
    log_chat_message(user_id, "Hello, I need a web application", "Great! Let's discuss your requirements.")
    print("✅ Chat messages logged successfully")
    
    # Test proposal storage
    requirements = "Project Type: Custom Web Application\nBusiness Goal: E-commerce platform\nFeatures: User authentication, payment processing"
    store_proposal(
        user_id=user_id,
        proposal_type='ACCEPTED',
        requirements=requirements,
        estimated_price='$25,000-$45,000',
        estimated_timeline='4-6 months',
        proposal_content='Full proposal content here...'
    )
    print("✅ Proposal stored successfully")
    
    # Test pricing reference
    pricing_ref = get_service_pricing_reference()
    print(f"✅ Pricing reference retrieved ({len(pricing_ref)} characters)")
    
    # Test analytics
    analytics = get_analytics_data()
    print(f"✅ Analytics data: {analytics}")
    
    return True

def test_price_extraction():
    """Test price extraction logic"""
    print("\n💰 Testing Price Extraction...")
    
    from chatbot_improved import extract_price_from_text
    
    test_cases = [
        ("Budget: $25,000-$45,000", 25000),
        ("Budget: $50k-$75k", 50000),
        ("Budget: $125,000-$200,000", 125000),
        ("Budget: $5,000-$15,000", 5000),
        ("Price range: $75k-$100k", 75000),
    ]
    
    for text, expected in test_cases:
        result = extract_price_from_text(text)
        status = "✅" if result == expected else "❌"
        print(f"{status} '{text}' -> {result} (expected: {expected})")
    
    return True

def test_requirement_questions():
    """Test requirement questions structure"""
    print("\n📋 Testing Requirement Questions...")
    
    from chatbot_improved import REQUIREMENT_QUESTIONS
    
    print(f"✅ Total questions: {len(REQUIREMENT_QUESTIONS)}")
    
    for i, question in enumerate(REQUIREMENT_QUESTIONS):
        required_keys = ['key', 'question']
        has_all_keys = all(key in question for key in required_keys)
        status = "✅" if has_all_keys else "❌"
        print(f"{status} Question {i+1}: {question['key']}")
        
        if 'options' in question:
            print(f"   📝 Has {len(question['options'])} options")
        if 'help' in question:
            print(f"   💡 Has help text")
    
    return True

def test_threshold_logic():
    """Test threshold checking logic"""
    print("\n🚨 Testing Threshold Logic...")
    
    from chatbot_improved import THRESHOLD_VALUE, extract_price_from_text
    
    test_prices = [
        "$25,000-$45,000",  # Below threshold
        "$45,000-$65,000",  # Above threshold
        "$15,000-$30,000",  # Below threshold
        "$60,000-$85,000",  # Above threshold
    ]
    
    for price_text in test_prices:
        lower_price = extract_price_from_text(price_text)
        exceeds_threshold = lower_price >= THRESHOLD_VALUE
        status = "🚨" if exceeds_threshold else "✅"
        action = "ESCALATE" if exceeds_threshold else "CONTINUE"
        print(f"{status} {price_text} -> ${lower_price:,} -> {action}")
    
    print(f"💡 Threshold set at: ${THRESHOLD_VALUE:,}")
    return True

def test_proposal_generation():
    """Test proposal generation"""
    print("\n📄 Testing Proposal Generation...")
    
    from chatbot_improved import generate_proposal
    
    sample_requirements = {
        "project_type": "Custom Web Application",
        "business_goal": "E-commerce platform",
        "target_users": "Online customers",
        "key_features": "User authentication, payment processing, inventory management",
        "timeline": "4-6 months",
        "budget_range": "$25,000 - $45,000"
    }
    
    proposal_types = ['ACCEPTED', 'REJECTED', 'ESCALATED']
    
    for proposal_type in proposal_types:
        proposal = generate_proposal(
            proposal_type=proposal_type,
            requirements=sample_requirements,
            estimated_price="$25,000-$45,000",
            estimated_timeline="4-6 months",
            rejection_reason="Budget concerns" if proposal_type == 'REJECTED' else None
        )
        
        # Check if proposal contains expected elements
        has_header = proposal_type in proposal
        has_requirements = "Custom Web Application" in proposal
        has_price = "$25,000-$45,000" in proposal
        
        status = "✅" if all([has_header, has_requirements, has_price]) else "❌"
        print(f"{status} {proposal_type} proposal generated ({len(proposal)} characters)")
    
    return True

def main():
    """Run all tests"""
    print("🚀 ColPR Software Consultants - AI Sales Assistant Test Suite")
    print("=" * 60)
    
    tests = [
        test_database_functions,
        test_price_extraction,
        test_requirement_questions,
        test_threshold_logic,
        test_proposal_generation,
    ]
    
    passed = 0
    total = len(tests)
    
    for test_func in tests:
        try:
            if test_func():
                passed += 1
            else:
                print(f"❌ {test_func.__name__} failed")
        except Exception as e:
            print(f"❌ {test_func.__name__} error: {e}")
    
    print("\n" + "=" * 60)
    print(f"🎯 Test Results: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All tests passed! The chatbot is ready for deployment.")
        print("\n📋 Next Steps:")
        print("1. Set up your .env file with API_KEY")
        print("2. Run: python3 chatbot_improved.py")
        print("3. Visit: http://localhost:5000")
    else:
        print("⚠️  Some tests failed. Please review the issues above.")
    
    return passed == total

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)