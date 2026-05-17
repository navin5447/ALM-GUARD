"""
Export utilities for generating PDF and CSV reports
"""

import csv
import io
from datetime import datetime
from typing import List, Dict
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def generate_csv_report(analyses: List[Dict]) -> str:
    """
    Generate CSV report from analyses
    
    Args:
        analyses: List of analysis dictionaries
        
    Returns:
        CSV string
    """
    try:
        output = io.StringIO()
        
        if not analyses:
            return "No data available"
        
        # Define CSV headers
        headers = [
            'ID', 'Timestamp', 'Filename', 'Transcript', 
            'Threat Score', 'Risk Level', 'Top Sounds'
        ]
        
        writer = csv.DictWriter(output, fieldnames=headers)
        writer.writeheader()
        
        for analysis in analyses:
            # Format sounds list
            sounds_str = ""
            if analysis.get('sounds'):
                top_sounds = analysis['sounds'][:3]
                sounds_str = "; ".join([
                    f"{s['label']} ({s['confidence']:.1%})" 
                    for s in top_sounds
                ])
            
            writer.writerow({
                'ID': analysis.get('id', ''),
                'Timestamp': analysis.get('created_at', ''),
                'Filename': analysis.get('filename', ''),
                'Transcript': analysis.get('transcript', '')[:200],  # Limit length
                'Threat Score': f"{analysis.get('threat_score', 0):.1%}",
                'Risk Level': analysis.get('risk_level', 'UNKNOWN'),
                'Top Sounds': sounds_str
            })
        
        csv_content = output.getvalue()
        output.close()
        
        logger.info(f"Generated CSV report with {len(analyses)} records")
        return csv_content
        
    except Exception as e:
        logger.error(f"CSV generation failed: {e}")
        return f"Error generating CSV: {str(e)}"


def generate_pdf_report(analyses: List[Dict]) -> bytes:
    """
    Generate PDF report from analyses
    Uses reportlab for PDF generation
    
    Args:
        analyses: List of analysis dictionaries
        
    Returns:
        PDF bytes
    """
    try:
        from reportlab.lib.pagesizes import letter, A4
        from reportlab.lib import colors
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import inch
        from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak
        from reportlab.lib.enums import TA_CENTER, TA_LEFT
        
        # Create PDF buffer
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=letter)
        
        # Container for PDF elements
        elements = []
        styles = getSampleStyleSheet()
        
        # Title
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=24,
            textColor=colors.HexColor('#1e40af'),
            spaceAfter=30,
            alignment=TA_CENTER
        )
        
        title = Paragraph("ALM-Guard Analysis Report", title_style)
        elements.append(title)
        
        # Report metadata
        subtitle_style = ParagraphStyle(
            'Subtitle',
            parent=styles['Normal'],
            fontSize=10,
            textColor=colors.gray,
            alignment=TA_CENTER
        )
        
        report_date = Paragraph(
            f"Generated: {datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')}", 
            subtitle_style
        )
        elements.append(report_date)
        elements.append(Spacer(1, 20))
        
        # Summary statistics
        if analyses:
            total = len(analyses)
            avg_threat = sum(a.get('threat_score', 0) for a in analyses) / total
            high_threats = sum(1 for a in analyses if a.get('risk_level') in ['HIGH', 'CRITICAL'])
            
            summary_data = [
                ['Metric', 'Value'],
                ['Total Analyses', str(total)],
                ['Average Threat Score', f"{avg_threat:.1%}"],
                ['High/Critical Threats', str(high_threats)],
            ]
            
            summary_table = Table(summary_data, colWidths=[3*inch, 2*inch])
            summary_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1e40af')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 12),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                ('GRID', (0, 0), (-1, -1), 1, colors.black)
            ]))
            
            elements.append(summary_table)
            elements.append(Spacer(1, 30))
        
        # Detailed analyses
        detail_title = Paragraph("Detailed Analysis Records", styles['Heading2'])
        elements.append(detail_title)
        elements.append(Spacer(1, 12))
        
        for idx, analysis in enumerate(analyses[:50], 1):  # Limit to 50 records
            # Analysis header
            header_style = ParagraphStyle(
                'AnalysisHeader',
                parent=styles['Normal'],
                fontSize=11,
                textColor=colors.HexColor('#1e40af'),
                spaceAfter=6,
                fontName='Helvetica-Bold'
            )
            
            risk_level = analysis.get('risk_level', 'UNKNOWN')
            threat_score = analysis.get('threat_score', 0)
            
            header = Paragraph(
                f"<b>#{idx}. {analysis.get('filename', 'Unknown')}</b> - "
                f"Risk: {risk_level} ({threat_score:.1%})",
                header_style
            )
            elements.append(header)
            
            # Analysis details table
            details_data = [
                ['Timestamp', analysis.get('created_at', 'N/A')],
                ['Transcript', (analysis.get('transcript', 'No speech detected') or 'No speech detected')[:200]],
            ]
            
            # Add top sounds
            if analysis.get('sounds'):
                sounds_list = ", ".join([
                    f"{s['label']} ({s['confidence']:.0%})" 
                    for s in analysis['sounds'][:3]
                ])
                details_data.append(['Top Sounds', sounds_list])
            
            details_table = Table(details_data, colWidths=[1.5*inch, 5*inch])
            details_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#e5e7eb')),
                ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
                ('ALIGN', (0, 0), (0, -1), 'LEFT'),
                ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
                ('FONTSIZE', (0, 0), (-1, -1), 9),
            ]))
            
            elements.append(details_table)
            elements.append(Spacer(1, 15))
            
            # Page break every 5 records
            if idx % 5 == 0 and idx < len(analyses):
                elements.append(PageBreak())
        
        # Build PDF
        doc.build(elements)
        
        pdf_bytes = buffer.getvalue()
        buffer.close()
        
        logger.info(f"Generated PDF report with {len(analyses)} records")
        return pdf_bytes
        
    except ImportError:
        logger.error("reportlab not installed. Install with: pip install reportlab")
        raise ImportError("reportlab library required for PDF export")
    except Exception as e:
        logger.error(f"PDF generation failed: {e}")
        raise


