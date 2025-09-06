# AI-Powered Communication Assistant - Complete Implementation
# File: main.py

import pandas as pd
import sqlite3
import re
from datetime import datetime, timedelta
from dataclasses import dataclass, asdict
from typing import List, Dict, Optional
import json
from collections import Counter
import openai  # You'll need to install: pip install openai
from textblob import TextBlob  # For sentiment analysis: pip install textblob

@dataclass
class EmailData:
    sender: str
    subject: str
    body: str
    received_date: str
    sentiment: str = "neutral"
    priority: str = "normal" 
    urgency_score: int = 0
    extracted_info: Dict = None
    ai_response: str = ""
    status: str = "pending"

class AIEmailAssistant:
    def __init__(self, openai_api_key: str = None):
        self.openai_api_key = openai_api_key
        if openai_api_key:
            openai.api_key = openai_api_key
        
        # Keywords for filtering and prioritization
        self.support_keywords = ["support", "query", "request", "help", "issue", "problem"]
        self.urgent_keywords = {
            "critical": 5, "urgent": 4, "immediate": 4, "emergency": 5,
            "asap": 3, "cannot access": 4, "blocked": 3, "down": 4,
            "error": 2, "billing": 3, "refund": 2
        }
        
        # Initialize database
        self.init_database()
        
        # Sample dataset
        self.sample_data = [
            ("diana@client.co", "General query about subscription", "Hi team, I am unable to log into my account since yesterday. Could you please help me resolve this issue?", "25-08-2025 00:58"),
            ("eve@startup.io", "Immediate support needed for billing error", "Hello, I wanted to understand the pricing tiers better. Could you share a detailed breakdown?", "20-08-2025 12:58"),
            ("alice@example.com", "Urgent request: system access blocked", "Hi team, I am unable to log into my account since yesterday. Could you please help me resolve this issue?", "21-08-2025 21:58"),
            ("eve@startup.io", "Question: integration with API", "Despite multiple attempts, I cannot reset my password. The reset link doesn't seem to work.", "20-08-2025 04:58"),
            ("alice@example.com", "Critical help needed for downtime", "Hi team, I am unable to log into my account since yesterday. Could you please help me resolve this issue?", "18-08-2025 08:58"),
            ("diana@client.co", "Help required with account verification", "There is a billing error where I was charged twice. This needs immediate correction.", "20-08-2025 19:58"),
            ("diana@client.co", "Support needed for login issue", "I am facing issues with verifying my account. The verification email never arrived. Can you assist?", "23-08-2025 06:58"),
            ("alice@example.com", "General query about subscription", "Our servers are down, and we need immediate support. This is highly critical.", "26-08-2025 02:58"),
            ("alice@example.com", "Help required with account verification", "Do you support integration with third-party APIs? Specifically, I'm looking for CRM integration options.", "21-08-2025 13:58"),
            ("charlie@partner.org", "Help required with account verification", "This is urgent — our system is completely inaccessible, and this is affecting our operations.", "18-08-2025 00:58"),
            ("diana@client.co", "Request for refund process clarification", "Could you clarify the steps involved in requesting a refund? I submitted one last week but have no update.", "22-08-2025 17:58"),
            ("bob@customer.com", "Urgent request: system access blocked", "Despite multiple attempts, I cannot reset my password. The reset link doesn't seem to work.", "19-08-2025 13:58")
        ]
    
    def init_database(self):
        """Initialize SQLite database"""
        self.conn = sqlite3.connect('email_assistant.db', check_same_thread=False)
        cursor = self.conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS emails (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                sender TEXT,
                subject TEXT,
                body TEXT,
                received_date TEXT,
                sentiment TEXT,
                priority TEXT,
                urgency_score INTEGER,
                extracted_info TEXT,
                ai_response TEXT,
                status TEXT,
                processed_date TEXT
            )
        ''')
        self.conn.commit()
    
    def filter_support_emails(self, emails: List[tuple]) -> List[EmailData]:
        """Filter emails containing support keywords"""
        filtered_emails = []
        
        for sender, subject, body, date in emails:
            # Check if email contains support keywords
            combined_text = (subject + " " + body).lower()
            if any(keyword in combined_text for keyword in self.support_keywords):
                email_data = EmailData(
                    sender=sender,
                    subject=subject,
                    body=body,
                    received_date=date,
                    extracted_info={}
                )
                filtered_emails.append(email_data)
        
        return filtered_emails
    
    def analyze_sentiment(self, text: str) -> str:
        """Analyze sentiment using TextBlob"""
        try:
            blob = TextBlob(text)
            polarity = blob.sentiment.polarity
            
            if polarity > 0.1:
                return "positive"
            elif polarity < -0.1:
                return "negative"
            else:
                return "neutral"
        except:
            return "neutral"
    
    def calculate_priority(self, email_data: EmailData) -> tuple:
        """Calculate priority and urgency score"""
        combined_text = (email_data.subject + " " + email_data.body).lower()
        urgency_score = 0
        
        # Calculate urgency score based on keywords
        for keyword, score in self.urgent_keywords.items():
            if keyword in combined_text:
                urgency_score += score
        
        # Determine priority
        if urgency_score >= 4:
            priority = "urgent"
        elif urgency_score >= 2:
            priority = "high"
        else:
            priority = "normal"
        
        return priority, urgency_score
    
    def extract_information(self, email_data: EmailData) -> Dict:
        """Extract key information from email"""
        extracted = {
            "contact_details": [],
            "keywords": [],
            "issue_type": "",
            "sentiment_indicators": []
        }
        
        # Extract email addresses and phone numbers
        email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        phone_pattern = r'\b\d{3}[-.]?\d{3}[-.]?\d{4}\b'
        
        text = email_data.body
        extracted["contact_details"].extend(re.findall(email_pattern, text))
        extracted["contact_details"].extend(re.findall(phone_pattern, text))
        
        # Identify issue type
        if any(word in text.lower() for word in ["login", "log in", "account", "password"]):
            extracted["issue_type"] = "account_access"
        elif any(word in text.lower() for word in ["billing", "payment", "charge", "refund"]):
            extracted["issue_type"] = "billing"
        elif any(word in text.lower() for word in ["server", "down", "downtime", "outage"]):
            extracted["issue_type"] = "technical"
        elif any(word in text.lower() for word in ["integration", "api", "connect"]):
            extracted["issue_type"] = "integration"
        else:
            extracted["issue_type"] = "general"
        
        # Extract sentiment indicators
        positive_words = ["thank", "great", "good", "appreciate", "excellent"]
        negative_words = ["issue", "problem", "error", "cannot", "unable", "frustrat", "urgent"]
        
        for word in positive_words:
            if word in text.lower():
                extracted["sentiment_indicators"].append(f"positive: {word}")
        
        for word in negative_words:
            if word in text.lower():
                extracted["sentiment_indicators"].append(f"negative: {word}")
        
        return extracted
    
    def generate_ai_response(self, email_data: EmailData) -> str:
        """Generate AI response using OpenAI or rule-based approach"""
        if self.openai_api_key:
            return self._generate_openai_response(email_data)
        else:
            return self._generate_rule_based_response(email_data)
    
    def _generate_openai_response(self, email_data: EmailData) -> str:
        """Generate response using OpenAI API"""
        try:
            # Create context-aware prompt
            prompt = f"""
            You are a professional customer support agent. Generate a helpful, empathetic response to this email:
            
            From: {email_data.sender}
            Subject: {email_data.subject}
            Message: {email_data.body}
            
            Issue Type: {email_data.extracted_info.get('issue_type', 'general')}
            Sentiment: {email_data.sentiment}
            Priority: {email_data.priority}
            
            Guidelines:
            - Be professional and friendly
            - Acknowledge their concern empathetically
            - Provide helpful next steps
            - If urgent, show urgency in response
            - Keep response concise but complete
            """
            
            response = openai.ChatCompletion.create(
                model="gpt-3.5-turbo",
                messages=[{"role": "user", "content": prompt}],
                max_tokens=200,
                temperature=0.7
            )
            
            return response.choices[0].message.content.strip()
        except Exception as e:
            return self._generate_rule_based_response(email_data)
    
    def _generate_rule_based_response(self, email_data: EmailData) -> str:
        """Generate response using rule-based approach"""
        issue_type = email_data.extracted_info.get('issue_type', 'general')
        sentiment = email_data.sentiment
        priority = email_data.priority
        
        # Greeting based on sentiment and priority
        if priority == "urgent":
            greeting = f"Dear {email_data.sender.split('@')[0].title()},\n\nThank you for contacting us. I understand this is urgent and we'll prioritize your request."
        elif sentiment == "negative":
            greeting = f"Dear {email_data.sender.split('@')[0].title()},\n\nThank you for reaching out. I apologize for any inconvenience you're experiencing."
        else:
            greeting = f"Dear {email_data.sender.split('@')[0].title()},\n\nThank you for contacting our support team."
        
        # Issue-specific response
        if issue_type == "account_access":
            solution = "I'll help you resolve the login issue. Please try the following steps:\n1. Clear your browser cache and cookies\n2. Use the 'Forgot Password' option\n3. Check your email for the reset link\n\nIf the issue persists, I'll escalate this to our technical team."
        
        elif issue_type == "billing":
            solution = "I'll review your billing concern immediately. Our billing specialist will investigate the charge and provide a detailed explanation within 24 hours. If there's an error, we'll process a refund promptly."
        
        elif issue_type == "technical":
            solution = "I understand how critical this technical issue is for your operations. Our technical team has been notified and will investigate immediately. We'll provide updates every 2 hours until resolved."
        
        elif issue_type == "integration":
            solution = "Thank you for your interest in our API integration capabilities. I'll connect you with our technical integration specialist who can provide detailed information about CRM integrations and available options."
        
        else:
            solution = "I've received your inquiry and will ensure you get the assistance you need. Let me connect you with the appropriate specialist who can provide detailed guidance."
        
        # Closing
        closing = "\n\nPlease don't hesitate to reach out if you have any questions. We're here to help!\n\nBest regards,\nCustomer Support Team"
        
        return greeting + "\n\n" + solution + closing
    
    def process_emails(self, use_sample_data: bool = True):
        """Main processing function"""
        if use_sample_data:
            emails = self.sample_data
        else:
            # Here you would integrate with actual email APIs
            emails = []
        
        # Filter support emails
        filtered_emails = self.filter_support_emails(emails)
        
        # Process each email
        processed_emails = []
        for email_data in filtered_emails:
            # Analyze sentiment
            email_data.sentiment = self.analyze_sentiment(email_data.body)
            
            # Calculate priority
            email_data.priority, email_data.urgency_score = self.calculate_priority(email_data)
            
            # Extract information
            email_data.extracted_info = self.extract_information(email_data)
            
            # Generate AI response
            email_data.ai_response = self.generate_ai_response(email_data)
            
            # Save to database
            self._save_to_database(email_data)
            
            processed_emails.append(email_data)
        
        # Sort by urgency score (urgent emails first)
        processed_emails.sort(key=lambda x: x.urgency_score, reverse=True)
        
        return processed_emails
    
    def _save_to_database(self, email_data: EmailData):
        """Save email data to database"""
        cursor = self.conn.cursor()
        cursor.execute('''
            INSERT INTO emails (sender, subject, body, received_date, sentiment, priority, 
                              urgency_score, extracted_info, ai_response, status, processed_date)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            email_data.sender, email_data.subject, email_data.body, email_data.received_date,
            email_data.sentiment, email_data.priority, email_data.urgency_score,
            json.dumps(email_data.extracted_info), email_data.ai_response, email_data.status,
            datetime.now().isoformat()
        ))
        self.conn.commit()
    
    def get_analytics(self) -> Dict:
        """Generate analytics for dashboard"""
        cursor = self.conn.cursor()
        
        # Total emails in last 24 hours
        yesterday = datetime.now() - timedelta(days=1)
        cursor.execute("SELECT COUNT(*) FROM emails WHERE processed_date >= ?", (yesterday.isoformat(),))
        total_24h = cursor.fetchone()[0]
        
        # Sentiment distribution
        cursor.execute("SELECT sentiment, COUNT(*) FROM emails GROUP BY sentiment")
        sentiment_data = dict(cursor.fetchall())
        
        # Priority distribution
        cursor.execute("SELECT priority, COUNT(*) FROM emails GROUP BY priority")
        priority_data = dict(cursor.fetchall())
        
        # Status distribution
        cursor.execute("SELECT status, COUNT(*) FROM emails GROUP BY status")
        status_data = dict(cursor.fetchall())
        
        return {
            "total_emails_24h": total_24h,
            "sentiment_distribution": sentiment_data,
            "priority_distribution": priority_data,
            "status_distribution": status_data,
            "emails_resolved": status_data.get("resolved", 0),
            "emails_pending": status_data.get("pending", 0)
        }
    
    def get_all_emails(self) -> List[Dict]:
        """Get all processed emails for dashboard"""
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT * FROM emails ORDER BY urgency_score DESC, processed_date DESC
        ''')
        
        columns = ["id", "sender", "subject", "body", "received_date", "sentiment", 
                  "priority", "urgency_score", "extracted_info", "ai_response", "status", "processed_date"]
        
        emails = []
        for row in cursor.fetchall():
            email_dict = dict(zip(columns, row))
            email_dict["extracted_info"] = json.loads(email_dict["extracted_info"])
            emails.append(email_dict)
        
        return emails

# Demo usage
if __name__ == "__main__":
    # Initialize assistant (without OpenAI key for demo)
    assistant = AIEmailAssistant()
    
    # Process emails
    print("Processing emails...")
    processed_emails = assistant.process_emails(use_sample_data=True)
    
    print(f"\n📧 Processed {len(processed_emails)} emails")
    print("=" * 50)
    
    # Display results
    for i, email in enumerate(processed_emails[:3]):  # Show top 3
        print(f"\n📨 Email #{i+1}")
        print(f"From: {email.sender}")
        print(f"Subject: {email.subject}")
        print(f"Priority: {email.priority.upper()} (Score: {email.urgency_score})")
        print(f"Sentiment: {email.sentiment}")
        print(f"Issue Type: {email.extracted_info.get('issue_type', 'N/A')}")
        print(f"AI Response Preview: {email.ai_response[:100]}...")
        print("-" * 30)
    
    # Show analytics
    analytics = assistant.get_analytics()
    print(f"\n📊 Analytics:")
    print(f"Total emails processed: {len(processed_emails)}")
    print(f"Priority breakdown: {analytics['priority_distribution']}")
    print(f"Sentiment breakdown: {analytics['sentiment_distribution']}")