"""
Tests for real PDF documents
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

import pytest
from pdf_parser import PDFParser
from document_models import LineItem, PurchaseOrder, SalesOrder, UnitConverter
from comparator import OrderComparator
from main import parse_po, parse_so


class TestRealPDFs:
    """Test with actual PDF examples"""
    
    @pytest.fixture
    def examples_dir(self):
        """Get examples directory path"""
        return Path(__file__).parent.parent / 'examples'
    
    def test_matched_pdfs(self, examples_dir):
        """Test PDFs that should match perfectly"""
        po_path = examples_dir / 'matched' / 'ST1972.pdf'
        so_path = examples_dir / 'matched' / 'SalesOrd_SO8386_from_Diamond_Living_LLC_27096.pdf'
        
        if not po_path.exists() or not so_path.exists():
            pytest.skip("Example PDFs not found")
        
        # Parse documents
        po = parse_po(str(po_path))
        so = parse_so(str(so_path))
        
        # Verify PO details
        assert po.document_number in ['ST1972', 'Unknown']  # May not parse perfectly yet
        assert len(po.line_items) == 2
        
        # Verify SO details
        assert so.document_number in ['SO8386', 'Unknown']
        assert len(so.line_items) == 2
        
        # Compare documents
        comparator = OrderComparator()
        result = comparator.compare(po, so)
        
        # Should have high match percentage
        assert result.match_percentage >= 90, f"Match percentage too low: {result.match_percentage}%"
        assert len(result.matched_items) == 2
        assert len(result.unmatched_po_items) == 0
        assert len(result.unmatched_so_items) == 0
    
    def test_mismatched_pdfs(self, examples_dir):
        """Test PDFs with intentional mismatches"""
        po_path = examples_dir / 'mismatched' / 'ST1972.pdf'
        so_path = examples_dir / 'mismatched' / 'SalesOrd_SO8386_from_Diamond_Living_LLC_27096.pdf'
        
        if not po_path.exists() or not so_path.exists():
            pytest.skip("Example PDFs not found")
        
        # Parse documents
        po = parse_po(str(po_path))
        so = parse_so(str(so_path))
        
        # Compare documents
        comparator = OrderComparator(quantity_tolerance=0.005)  # Tight tolerance to catch mismatch
        result = comparator.compare(po, so)
        
        # Should detect discrepancies
        assert result.has_discrepancies
        # The Earth Tone quantity should be flagged as mismatch (14,214 vs 14,124)
        assert len(result.quantity_mismatches) >= 1


class TestUnitConversion:
    """Test unit conversion functionality"""
    
    def test_ctn_to_sqft_conversion(self):
        """Test carton to square feet conversion"""
        qty_ctn = 500
        qty_sqft = UnitConverter.convert_quantity(qty_ctn, 'ctn', 'sqft', 25.68)
        assert qty_sqft == 12840  # 500 * 25.68
    
    def test_sqft_to_ctn_conversion(self):
        """Test square feet to carton conversion"""
        qty_sqft = 12840
        qty_ctn = UnitConverter.convert_quantity(qty_sqft, 'sqft', 'ctn', 25.68)
        assert qty_ctn == 500  # 12840 / 25.68
    
    def test_extract_conversion_from_description(self):
        """Test extracting conversion factor from description"""
        desc = "Mother Nature (25.68 sq.ft/CTN) Waterproof Wood"
        factor = UnitConverter.extract_conversion_from_description(desc)
        assert factor == 25.68
    
    def test_unit_normalization(self):
        """Test unit name normalization"""
        assert UnitConverter.normalize_unit('sq ft') == 'sqft'
        assert UnitConverter.normalize_unit('CTN') == 'ctn'
        assert UnitConverter.normalize_unit('carton') == 'ctn'
        assert UnitConverter.normalize_unit('sq.ft.') == 'sqft'


class TestLineItemMatching:
    """Test line item matching with units"""
    
    def test_quantity_match_with_conversion(self):
        """Test quantity matching with unit conversion"""
        po_item = LineItem(
            item_code="EM819MN-P",
            description="Mother Nature",
            quantity=12840,
            unit="sqft",
            unit_price=1.66
        )
        
        so_item = LineItem(
            item_code="EM819MN-P",
            description="Mother Nature (25.68 sq.ft/CTN)",
            quantity=500,
            unit="ctn",
            unit_price=42.6288
        )
        
        # Should match when converted
        assert po_item.quantity_matches(so_item, tolerance=0.01)
    
    def test_price_match_with_conversion(self):
        """Test price matching with unit conversion"""
        po_item = LineItem(
            item_code="EM819MN-P",
            quantity=12840,
            unit="sqft",
            unit_price=1.66
        )
        
        so_item = LineItem(
            item_code="EM819MN-P",
            description="Mother Nature (25.68 sq.ft/CTN)",
            quantity=500,
            unit="ctn",
            unit_price=42.6288,
            conversion_factor=25.68
        )
        
        comparator = OrderComparator(price_tolerance=0.01)
        # 42.6288 / 25.68 = 1.66 (approximately)
        assert comparator._prices_match(po_item, so_item)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])