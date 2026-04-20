# app/alerts.py - Email alert system (simplified)
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import streamlit as st
from datetime import datetime
import pandas as pd

class AlertSystem:
    def __init__(self):
        self.smtp_server = st.secrets.get("SMTP_HOST", "")
        self.smtp_port = st.secrets.get("SMTP_PORT", 587)
        self.sender_email = st.secrets.get("SMTP_USER", "")
        self.sender_password = st.secrets.get("SMTP_PASSWORD", "")
        self.enabled = bool(self.smtp_server and self.sender_email)
    
    def send_email(self, to_emails: list, subject: str, body: str) -> bool:
        """Send email alert"""
        if not self.enabled:
            print("Email disabled - no SMTP configuration")
            return False
        
        try:
            msg = MIMEMultipart()
            msg['From'] = self.sender_email
            msg['To'] = ', '.join(to_emails)
            msg['Subject'] = subject
            msg.attach(MIMEText(body, 'html'))
            
            server = smtplib.SMTP(self.smtp_server, self.smtp_port)
            server.starttls()
            server.login(self.sender_email, self.sender_password)
            server.send_message(msg)
            server.quit()
            return True
        except Exception as e:
            print(f"Error sending email: {str(e)}")
            return False
    
    def send_test_email(self, to_email: str) -> bool:
        """Send a test email"""
        subject = "Procurement Analytics - Test Email"
        body = f"""
        <html>
        <body>
        <h2>Test Email</h2>
        <p>This is a test email from your Procurement Analytics System.</p>
        <p>Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
        <p>If you receive this, email alerts are working correctly!</p>
        </body>
        </html>
        """
        return self.send_email([to_email], subject, body)