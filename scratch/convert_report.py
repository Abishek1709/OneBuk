import os
import re
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.pdfgen import canvas

class NumberedCanvas(canvas.Canvas):
    def __init__(self, *args, **kwargs):
        super(NumberedCanvas, self).__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_page_number(num_pages)
            super(NumberedCanvas, self).showPage()
        super(NumberedCanvas, self).save()

    def draw_page_number(self, page_count):
        self.saveState()
        self.setFont("Helvetica", 9)
        self.setFillColor(colors.HexColor("#4A5568"))
        
        # Header
        self.setStrokeColor(colors.HexColor("#E2E8F0"))
        self.setLineWidth(0.5)
        self.line(54, 735, 558, 735)
        self.drawString(54, 742, "IAECLS: Project Genesis - Cognitive Brain Map & Multi-Module Dynamics")
        
        # Footer
        self.line(54, 55, 558, 55)
        page_text = f"Page {self._pageNumber} of {page_count}"
        self.drawRightString(558, 42, page_text)
        self.drawString(54, 42, "CONFIDENTIAL - For Internal Project Genesis Review Only")
        self.restoreState()

def parse_markdown_to_story(md_text, styles):
    story = []
    lines = md_text.split('\n')
    in_table = False
    table_data = []
    in_code = False
    code_block = []

    i = 0
    while i < len(lines):
        line = lines[i]
        
        # Handle code blocks
        if line.strip().startswith('```'):
            if in_code:
                # Close code block
                code_text = '\n'.join(code_block)
                p_text = f"<font face='Courier' size='8' color='#2D3748'>{code_text.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace(chr(10), '<br/>')}</font>"
                style = ParagraphStyle(
                    'CodeStyle',
                    parent=styles['Normal'],
                    backColor=colors.HexColor('#F7FAFC'),
                    borderColor=colors.HexColor('#E2E8F0'),
                    borderWidth=1,
                    borderPadding=8,
                    spaceAfter=12
                )
                story.append(Paragraph(p_text, style))
                in_code = False
                code_block = []
            else:
                in_code = True
            i += 1
            continue

        if in_code:
            code_block.append(line)
            i += 1
            continue

        # Handle Alert boxes (Markdown blockquotes with alert tags)
        if line.strip().startswith('> [!'):
            alert_type = re.search(r'\[!(.*)\]', line).group(1)
            alert_lines = []
            i += 1
            while i < len(lines) and lines[i].strip().startswith('>'):
                alert_lines.append(lines[i].strip()[1:].strip())
                i += 1
            alert_text = ' '.join(alert_lines)
            
            # Format custom alert container
            alert_color = "#3182CE" if alert_type == "NOTE" else "#DD6B20"
            p_text = f"<b>{alert_type}:</b> {alert_text}"
            style = ParagraphStyle(
                'AlertStyle',
                parent=styles['Normal'],
                backColor=colors.HexColor('#EDF2F7'),
                borderColor=colors.HexColor(alert_color),
                borderWidth=1,
                borderPadding=8,
                spaceAfter=12
            )
            story.append(Paragraph(p_text, style))
            continue

        # Handle Tables
        if line.strip().startswith('|') and not in_table:
            # Check if next line is separator
            if i + 1 < len(lines) and '---' in lines[i+1]:
                in_table = True
                table_data = []
                # Header row
                cols = [c.strip() for c in line.split('|')[1:-1]]
                table_data.append(cols)
                i += 2  # skip separator line
                continue

        if in_table:
            if line.strip().startswith('|'):
                cols = [c.strip() for c in line.split('|')[1:-1]]
                # Inline bolding/formatting inside tables
                formatted_cols = []
                for col in cols:
                    col = re.sub(r'\*\*(.*?)\*\*', r'<b>\1</b>', col)
                    col = re.sub(r'\*(.*?)\*', r'<i>\1</i>', col)
                    formatted_cols.append(Paragraph(col, styles['Normal']))
                table_data.append(formatted_cols)
                i += 1
                continue
            else:
                # End of table
                in_table = False
                t = Table(table_data, colWidths=[1.8*inch, 1.8*inch, 1.4*inch, 2.0*inch] if len(table_data[0])==4 else None)
                t.setStyle(TableStyle([
                    ('BACKGROUND', (0,0), (-1,0), colors.HexColor("#2B6CB0")),
                    ('TEXTCOLOR', (0,0), (-1,0), colors.white),
                    ('ALIGN', (0,0), (-1,-1), 'LEFT'),
                    ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
                    ('FONTSIZE', (0,0), (-1,0), 10),
                    ('BOTTOMPADDING', (0,0), (-1,0), 6),
                    ('BACKGROUND', (0,1), (-1,-1), colors.HexColor("#F7FAFC")),
                    ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor("#CBD5E0")),
                    ('VALIGN', (0,0), (-1,-1), 'TOP'),
                ]))
                story.append(t)
                story.append(Spacer(1, 12))
                continue

        # Format normal text headers and paragraphs
        line_strip = line.strip()
        if not line_strip:
            i += 1
            continue

        # Headers
        if line_strip.startswith('# '):
            story.append(Spacer(1, 15))
            text = line_strip[2:]
            story.append(Paragraph(text, styles['Heading1']))
        elif line_strip.startswith('## '):
            story.append(Spacer(1, 12))
            text = line_strip[3:]
            story.append(Paragraph(text, styles['Heading2']))
        elif line_strip.startswith('### '):
            story.append(Spacer(1, 10))
            text = line_strip[4:]
            story.append(Paragraph(text, styles['Heading3']))
        elif line_strip.startswith('* ') or line_strip.startswith('- '):
            # Bullet list
            text = line_strip[2:]
            # Replace markdown bold and italic tags
            text = re.sub(r'\*\*(.*?)\*\*', r'<b>\1</b>', text)
            text = re.sub(r'\*(.*?)\*', r'<i>\1</i>', text)
            bullet_style = ParagraphStyle(
                'BulletStyle',
                parent=styles['Normal'],
                leftIndent=15,
                firstLineIndent=-10,
                spaceAfter=6
            )
            story.append(Paragraph(f"&bull; {text}", bullet_style))
        else:
            # Inline formatting replacements
            text = line_strip
            text = re.sub(r'\*\*(.*?)\*\*', r'<b>\1</b>', text)
            text = re.sub(r'\*(.*?)\*', r'<i>\1</i>', text)
            # LaTeX math replacements (basic layout formatting)
            text = re.sub(r'\$\$(.*?)\$\$', r'<font face="Courier" size="10"><b>\1</b></font>', text)
            text = re.sub(r'\$(.*?)\$', r'<font face="Courier" size="9"><b>\1</b></font>', text)
            story.append(Paragraph(text, styles['Normal']))
            story.append(Spacer(1, 8))

        i += 1
    return story

