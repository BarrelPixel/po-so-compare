"""Test the matching logic"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent / 'src'))

from main import parse_po, parse_so
from comparator import OrderComparator

# Parse documents
po_path = "examples/matched/ST1972.pdf"
so_path = "examples/matched/SalesOrd_SO8386_from_Diamond_Living_LLC_27096.pdf"

po = parse_po(po_path)
so = parse_so(so_path)

print("PO Items:")
for item in po.line_items:
    print(f"  SKU: {item.item_code}, Desc: {item.description[:30]}..., Qty: {item.quantity} {item.unit}, Price: {item.unit_price}, Factor: {item.conversion_factor}")

print("\nSO Items:")
for item in so.line_items:
    print(f"  SKU: {item.item_code}, Desc: {item.description[:30]}..., Qty: {item.quantity} {item.unit}, Price: {item.unit_price}, Factor: {item.conversion_factor}")

# Test matching
print("\n\nTesting quantity matching:")
po_item = po.line_items[0] if po.line_items else None
so_item = so.line_items[0] if so.line_items else None

if po_item and so_item:
    print(f"PO Item: {po_item.item_code} - {po_item.quantity} {po_item.unit}")
    print(f"SO Item: {so_item.item_code} - {so_item.quantity} {so_item.unit}")
    print(f"Conversion factor from SO: {so_item.conversion_factor}")
    
    matches = po_item.quantity_matches(so_item, tolerance=0.01)
    print(f"Quantities match? {matches}")
    
    # Manual check
    so_in_sqft = so_item.quantity * 25.68
    print(f"SO quantity in sqft: {so_item.quantity} * 25.68 = {so_in_sqft}")
    print(f"PO quantity: {po_item.quantity}")
    print(f"Difference: {abs(so_in_sqft - po_item.quantity)}")