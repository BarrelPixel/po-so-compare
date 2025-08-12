"""Test SKU matching"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent / 'src'))

from main import parse_po, parse_so

# Parse documents
po_path = "examples/matched/ST1972.pdf"
so_path = "examples/matched/SalesOrd_SO8386_from_Diamond_Living_LLC_27096.pdf"

po = parse_po(po_path)
so = parse_so(so_path)

print("PO Item codes:")
for item in po.line_items:
    print(f"  '{item.item_code}' (type: {type(item.item_code)})")

print("\nSO Item codes:")
for item in so.line_items:
    print(f"  '{item.item_code}' (type: {type(item.item_code)})")

# Test matching
if po.line_items and so.line_items:
    po_item = po.line_items[0]
    so_item = so.line_items[0]
    
    print(f"\nComparing: '{po_item.item_code}' vs '{so_item.item_code}'")
    print(f"  Upper case match: {po_item.item_code.upper() == so_item.item_code.upper()}")
    print(f"  matches_code result: {po_item.matches_code(so_item)}")