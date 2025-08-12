"""
Document Models
Data structures for Purchase Orders and Sales Orders
"""

from dataclasses import dataclass, field
from typing import List, Optional
from datetime import datetime


@dataclass
class LineItem:
    """Represents a single line item in an order"""
    item_code: Optional[str] = None
    description: str = ""
    quantity: float = 0.0
    unit: str = "pcs"
    unit_price: float = 0.0
    total_price: float = 0.0
    
    def __post_init__(self):
        """Calculate total price if not provided"""
        if not self.total_price and self.quantity and self.unit_price:
            self.total_price = self.quantity * self.unit_price
    
    def matches_code(self, other: 'LineItem') -> bool:
        """Check if item codes match"""
        if not self.item_code or not other.item_code:
            return False
        return self.item_code.upper() == other.item_code.upper()
    
    def matches_description(self, other: 'LineItem', threshold: float = 0.85) -> bool:
        """Check if descriptions are similar"""
        from rapidfuzz import fuzz
        
        if not self.description or not other.description:
            return False
        
        similarity = fuzz.ratio(
            self.description.lower(), 
            other.description.lower()
        ) / 100.0
        
        return similarity >= threshold
    
    def quantity_matches(self, other: 'LineItem', tolerance: float = 0.01) -> bool:
        """Check if quantities match within tolerance"""
        if self.quantity == other.quantity:
            return True
        
        if self.quantity == 0 or other.quantity == 0:
            return False
        
        diff = abs(self.quantity - other.quantity)
        avg = (self.quantity + other.quantity) / 2
        
        return (diff / avg) <= tolerance


@dataclass
class OrderDocument:
    """Base class for order documents"""
    document_number: str
    document_date: Optional[datetime] = None
    party_name: str = ""  # Customer for SO, Vendor for PO
    line_items: List[LineItem] = field(default_factory=list)
    subtotal: float = 0.0
    tax: float = 0.0
    total: float = 0.0
    
    def calculate_totals(self):
        """Calculate order totals from line items"""
        self.subtotal = sum(item.total_price for item in self.line_items)
        if not self.total:
            self.total = self.subtotal + self.tax
    
    def add_line_item(self, item: LineItem):
        """Add a line item to the order"""
        self.line_items.append(item)
        self.calculate_totals()
    
    def get_item_by_code(self, item_code: str) -> Optional[LineItem]:
        """Find line item by code"""
        for item in self.line_items:
            if item.item_code and item.item_code.upper() == item_code.upper():
                return item
        return None


@dataclass
class PurchaseOrder(OrderDocument):
    """Purchase Order document"""
    vendor_name: str = ""
    ship_to_address: str = ""
    payment_terms: str = ""
    
    def __post_init__(self):
        if self.vendor_name and not self.party_name:
            self.party_name = self.vendor_name


@dataclass
class SalesOrder(OrderDocument):
    """Sales Order document"""
    customer_name: str = ""
    billing_address: str = ""
    shipping_address: str = ""
    
    def __post_init__(self):
        if self.customer_name and not self.party_name:
            self.party_name = self.customer_name


@dataclass
class ComparisonResult:
    """Results of comparing PO and SO"""
    po_number: str
    so_number: str
    matched_items: List[tuple[LineItem, LineItem]] = field(default_factory=list)
    quantity_mismatches: List[tuple[LineItem, LineItem]] = field(default_factory=list)
    price_mismatches: List[tuple[LineItem, LineItem]] = field(default_factory=list)
    unmatched_po_items: List[LineItem] = field(default_factory=list)
    unmatched_so_items: List[LineItem] = field(default_factory=list)
    
    @property
    def match_percentage(self) -> float:
        """Calculate overall match percentage"""
        total_po_items = len(self.matched_items) + len(self.quantity_mismatches) + \
                        len(self.price_mismatches) + len(self.unmatched_po_items)
        
        if total_po_items == 0:
            return 0.0
        
        return (len(self.matched_items) / total_po_items) * 100
    
    @property
    def has_discrepancies(self) -> bool:
        """Check if there are any discrepancies"""
        return bool(
            self.quantity_mismatches or 
            self.price_mismatches or 
            self.unmatched_po_items or 
            self.unmatched_so_items
        )
    
    def get_summary(self) -> dict:
        """Get summary of comparison results"""
        return {
            'po_number': self.po_number,
            'so_number': self.so_number,
            'match_percentage': round(self.match_percentage, 2),
            'perfect_matches': len(self.matched_items),
            'quantity_mismatches': len(self.quantity_mismatches),
            'price_mismatches': len(self.price_mismatches),
            'unmatched_po_items': len(self.unmatched_po_items),
            'unmatched_so_items': len(self.unmatched_so_items),
            'has_discrepancies': self.has_discrepancies
        }