def convert_md_to_pdf(md_path, pdf_path):
    with open(md_path, 'r', encoding='utf-8') as f:
        md_text = f.read()

    # Setup layout styles
    styles = getSampleStyleSheet()
    
    # Custom color palette
    primary_color = colors.HexColor("#1A365D")
    secondary_color = colors.HexColor("#2B6CB0")
    text_color = colors.HexColor("#2D3748")

    # Modify existing styles safely
    styles['Normal'].textColor = text_color
    styles['Normal'].fontSize = 10
    styles['Normal'].leading = 14
    styles['Normal'].spaceAfter = 8

    styles['Heading1'].fontSize = 20
    styles['Heading1'].leading = 24
    styles['Heading1'].textColor = primary_color
    styles['Heading1'].spaceAfter = 12
    styles['Heading1'].keepWithNext = True

    styles['Heading2'].fontSize = 14
    styles['Heading2'].leading = 18
    styles['Heading2'].textColor = secondary_color
    styles['Heading2'].spaceAfter = 10
    styles['Heading2'].keepWithNext = True

    styles['Heading3'].fontSize = 11
    styles['Heading3'].leading = 15
    styles['Heading3'].textColor = colors.HexColor("#4A5568")
    styles['Heading3'].spaceAfter = 6
    styles['Heading3'].keepWithNext = True

    # Setup doc templates (Margins: 0.75 in/54 pt top/bottom, left/right)
    doc = SimpleDocTemplate(
        pdf_path,
        pagesize=letter,
        leftMargin=54,
        rightMargin=54,
        topMargin=72,
        bottomMargin=72
    )

    story = []
    
    # Title Cover Elements
    story.append(Spacer(1, 40))
    story.append(Paragraph("IAECLS: Project Genesis - Cognitive Architecture", ParagraphStyle('SubTitle', parent=styles['Heading2'], alignment=1)))
    story.append(Paragraph("Systems Analysis & Dynamic Progression Report", ParagraphStyle('MainTitle', parent=styles['Heading1'], fontSize=24, leading=28, alignment=1, spaceAfter=20)))
    story.append(Spacer(1, 10))
    story.append(Paragraph("A Technical Integration Guide mapping 23 Engine Modules & Mathematical Brain Map Dynamics", ParagraphStyle('Abstract', parent=styles['Normal'], alignment=1, fontSize=11, leading=15)))
    story.append(Spacer(1, 20))
    
    # Visual Separator Line
    t = Table([['']], colWidths=[500], rowHeights=[2])
    t.setStyle(TableStyle([('BACKGROUND', (0,0), (-1,-1), primary_color)]))
    story.append(t)
    story.append(Spacer(1, 20))
    
    # Parse MD Text to Flowables
    story.extend(parse_markdown_to_story(md_text, styles))
    
    # Build Document using NumberedCanvas
    doc.build(story, canvasmaker=NumberedCanvas)
    print(f"PDF generated successfully at: {pdf_path}")

if __name__ == "__main__":
    md_path = r"C:\Users\abish\.gemini\antigravity\brain\c726a029-5094-4b87-b20e-14e68d2c32e6\brain_map_analysis_report.md"
    pdf_path = r"C:\Users\abish\OneDrive\Desktop\Offline_Ai\brain_map_analysis_report.pdf"
    convert_md_to_pdf(md_path, pdf_path)