def generate_single_analysis_pdf(analysis: Dict) -> bytes:
    """
    Generate detailed PDF for a single analysis
    
    Args:
        analysis: Single analysis dictionary
        
    Returns:
        PDF bytes
    """
    try:
        from reportlab.lib.pagesizes import letter
        from reportlab.lib import colors
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import inch
        from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
        from reportlab.lib.enums import TA_CENTER
        
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=letter)
        elements = []
        styles = getSampleStyleSheet()
        
        # Title
        title = Paragraph(f"Analysis Report - {analysis.get('filename', 'Unknown')}", styles['Title'])
        elements.append(title)
        elements.append(Spacer(1, 20))
        
        # Threat assessment
        threat_score = analysis.get('threat_score', 0)
        risk_level = analysis.get('risk_level', 'UNKNOWN')
        
        threat_style = ParagraphStyle(
            'Threat',
            parent=styles['Heading2'],
            fontSize=16,
            textColor=colors.red if risk_level in ['HIGH', 'CRITICAL'] else colors.green,
            alignment=TA_CENTER
        )
        
        threat_text = Paragraph(f"Risk Level: {risk_level} ({threat_score:.1%})", threat_style)
        elements.append(threat_text)
        elements.append(Spacer(1, 20))
        
        # Details table
        details_data = [
            ['Field', 'Value'],
            ['Analysis ID', str(analysis.get('id', 'N/A'))],
            ['Timestamp', analysis.get('created_at', 'N/A')],
            ['Filename', analysis.get('filename', 'N/A')],
            ['Threat Score', f"{threat_score:.2%}"],
            ['Risk Level', risk_level],
        ]
        
        details_table = Table(details_data, colWidths=[2*inch, 4*inch])
        details_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ]))
        
        elements.append(details_table)
        elements.append(Spacer(1, 20))
        
        # Transcript
        if analysis.get('transcript'):
            elements.append(Paragraph("<b>Speech Transcript:</b>", styles['Heading3']))
            elements.append(Spacer(1, 10))
            elements.append(Paragraph(analysis['transcript'], styles['Normal']))
            elements.append(Spacer(1, 20))
        
        # Sound events
        if analysis.get('sounds'):
            elements.append(Paragraph("<b>Detected Sound Events:</b>", styles['Heading3']))
            elements.append(Spacer(1, 10))
            
            sound_data = [['Sound', 'Confidence']]
            for sound in analysis['sounds'][:10]:
                sound_data.append([
                    sound['label'],
                    f"{sound['confidence']:.1%}"
                ])
            
            sound_table = Table(sound_data, colWidths=[4*inch, 2*inch])
            sound_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (1, 1), (1, -1), 'RIGHT'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ]))
            
            elements.append(sound_table)
        
        doc.build(elements)
        
        pdf_bytes = buffer.getvalue()
        buffer.close()
        
        return pdf_bytes
        
    except Exception as e:
        logger.error(f"Single analysis PDF generation failed: {e}")
        raise
