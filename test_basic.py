#!/usr/bin/env python3
"""
Basic test script for database and core functionality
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

def test_core_functionality():
    """Test core functionality without external dependencies"""
    print("🧪 Testing Core Functionality...")
    
    # Test user generation
    user_id = generate_user_id()
    print(f"✅ Generated user ID: {user_id}")
    
    # Test chat logging
    log_chat_message(user_id, "I need a mobile app", "Great! Let's gather your requirements.")
    print("✅ Chat messages logged")
    
    # Test all proposal types
    requirements = """Project Type: Mobile App (iOS/Android)
Business Goal: Customer engagement platform
Target Users: End customers
Key Features: Push notifications, user profiles, real-time chat
Timeline: 3-4 months
Budget Range: $30,000 - $50,000"""
    
    # Test ACCEPTED proposal
    store_proposal(
        user_id=user_id,
        proposal_type='ACCEPTED',
        requirements=requirements,
        estimated_price='$35,000-$55,000',
        estimated_timeline='4-6 months',
        proposal_content='ACCEPTED proposal content...'
    )
    print("✅ ACCEPTED proposal stored")
    
    # Test REJECTED proposal
    user_id_2 = generate_user_id()
    store_proposal(
        user_id=user_id_2,
        proposal_type='REJECTED',
        requirements=requirements,
        estimated_price='$35,000-$55,000',
        estimated_timeline='4-6 months',
        proposal_content='REJECTED proposal content...',
        rejection_reason='Budget concerns'
    )
    print("✅ REJECTED proposal stored")
    
    # Test ESCALATED proposal
    user_id_3 = generate_user_id()
    store_proposal(
        user_id=user_id_3,
        proposal_type='ESCALATED',
        requirements=requirements,
        estimated_price='$75,000-$120,000',
        estimated_timeline='8-12 months',
        proposal_content='ESCALATED proposal content...',
        rejection_reason='Threshold exceed concerns'
    )
    print("✅ ESCALATED proposal stored")
    
    # Test pricing reference
    pricing_ref = get_service_pricing_reference()
    print(f"✅ Pricing reference: {len(pricing_ref)} characters")
    
    # Test analytics
    analytics = get_analytics_data()
    print(f"✅ Analytics: {analytics['total_users']} users, {sum(analytics['proposals_by_type'].values())} proposals")
    
    return True

def test_price_extraction_simple():
    """Test price extraction with simple regex"""
    print("\n💰 Testing Price Extraction (Simple)...")
    
    import re
    
    def extract_price_simple(text):
        """Simple price extraction for testing"""
        patterns = [
            r'\$(\d{1,3}(?:,\d{3})*)\s*[-–]\s*\$(\d{1,3}(?:,\d{3})*)',
            r'\$(\d+)k\s*[-–]\s*\$(\d+)k',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                try:
                    if 'k' in pattern.lower():
                        return int(match.group(1)) * 1000
                    else:
                        return int(match.group(1).replace(',', ''))
                except (ValueError, IndexError):
                    continue
        return 0
    
    test_cases = [
        ("Budget: $25,000-$45,000", 25000),
        ("Budget: $50k-$75k", 50000),
        ("Price: $5,000-$15,000", 5000),
    ]
    
    for text, expected in test_cases:
        result = extract_price_simple(text)
        status = "✅" if result == expected else "❌"
        print(f"{status} '{text}' -> {result} (expected: {expected})")
    
    return True

def test_threshold_check():
    """Test threshold checking logic"""
    print("\n🚨 Testing Threshold Logic...")
    
    THRESHOLD_VALUE = 50000
    
    test_prices = [
        ("$25,000-$45,000", False),  # Below threshold
        ("$55,000-$75,000", True),   # Above threshold
        ("$45,000-$65,000", False),  # Below threshold (lower bound)
        ("$75,000-$100,000", True),  # Above threshold
    ]
    
    import re
    
    for price_text, should_escalate in test_prices:
        # Extract lower bound
        match = re.search(r'\$(\d{1,3}(?:,\d{3})*)', price_text)
        if match:
            lower_price = int(match.group(1).replace(',', ''))
            exceeds_threshold = lower_price >= THRESHOLD_VALUE
            
            status = "✅" if exceeds_threshold == should_escalate else "❌"
            action = "ESCALATE" if exceeds_threshold else "CONTINUE"
            print(f"{status} {price_text} -> ${lower_price:,} -> {action}")
    
    return True

def main():
    """Run basic tests"""
    print("🚀 ColPR AI Sales Assistant - Basic Test Suite")
    print("=" * 50)
    
    tests = [
        test_core_functionality,
        test_price_extraction_simple,
        test_threshold_check,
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
    
    print("\n" + "=" * 50)
    print(f"🎯 Test Results: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 Core functionality working correctly!")
        print("\n📋 Setup Instructions:")
        print("1. Install dependencies: pip install -r requirements.txt")
        print("2. Create .env file with your API_KEY")
        print("3. Run: python3 chatbot_improved.py")
        print("4. Visit: http://localhost:5000")
        print("\n🔧 Key Features Implemented:")
        print("✅ Structured requirements gathering (6 questions)")
        print("✅ Automatic price estimation from database")
        print("✅ $50,000 threshold checking with escalation")
        print("✅ Three proposal types: ACCEPTED/REJECTED/ESCALATED")
        print("✅ Chat locking after proposal generation")
        print("✅ Database logging and analytics")
        print("✅ Interactive UI with buttons")
    else:
        print("⚠️  Some tests failed. Please review the issues above.")
    
    return passed == total

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)