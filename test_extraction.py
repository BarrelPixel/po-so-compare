"""Debug PDF extraction"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent / 'src'))

from pdf_parser import PDFParser

# Test with matched PO
po_path = "examples/matched/ST1972.pdf"
parser = PDFParser(po_path)

print("=== PO PDF Analysis ===")
print("\nExtracted text (first 500 chars):")
text = parser.extract_text()
print(text[:500])

print("\n\nOrder info:")
order_info = parser.extract_order_info()
for k, v in order_info.items():
    print(f"  {k}: {v}")

print("\n\nExtracted tables:")
tables = parser.extract_tables()
print(f"Found {len(tables)} tables")
for i, table in enumerate(tables):
    print(f"\nTable {i+1}:")
    print(f"  Shape: {table.shape}")
    print(f"  Columns: {list(table.columns)}")
    if not table.empty:
        print(f"  First row:\n{table.iloc[0]}")

print("\n\nLine items:")
items = parser.extract_line_items()
for item in items:
    print(f"  {item}")

print("\n\n=== SO PDF Analysis ===")
so_path = "examples/matched/SalesOrd_SO8386_from_Diamond_Living_LLC_27096.pdf"
parser2 = PDFParser(so_path)

print("\nExtracted text (first 500 chars):")
text2 = parser2.extract_text()
print(text2[:500])

print("\n\nOrder info:")
order_info2 = parser2.extract_order_info()
for k, v in order_info2.items():
    print(f"  {k}: {v}")

print("\n\nExtracted tables:")
tables2 = parser2.extract_tables()
print(f"Found {len(tables2)} tables")
for i, table in enumerate(tables2):
    print(f"\nTable {i+1}:")
    print(f"  Shape: {table.shape}")
    print(f"  Columns: {list(table.columns)}")
    if not table.empty:
        print(f"  First row:\n{table.iloc[0]}")

print("\n\nLine items:")
items2 = parser2.extract_line_items()
for item in items2:
    print(f"  {item}")