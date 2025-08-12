"""Debug SO PDF extraction in detail"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent / 'src'))

from pdf_parser import PDFParser
import re

so_path = "examples/matched/SalesOrd_SO8386_from_Diamond_Living_LLC_27096.pdf"
parser = PDFParser(so_path)

print("=== SO PDF Detailed Analysis ===")

# Get full text
text = parser.extract_text()
print("\nFull text:")
print("=" * 50)
print(text)
print("=" * 50)

# Try to find line items in text
print("\n\nLooking for line items in text...")
lines = text.split('\n')
for i, line in enumerate(lines):
    if 'EM819MN-P' in line or 'EM823ET-P' in line:
        print(f"Line {i}: {line}")
        if i < len(lines) - 1:
            print(f"Line {i+1}: {lines[i+1]}")

# Test the fallback text extraction
print("\n\nTrying fallback text extraction...")
items = parser._extract_line_items_from_text()
for item in items:
    print(f"  {item}")