import zipfile
import xml.etree.ElementTree as ET
import os

docx_path = r"c:\Users\abish\OneDrive\Desktop\Offline_Ai\23_modules\OneBuk_Companion_F01_Guide.docx"
output_path = r"c:\Users\abish\OneDrive\Desktop\Offline_Ai\scratch\docx_text.txt"

def get_docx_text(path):
    try:
        doc = zipfile.ZipFile(path)
        xml_content = doc.read('word/document.xml')
        root = ET.fromstring(xml_content)
        
        # namespaces
        ns = {'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
        
        paragraphs = []
        for paragraph in root.iter('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}p'):
            texts = [node.text for node in paragraph.iter('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}t') if node.text]
            if texts:
                paragraphs.append("".join(texts))
        return "\n".join(paragraphs)
    except Exception as e:
        return f"Error: {e}"

text = get_docx_text(docx_path)
print(f"Extracted {len(text)} characters.")
with open(output_path, "w", encoding="utf-8") as f:
    f.write(text)
print("Saved to", output_path)
