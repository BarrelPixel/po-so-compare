"""
Tests for the Comparator module
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

import pytest
from document_models import LineItem, PurchaseOrder, SalesOrder
from comparator import OrderComparator


class TestLineItem:
    """Test LineItem class"""
    
    def test_line_item_creation(self):
        """Test creating a line item"""
        item = LineItem(
            item_code="SKU001",
            description="Test Product",
            quantity=10,
            unit_price=25.50
        )
        
        assert item.item_code == "SKU001"
        assert item.quantity == 10
        assert item.unit_price == 25.50
        assert item.total_price == 255.0
    
    def test_matches_code(self):
        """Test item code matching"""
        item1 = LineItem(item_code="SKU001")
        item2 = LineItem(item_code="sku001")  # Different case
        item3 = LineItem(item_code="SKU002")
        
        assert item1.matches_code(item2)
        assert not item1.matches_code(item3)
    
    def test_quantity_matches(self):
        """Test quantity matching with tolerance"""
        item1 = LineItem(quantity=100)
        item2 = LineItem(quantity=101)  # 1% difference
        item3 = LineItem(quantity=110)  # 10% difference
        
        assert item1.quantity_matches(item2, tolerance=0.02)
        assert not item1.quantity_matches(item3, tolerance=0.05)


class TestOrderComparator:
    """Test OrderComparator class"""
    
    @pytest.fixture
    def sample_po(self):
        """Create sample Purchase Order"""
        po = PurchaseOrder(document_number="PO-001")
        po.add_line_item(LineItem(
            item_code="SKU001",
            description="Widget A",
            quantity=100,
            unit_price=10.00
        ))
        po.add_line_item(LineItem(
            item_code="SKU002",
            description="Widget B",
            quantity=50,
            unit_price=20.00
        ))
        return po
    
    @pytest.fixture
    def matching_so(self):
        """Create matching Sales Order"""
        so = SalesOrder(document_number="SO-001")
        so.add_line_item(LineItem(
            item_code="SKU001",
            description="Widget A",
            quantity=100,
            unit_price=10.00
        ))
        so.add_line_item(LineItem(
            item_code="SKU002",
            description="Widget B",
            quantity=50,
            unit_price=20.00
        ))
        return so
    
    @pytest.fixture
    def mismatched_so(self):
        """Create Sales Order with mismatches"""
        so = SalesOrder(document_number="SO-002")
        so.add_line_item(LineItem(
            item_code="SKU001",
            description="Widget A",
            quantity=95,  # Quantity mismatch
            unit_price=10.00
        ))
        so.add_line_item(LineItem(
            item_code="SKU003",  # Different SKU
            description="Widget C",
            quantity=50,
            unit_price=20.00
        ))
        return so
    
    def test_perfect_match(self, sample_po, matching_so):
        """Test comparison with perfect match"""
        comparator = OrderComparator()
        result = comparator.compare(sample_po, matching_so)
        
        assert len(result.matched_items) == 2
        assert len(result.quantity_mismatches) == 0
        assert len(result.unmatched_po_items) == 0
        assert len(result.unmatched_so_items) == 0
        assert result.match_percentage == 100.0
    
    def test_quantity_mismatch(self, sample_po, mismatched_so):
        """Test comparison with quantity mismatch"""
        comparator = OrderComparator(quantity_tolerance=0.01)
        result = comparator.compare(sample_po, mismatched_so)
        
        assert len(result.quantity_mismatches) == 1
        assert result.has_discrepancies
    
    def test_unmatched_items(self, sample_po, mismatched_so):
        """Test comparison with unmatched items"""
        comparator = OrderComparator()
        result = comparator.compare(sample_po, mismatched_so)
        
        assert len(result.unmatched_po_items) == 1
        assert len(result.unmatched_so_items) == 1
        assert result.unmatched_po_items[0].item_code == "SKU002"
        assert result.unmatched_so_items[0].item_code == "SKU003"
    
    def test_comparison_summary(self, sample_po, mismatched_so):
        """Test comparison summary generation"""
        comparator = OrderComparator()
        result = comparator.compare(sample_po, mismatched_so)
        summary = result.get_summary()
        
        assert summary['po_number'] == "PO-001"
        assert summary['so_number'] == "SO-002"
        assert summary['has_discrepancies'] == True
        assert 'match_percentage' in summary


if __name__ == "__main__":
    pytest.main([__file__, "-v"])