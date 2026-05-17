"""
Email Alert System for ALM-Guard
Sends email notifications for high-threat detections
"""

import smtplib
import logging
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
from typing import List, Dict, Optional
import json
import os

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class EmailAlertService:
    def __init__(self):
        """Initialize email service with configuration"""
        # Load from settings or environment variables
        self.smtp_server = os.getenv('SMTP_SERVER', 'smtp.gmail.com')
        self.smtp_port = int(os.getenv('SMTP_PORT', '587'))
        self.smtp_username = os.getenv('SMTP_USERNAME', '')
        self.smtp_password = os.getenv('SMTP_PASSWORD', '')
        self.from_email = os.getenv('FROM_EMAIL', self.smtp_username)
        self.enabled = os.getenv('EMAIL_ALERTS_ENABLED', 'false').lower() == 'true'
        
        # Alert recipients
        self.alert_recipients = self._load_recipients()
        
    def _load_recipients(self) -> List[str]:
        """Load email recipients from settings"""
        try:
            recipients_str = os.getenv('ALERT_RECIPIENTS', '')
            if recipients_str:
                return [email.strip() for email in recipients_str.split(',')]
            return []
        except Exception as e:
            logger.error(f"Failed to load recipients: {e}")
            return []
    
    def configure(self, smtp_server: str, smtp_port: int, username: str, 
                  password: str, from_email: Optional[str] = None):
        """Configure SMTP settings"""
        self.smtp_server = smtp_server
        self.smtp_port = smtp_port
        self.smtp_username = username
        self.smtp_password = password
        self.from_email = from_email or username
        logger.info("Email service configured")
    
    def add_recipient(self, email: str):
        """Add alert recipient"""
        if email not in self.alert_recipients:
            self.alert_recipients.append(email)
            logger.info(f"Added recipient: {email}")
    
    def remove_recipient(self, email: str):
        """Remove alert recipient"""
        if email in self.alert_recipients:
            self.alert_recipients.remove(email)
            logger.info(f"Removed recipient: {email}")
    
    def send_threat_alert(self, analysis_data: Dict) -> bool:
        """
        Send threat alert email
        
        Args:
            analysis_data: Analysis result with threat information
            
        Returns:
            True if email sent successfully
        """
        if not self.enabled:
            logger.info("Email alerts disabled")
            return False
        
        if not self.alert_recipients:
            logger.warning("No alert recipients configured")
            return False
        
        if not self.smtp_username or not self.smtp_password:
            logger.error("SMTP credentials not configured")
            return False
        
        try:
            risk_level = analysis_data.get('risk_level', 'UNKNOWN')
            threat_score = analysis_data.get('threat_score', 0)
            transcript = analysis_data.get('transcript', 'No speech detected')
            filename = analysis_data.get('filename', 'Unknown')
            sounds = analysis_data.get('sounds', [])
            timestamp = analysis_data.get('timestamp', datetime.utcnow().isoformat())
            
            # Create email content
            subject = f"[ALM-Guard] {risk_level} Threat Detected - {threat_score:.0%}"
            
            # HTML email body
            html_body = f"""
            <html>
            <head>
                <style>
                    body {{ font-family: Arial, sans-serif; color: #333; }}
                    .header {{ background-color: {'#dc2626' if risk_level == 'CRITICAL' else '#ea580c'}; 
                               color: white; padding: 20px; text-align: center; }}
                    .content {{ padding: 20px; }}
                    .info-box {{ background-color: #f3f4f6; padding: 15px; margin: 10px 0; border-radius: 5px; }}
                    .threat-score {{ font-size: 36px; font-weight: bold; 
                                     color: {'#dc2626' if risk_level == 'CRITICAL' else '#ea580c'}; }}
                    .sounds {{ margin-top: 15px; }}
                    .sound-item {{ background-color: #e5e7eb; padding: 8px; margin: 5px 0; border-radius: 3px; }}
                    .footer {{ background-color: #f9fafb; padding: 15px; text-align: center; color: #6b7280; }}
                </style>
            </head>
            <body>
                <div class="header">
                    <h1>🚨 {risk_level} THREAT ALERT</h1>
                    <p>ALM-Guard Audio Monitoring System</p>
                </div>
                
                <div class="content">
                    <div class="info-box">
                        <h2>Threat Assessment</h2>
                        <div class="threat-score">{threat_score:.0%}</div>
                        <p><strong>Risk Level:</strong> {risk_level}</p>
                        <p><strong>Detection Time:</strong> {timestamp}</p>
                        <p><strong>Audio File:</strong> {filename}</p>
                    </div>
                    
                    <div class="info-box">
                        <h3>Speech Transcript</h3>
                        <p>{transcript if transcript else "No speech detected"}</p>
                    </div>
                    
                    {f'''
                    <div class="info-box">
                        <h3>Detected Sounds</h3>
                        <div class="sounds">
                            {"".join([f'<div class="sound-item">{s["label"]} - {s["confidence"]:.0%} confidence</div>' 
                                      for s in sounds[:5]])}
                        </div>
                    </div>
                    ''' if sounds else ''}
                    
                    <div class="info-box">
                        <h3>Recommended Actions</h3>
                        <ul>
                            <li>Review the audio recording immediately</li>
                            <li>Verify the threat assessment</li>
                            <li>Contact security personnel if necessary</li>
                            <li>Document the incident</li>
                        </ul>
                    </div>
                </div>
                
                <div class="footer">
                    <p>This is an automated alert from ALM-Guard System</p>
                    <p>Please do not reply to this email</p>
                </div>
            </body>
            </html>
            """
            
            # Plain text alternative
            text_body = f"""
            ALM-GUARD THREAT ALERT
            
            Risk Level: {risk_level}
            Threat Score: {threat_score:.0%}
            Time: {timestamp}
            File: {filename}
            
            Speech Transcript:
            {transcript}
            
            Detected Sounds:
            {chr(10).join([f"- {s['label']} ({s['confidence']:.0%})" for s in sounds[:5]])}
            
            Please review this alert immediately.
            """
            
            # Send to all recipients
            for recipient in self.alert_recipients:
                self._send_email(recipient, subject, text_body, html_body)
            
            logger.info(f"Threat alert sent to {len(self.alert_recipients)} recipients")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send threat alert: {e}")
            return False
    
    def _send_email(self, to_email: str, subject: str, text_body: str, html_body: str):
        """Send individual email"""
        try:
            # Create message
            message = MIMEMultipart('alternative')
            message['From'] = self.from_email
            message['To'] = to_email
            message['Subject'] = subject
            
            # Attach both plain text and HTML versions
            part1 = MIMEText(text_body, 'plain')
            part2 = MIMEText(html_body, 'html')
            
            message.attach(part1)
            message.attach(part2)
            
            # Send email
            with smtplib.SMTP(self.smtp_server, self.smtp_port) as server:
                server.starttls()
                server.login(self.smtp_username, self.smtp_password)
                server.send_message(message)
            
            logger.info(f"Email sent successfully to {to_email}")
            
        except Exception as e:
            logger.error(f"Failed to send email to {to_email}: {e}")
            raise
    
    def send_test_email(self, to_email: str) -> bool:
        """Send test email to verify configuration"""
        try:
            subject = "[ALM-Guard] Test Email"
            text_body = "This is a test email from ALM-Guard Alert System.\n\nIf you received this, email alerts are configured correctly."
            html_body = """
            <html>
            <body style="font-family: Arial, sans-serif;">
                <h2 style="color: #2563eb;">ALM-Guard Test Email</h2>
                <p>This is a test email from ALM-Guard Alert System.</p>
                <p>If you received this, email alerts are configured correctly.</p>
                <hr>
                <p style="color: #6b7280; font-size: 12px;">ALM-Guard Audio Monitoring System</p>
            </body>
            </html>
            """
            
            self._send_email(to_email, subject, text_body, html_body)
            return True
            
        except Exception as e:
            logger.error(f"Test email failed: {e}")
            return False
    
    def send_summary_report(self, stats: Dict, period: str = "daily") -> bool:
        """Send summary report email"""
        if not self.enabled or not self.alert_recipients:
            return False
        
        try:
            subject = f"[ALM-Guard] {period.capitalize()} Summary Report"
            
            html_body = f"""
            <html>
            <body style="font-family: Arial, sans-serif;">
                <h2>ALM-Guard {period.capitalize()} Summary</h2>
                <table style="border-collapse: collapse; width: 100%;">
                    <tr style="background-color: #f3f4f6;">
                        <td style="padding: 10px; border: 1px solid #ddd;"><strong>Total Analyses</strong></td>
                        <td style="padding: 10px; border: 1px solid #ddd;">{stats.get('total_analyses', 0)}</td>
                    </tr>
                    <tr>
                        <td style="padding: 10px; border: 1px solid #ddd;"><strong>Avg Threat Score</strong></td>
                        <td style="padding: 10px; border: 1px solid #ddd;">{stats.get('avg_threat_score', 0):.1%}</td>
                    </tr>
                    <tr style="background-color: #f3f4f6;">
                        <td style="padding: 10px; border: 1px solid #ddd;"><strong>High Threats</strong></td>
                        <td style="padding: 10px; border: 1px solid #ddd;">{stats.get('high_threat_count', 0)}</td>
                    </tr>
                </table>
                <p style="margin-top: 20px; color: #6b7280;">Report generated: {datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')}</p>
            </body>
            </html>
            """
            
            text_body = f"""
            ALM-Guard {period.capitalize()} Summary
            
            Total Analyses: {stats.get('total_analyses', 0)}
            Avg Threat Score: {stats.get('avg_threat_score', 0):.1%}
            High Threats: {stats.get('high_threat_count', 0)}
            
            Report generated: {datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')}
            """
            
            for recipient in self.alert_recipients:
                self._send_email(recipient, subject, text_body, html_body)
            
            logger.info(f"Summary report sent to {len(self.alert_recipients)} recipients")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send summary report: {e}")
            return False


# Singleton instance
_email_service = None

def get_email_service() -> EmailAlertService:
    """Get or create EmailAlertService singleton"""
    global _email_service
    if _email_service is None:
        _email_service = EmailAlertService()
    return _email_service
