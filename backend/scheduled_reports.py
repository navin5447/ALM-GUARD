"""
Scheduled report generator for ALM-Guard
Automatically generates and sends periodic reports via email
"""

from datetime import datetime, timedelta
from typing import Optional, List, Dict
import json
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from database import get_connection
from email_alerts import get_email_service
import analytics

def init_schedules_db():
    """Initialize report schedules table"""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS report_schedules (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            frequency TEXT NOT NULL,
            report_type TEXT NOT NULL,
            recipients TEXT NOT NULL,
            enabled INTEGER DEFAULT 1,
            last_sent TEXT,
            created_at TEXT NOT NULL
        )
    ''')
    
    conn.commit()
    conn.close()

def create_schedule(
    name: str,
    frequency: str,
    report_type: str,
    recipients: List[str]
) -> int:
    """
    Create a new report schedule
    
    Args:
        name: Schedule name
        frequency: daily, weekly, monthly
        report_type: analytics_overview, threat_summary, performance
        recipients: List of email addresses
    """
    conn = get_connection()
    cursor = conn.cursor()
    
    recipients_json = json.dumps(recipients)
    timestamp = datetime.now().isoformat()
    
    cursor.execute('''
        INSERT INTO report_schedules (name, frequency, report_type, recipients, created_at)
        VALUES (?, ?, ?, ?, ?)
    ''', (name, frequency, report_type, recipients_json, timestamp))
    
    schedule_id = cursor.lastrowid
    conn.commit()
    conn.close()
    
    return int(schedule_id) if schedule_id else 0

def get_all_schedules() -> List[Dict]:
    """Get all report schedules"""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute('SELECT * FROM report_schedules ORDER BY created_at DESC')
    rows = cursor.fetchall()
    conn.close()
    
    schedules = []
    for row in rows:
        schedules.append({
            'id': row[0],
            'name': row[1],
            'frequency': row[2],
            'report_type': row[3],
            'recipients': json.loads(row[4]),
            'enabled': bool(row[5]),
            'last_sent': row[6],
            'created_at': row[7]
        })
    
    return schedules

def update_schedule(schedule_id: int, **kwargs) -> bool:
    """Update a report schedule"""
    conn = get_connection()
    cursor = conn.cursor()
    
    updates = []
    params = []
    
    if 'name' in kwargs:
        updates.append('name = ?')
        params.append(kwargs['name'])
    
    if 'frequency' in kwargs:
        updates.append('frequency = ?')
        params.append(kwargs['frequency'])
    
    if 'report_type' in kwargs:
        updates.append('report_type = ?')
        params.append(kwargs['report_type'])
    
    if 'recipients' in kwargs:
        updates.append('recipients = ?')
        params.append(json.dumps(kwargs['recipients']))
    
    if 'enabled' in kwargs:
        updates.append('enabled = ?')
        params.append(1 if kwargs['enabled'] else 0)
    
    if not updates:
        conn.close()
        return False
    
    query = f'UPDATE report_schedules SET {", ".join(updates)} WHERE id = ?'
    params.append(schedule_id)
    
    cursor.execute(query, params)
    success = cursor.rowcount > 0
    conn.commit()
    conn.close()
    
    return success

def delete_schedule(schedule_id: int) -> bool:
    """Delete a report schedule"""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute('DELETE FROM report_schedules WHERE id = ?', (schedule_id,))
    success = cursor.rowcount > 0
    conn.commit()
    conn.close()
    
    return success

def generate_report_content(report_type: str, days: int = 7) -> Dict:
    """Generate report content based on type"""
    
    if report_type == 'analytics_overview':
        overview = analytics.get_analytics_overview(days)
        timeline = analytics.get_threat_timeline(days)
        
        return {
            'title': f'Analytics Overview - Last {days} Days',
            'overview': overview,
            'timeline': timeline
        }
    
    elif report_type == 'threat_summary':
        overview = analytics.get_analytics_overview(days)
        patterns = analytics.get_threat_patterns()
        
        return {
            'title': f'Threat Summary - Last {days} Days',
            'total_threats': overview.get('total_analyses', 0),
            'threat_distribution': overview.get('threat_distribution', {}),
            'patterns': patterns
        }
    
    elif report_type == 'performance':
        performance = analytics.get_performance_metrics()
        comparative = analytics.get_comparative_analysis()
        
        return {
            'title': 'System Performance Report',
            'performance': performance,
            'comparative': comparative
        }
    
    else:
        return {'title': 'Unknown Report Type', 'error': 'Invalid report type'}

def send_scheduled_report(schedule_id: int) -> bool:
    """
    Generate and send a scheduled report
    
    Args:
        schedule_id: ID of the schedule to execute
        
    Returns:
        True if sent successfully
    """
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute('SELECT * FROM report_schedules WHERE id = ?', (schedule_id,))
    row = cursor.fetchone()
    
    if not row or not row[5]:  # Check if exists and enabled
        conn.close()
        return False
    
    schedule = {
        'id': row[0],
        'name': row[1],
        'frequency': row[2],
        'report_type': row[3],
        'recipients': json.loads(row[4])
    }
    
    # Determine days based on frequency
    days_map = {
        'daily': 1,
        'weekly': 7,
        'monthly': 30
    }
    days = days_map.get(schedule['frequency'], 7)
    
    # Generate report content
    report_data = generate_report_content(schedule['report_type'], days)
    
    # Format HTML email
    html_content = format_report_html(report_data, schedule['name'])
    
    # Send email
    email_service = get_email_service()
    subject = f"ALM-Guard: {schedule['name']}"
    
    try:
        for recipient in schedule['recipients']:
            # Send email using SMTP directly
            msg = MIMEMultipart('alternative')
            msg['Subject'] = subject
            msg['From'] = email_service.from_email
            msg['To'] = recipient
            
            html_part = MIMEText(html_content, 'html')
            msg.attach(html_part)
            
            server = smtplib.SMTP(email_service.smtp_server, email_service.smtp_port)
            server.starttls()
            server.login(email_service.smtp_username, email_service.smtp_password)
            server.send_message(msg)
            server.quit()
        
        # Update last_sent timestamp
        now = datetime.now().isoformat()
        cursor.execute('''
            UPDATE report_schedules SET last_sent = ? WHERE id = ?
        ''', (now, schedule_id))
        conn.commit()
        
        success = True
    except Exception as e:
        print(f"Failed to send report: {e}")
        success = False
    finally:
        conn.close()
    
    return success

def format_report_html(report_data: Dict, report_name: str) -> str:
    """Format report data as HTML email"""
    
    html = f"""
    <html>
    <head>
        <style>
            body {{ font-family: Arial, sans-serif; background-color: #1a1a2e; color: #ffffff; padding: 20px; }}
            .container {{ max-width: 800px; margin: 0 auto; background-color: #16213e; padding: 30px; border-radius: 10px; }}
            h1 {{ color: #3b82f6; }}
            h2 {{ color: #60a5fa; border-bottom: 2px solid #3b82f6; padding-bottom: 10px; }}
            .stat {{ background-color: #0f3460; padding: 15px; margin: 10px 0; border-radius: 5px; }}
            .stat-label {{ color: #9ca3af; font-size: 14px; }}
            .stat-value {{ color: #ffffff; font-size: 24px; font-weight: bold; }}
            table {{ width: 100%; border-collapse: collapse; margin: 20px 0; }}
            th {{ background-color: #3b82f6; padding: 12px; text-align: left; }}
            td {{ padding: 10px; border-bottom: 1px solid #374151; }}
            .footer {{ margin-top: 30px; text-align: center; color: #6b7280; font-size: 12px; }}
        </style>
    </head>
    <body>
        <div class="container">
            <h1>ALM-Guard Report</h1>
            <h2>{report_data.get('title', report_name)}</h2>
            
            <p>Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
    """
    
    # Add content based on report type
    if 'overview' in report_data:
        overview = report_data['overview']
        html += f"""
            <div class="stat">
                <div class="stat-label">Total Analyses</div>
                <div class="stat-value">{overview.get('total_analyses', 0)}</div>
            </div>
            
            <div class="stat">
                <div class="stat-label">Average Threat Score</div>
                <div class="stat-value">{(overview.get('avg_threat', 0) * 100):.1f}%</div>
            </div>
        """
        
        if 'threat_distribution' in overview:
            html += "<h2>Threat Distribution</h2><table><tr><th>Level</th><th>Count</th></tr>"
            for level, count in overview['threat_distribution'].items():
                html += f"<tr><td>{level}</td><td>{count}</td></tr>"
            html += "</table>"
    
    html += """
            <div class="footer">
                <p>This is an automated report from ALM-Guard Audio Analysis System</p>
            </div>
        </div>
    </body>
    </html>
    """
    
    return html

def check_and_send_due_reports():
    """Check for reports that are due and send them"""
    schedules = get_all_schedules()
    
    for schedule in schedules:
        if not schedule['enabled']:
            continue
        
        # Check if report is due
        last_sent = schedule.get('last_sent')
        if not last_sent:
            # Never sent, send immediately
            send_scheduled_report(schedule['id'])
            continue
        
        last_sent_date = datetime.fromisoformat(last_sent)
        now = datetime.now()
        
        # Calculate if due based on frequency
        is_due = False
        
        if schedule['frequency'] == 'daily':
            is_due = (now - last_sent_date).days >= 1
        elif schedule['frequency'] == 'weekly':
            is_due = (now - last_sent_date).days >= 7
        elif schedule['frequency'] == 'monthly':
            is_due = (now - last_sent_date).days >= 30
        
        if is_due:
            send_scheduled_report(schedule['id'])

# Initialize on import
init_schedules_db()
