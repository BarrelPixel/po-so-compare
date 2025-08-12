"""
Document Models
Data structures for Purchase Orders and Sales Orders
"""

from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any
from datetime import datetime
import re
from config_manager import config_manager
from logger import setup_logger

# Setup logger for this module
logger = setup_logger('document_models')

# Get configuration from centralized manager
CONFIG = {
    'unit_conversions': config_manager.get_unit_conversions(),
    'company_aliases': config_manager.get_company_aliases()
}


class UnitConverter:
    """Handle unit conversions for quantities"""
    
    @staticmethod
    def extract_conversion_from_description(description: str) -> Optional[float]:
        """Extract conversion factor from description like '(25.68 sq.ft/CTN)'"""
        patterns = CONFIG.get('unit_conversions', {}).get('flooring', {}).get('ctn_to_sqft', {}).get('patterns', [])
        
        for pattern_config in patterns:
            pattern = pattern_config.get('pattern')
            group = pattern_config.get('group', 1)
            
            match = re.search(pattern, description, re.IGNORECASE)
            if match:
                try:
                    return float(match.group(group))
                except (ValueError, IndexError):
                    continue
        
        return None
    
    @staticmethod
    def convert_quantity(quantity: float, from_unit: str, to_unit: str, 
                        conversion_factor: Optional[float] = None) -> float:
        """Convert quantity from one unit to another"""
        from_unit = from_unit.lower().strip()
        to_unit = to_unit.lower().strip()
        
        # No conversion needed if units are the same
        if from_unit == to_unit:
            return quantity
        
        # Handle flooring-specific conversions
        flooring_conversions = CONFIG.get('unit_conversions', {}).get('flooring', {})
        
        # CTN/Carton to sqft
        if from_unit in ['ctn', 'carton', 'box', 'case'] and to_unit in ['sqft', 'sq ft', 'sf']:
            if conversion_factor:
                return quantity * conversion_factor
            default = flooring_conversions.get('ctn_to_sqft', {}).get('default', 25.68)
            return quantity * default
        
        # sqft to CTN/Carton
        if from_unit in ['sqft', 'sq ft', 'sf'] and to_unit in ['ctn', 'carton', 'box', 'case']:
            if conversion_factor:
                return quantity / conversion_factor
            default = flooring_conversions.get('ctn_to_sqft', {}).get('default', 25.68)
            return quantity / default
        
        return quantity
    
    @staticmethod
    def normalize_unit(unit: str) -> str:
        """Normalize unit names for comparison"""
        unit = unit.lower().strip()
        
        # Normalize square feet variations
        if unit in ['sqft', 'sq ft', 'sq.ft', 'sf', 'sq.ft.', 'square feet']:
            return 'sqft'
        
        # Normalize carton variations
        if unit in ['ctn', 'carton', 'cartons', 'ctns']:
            return 'ctn'
        
        # Normalize box variations
        if unit in ['box', 'boxes', 'bx']:
            return 'box'
        
        # Normalize case variations
        if unit in ['case', 'cases', 'cs']:
            return 'case'
        
        # Normalize piece variations
        if unit in ['piece', 'pieces', 'pcs', 'pc', 'ea', 'each']:
            return 'pcs'
        
        return unit


@dataclass
class LineItem:
    """Represents a single line item in an order"""
    item_code: Optional[str] = None
    description: str = ""
    quantity: float = 0.0
    unit: str = "pcs"
    unit_price: float = 0.0
    total_price: float = 0.0
    conversion_factor: Optional[float] = None  # For unit conversion (e.g., 25.68 sqft/ctn)
    
    def __post_init__(self):
        """Calculate total price if not provided and extract conversion factor"""
        if not self.total_price and self.quantity and self.unit_price:
            self.total_price = self.quantity * self.unit_price
        
        # Try to extract conversion factor from description if not provided
        if not self.conversion_factor and self.description:
            self.conversion_factor = UnitConverter.extract_conversion_from_description(self.description)
        
        # Normalize unit
        self.unit = UnitConverter.normalize_unit(self.unit)
    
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
        """Check if quantities match within tolerance, handling unit conversions"""
        # First normalize units if they differ
        self_qty = self.quantity
        other_qty = other.quantity
        
        # If units are different, try to convert
        if self.unit != other.unit:
            # Determine conversion factor
            conversion_factor = self.conversion_factor or other.conversion_factor
            
            # Convert to common unit (prefer sqft for flooring)
            if self.unit == 'sqft' and other.unit == 'ctn':
                other_qty = UnitConverter.convert_quantity(
                    other.quantity, other.unit, self.unit, conversion_factor
                )
            elif self.unit == 'ctn' and other.unit == 'sqft':
                self_qty = UnitConverter.convert_quantity(
                    self.quantity, self.unit, other.unit, conversion_factor
                )
            # If both are different non-convertible units, can't compare
            elif self.unit != other.unit:
                return False
        
        if self_qty == other_qty:
            return True
        
        if self_qty == 0 or other_qty == 0:
            return False
        
        diff = abs(self_qty - other_qty)
        avg = (self_qty + other_qty) / 2
        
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