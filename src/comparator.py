"""
Comparator Module
Logic for comparing Purchase Orders and Sales Orders
"""

from typing import List, Optional, Tuple
from document_models import (
    PurchaseOrder, 
    SalesOrder, 
    LineItem, 
    ComparisonResult,
    UnitConverter
)


class OrderComparator:
    """Compare Purchase Orders and Sales Orders"""
    
    def __init__(
        self, 
        quantity_tolerance: float = 0.01,
        price_tolerance: float = 0.05,
        description_threshold: float = 0.85
    ):
        """
        Initialize comparator with tolerance settings
        
        Args:
            quantity_tolerance: Acceptable quantity variance (default 1%)
            price_tolerance: Acceptable price variance (default 5%)
            description_threshold: Minimum similarity for description matching (default 85%)
        """
        self.quantity_tolerance = quantity_tolerance
        self.price_tolerance = price_tolerance
        self.description_threshold = description_threshold
    
    def compare(self, po: PurchaseOrder, so: SalesOrder) -> ComparisonResult:
        """
        Compare Purchase Order with Sales Order
        
        Args:
            po: Purchase Order document
            so: Sales Order document
        
        Returns:
            ComparisonResult with detailed findings
        """
        result = ComparisonResult(
            po_number=po.document_number,
            so_number=so.document_number
        )
        
        # Track which SO items have been matched
        matched_so_items = set()
        
        # Process each PO item
        for po_item in po.line_items:
            so_item, match_type = self._find_matching_item(po_item, so.line_items, matched_so_items)
            
            if so_item:
                matched_so_items.add(id(so_item))
                
                # Check quantities
                if not self._quantities_match(po_item, so_item):
                    result.quantity_mismatches.append((po_item, so_item))
                # Check prices
                elif not self._prices_match(po_item, so_item):
                    result.price_mismatches.append((po_item, so_item))
                else:
                    # Perfect match
                    result.matched_items.append((po_item, so_item))
            else:
                # No matching SO item found
                result.unmatched_po_items.append(po_item)
        
        # Find unmatched SO items
        for so_item in so.line_items:
            if id(so_item) not in matched_so_items:
                result.unmatched_so_items.append(so_item)
        
        return result
    
    def _find_matching_item(
        self, 
        po_item: LineItem, 
        so_items: List[LineItem],
        matched_items: set
    ) -> Tuple[Optional[LineItem], Optional[str]]:
        """
        Find matching SO item for a PO item
        
        Args:
            po_item: PO line item to match
            so_items: List of SO line items
            matched_items: Set of already matched SO item IDs
        
        Returns:
            Tuple of (matching SO item, match type) or (None, None)
        """
        # First try exact code match
        for so_item in so_items:
            if id(so_item) in matched_items:
                continue
            
            if po_item.matches_code(so_item):
                return so_item, "code"
        
        # Then try description matching
        best_match = None
        best_score = 0.0
        
        for so_item in so_items:
            if id(so_item) in matched_items:
                continue
            
            if po_item.matches_description(so_item, self.description_threshold):
                # Use rapidfuzz to get actual score
                from rapidfuzz import fuzz
                score = fuzz.ratio(
                    po_item.description.lower(),
                    so_item.description.lower()
                ) / 100.0
                
                if score > best_score:
                    best_match = so_item
                    best_score = score
        
        if best_match:
            return best_match, "description"
        
        return None, None
    
    def _quantities_match(self, po_item: LineItem, so_item: LineItem) -> bool:
        """
        Check if quantities match within tolerance
        
        Args:
            po_item: PO line item
            so_item: SO line item
        
        Returns:
            True if quantities match within tolerance
        """
        return po_item.quantity_matches(so_item, self.quantity_tolerance)
    
    def _prices_match(self, po_item: LineItem, so_item: LineItem) -> bool:
        """
        Check if prices match within tolerance, handling unit conversions
        
        Args:
            po_item: PO line item
            so_item: SO line item
        
        Returns:
            True if prices match within tolerance
        """
        po_price = po_item.unit_price
        so_price = so_item.unit_price
        
        # If units are different, need to adjust price comparison
        if po_item.unit != so_item.unit:
            conversion_factor = po_item.conversion_factor or so_item.conversion_factor or 25.68
            
            # If PO is in sqft and SO is in CTN, convert SO price to per sqft
            if po_item.unit == 'sqft' and so_item.unit == 'ctn':
                so_price = so_item.unit_price / conversion_factor
            # If PO is in CTN and SO is in sqft, convert PO price to per sqft
            elif po_item.unit == 'ctn' and so_item.unit == 'sqft':
                po_price = po_item.unit_price / conversion_factor
        
        if po_price == so_price:
            return True
        
        if po_price == 0 or so_price == 0:
            return False
        
        diff = abs(po_price - so_price)
        avg = (po_price + so_price) / 2
        
        return (diff / avg) <= self.price_tolerance
    
    def validate_totals(self, po: PurchaseOrder, so: SalesOrder) -> dict:
        """
        Validate order totals
        
        Args:
            po: Purchase Order
            so: Sales Order
        
        Returns:
            Dictionary with validation results
        """
        po.calculate_totals()
        so.calculate_totals()
        
        total_diff = abs(po.total - so.total)
        total_match = total_diff < 0.01  # Within 1 cent
        
        return {
            'po_total': po.total,
            'so_total': so.total,
            'difference': total_diff,
            'matches': total_match,
            'percentage_diff': (total_diff / po.total * 100) if po.total > 0 else 0
        }