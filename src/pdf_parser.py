"""
PDF Parser Module
Handles extraction of data from PDF documents
"""

import re
from typing import Dict, List, Optional, Any
from pathlib import Path

import pdfplumber
import pandas as pd


class PDFParser:
    """Extract structured data from PDF documents"""
    
    def __init__(self, file_path: str):
        """
        Initialize PDF parser with file path
        
        Args:
            file_path: Path to PDF file
        """
        self.file_path = Path(file_path)
        if not self.file_path.exists():
            raise FileNotFoundError(f"PDF file not found: {file_path}")
        
    def extract_text(self) -> str:
        """
        Extract all text from PDF
        
        Returns:
            Combined text from all pages
        """
        text = ""
        with pdfplumber.open(self.file_path) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text += page_text + "\n"
        return text
    
    def extract_tables(self) -> List[pd.DataFrame]:
        """
        Extract tables from PDF
        
        Returns:
            List of DataFrames containing table data
        """
        tables = []
        with pdfplumber.open(self.file_path) as pdf:
            for page in pdf.pages:
                page_tables = page.extract_tables()
                for table in page_tables:
                    if table:
                        df = pd.DataFrame(table[1:], columns=table[0])
                        tables.append(df)
        return tables
    
    def extract_order_info(self) -> Dict[str, Any]:
        """
        Extract order information from PDF
        
        Returns:
            Dictionary containing order details
        """
        text = self.extract_text()
        order_info = {}
        
        # Common patterns for order information
        patterns = {
            'order_number': r'(?:PO|SO|Order)[\s:#]*([A-Z0-9\-]+)',
            'date': r'(?:Date)[\s:]*(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})',
            'total': r'(?:Total)[\s:]*\$?([\d,]+\.?\d*)',
            'customer': r'(?:Customer|Bill To)[\s:]*([^\n]+)',
            'vendor': r'(?:Vendor|Supplier)[\s:]*([^\n]+)',
        }
        
        for field, pattern in patterns.items():
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                order_info[field] = match.group(1).strip()
        
        return order_info
    
    def extract_line_items(self) -> List[Dict[str, Any]]:
        """
        Extract line items from PDF
        
        Returns:
            List of dictionaries containing line item details
        """
        tables = self.extract_tables()
        line_items = []
        
        if not tables:
            # Fallback to text extraction if no tables found
            return self._extract_line_items_from_text()
        
        # Process the first table that looks like line items
        for table in tables:
            if self._is_line_item_table(table):
                line_items = self._process_line_item_table(table)
                break
        
        return line_items
    
    def _is_line_item_table(self, df: pd.DataFrame) -> bool:
        """Check if DataFrame contains line items"""
        # Look for common column headers
        common_headers = ['item', 'sku', 'description', 'quantity', 'qty', 'price', 'total']
        columns_lower = [col.lower() if col else '' for col in df.columns]
        
        matches = sum(1 for header in common_headers if any(header in col for col in columns_lower))
        return matches >= 2
    
    def _process_line_item_table(self, df: pd.DataFrame) -> List[Dict[str, Any]]:
        """Process DataFrame to extract line items"""
        line_items = []
        
        # Normalize column names
        column_mapping = {
            'item': ['item', 'sku', 'part', 'code', 'product'],
            'description': ['description', 'desc', 'name', 'product'],
            'quantity': ['quantity', 'qty', 'amount', 'units'],
            'price': ['price', 'unit price', 'cost', 'rate'],
            'total': ['total', 'amount', 'line total', 'extended']
        }
        
        normalized_columns = {}
        for standard_name, variations in column_mapping.items():
            for col in df.columns:
                if col and any(var in col.lower() for var in variations):
                    normalized_columns[col] = standard_name
                    break
        
        df = df.rename(columns=normalized_columns)
        
        # Extract line items
        for _, row in df.iterrows():
            item = {}
            for field in ['item', 'description', 'quantity', 'price', 'total']:
                if field in df.columns:
                    value = row[field]
                    if value and str(value).strip():
                        if field in ['quantity', 'price', 'total']:
                            # Clean numeric values
                            value = re.sub(r'[^\d.]', '', str(value))
                            try:
                                item[field] = float(value)
                            except ValueError:
                                item[field] = value
                        else:
                            item[field] = str(value).strip()
            
            if item and any(item.get(f) for f in ['item', 'description']):
                line_items.append(item)
        
        return line_items
    
    def _extract_line_items_from_text(self) -> List[Dict[str, Any]]:
        """Fallback method to extract line items from text"""
        # This is a simplified implementation
        # In production, this would need more sophisticated parsing
        return []