"""
PDF Parser Module
Handles extraction of data from PDF documents
"""

import re
from typing import Dict, List, Optional, Any, Tuple
from pathlib import Path

import pdfplumber
import pandas as pd
from config_manager import config_manager
from exceptions import PDFParsingError, DocumentExtractionError
from logger import setup_logger
from utils import validate_file_path, safe_float_conversion

# Setup logger for this module
logger = setup_logger('pdf_parser')


class PDFParser:
    """Extract structured data from PDF documents"""
    
    def __init__(self, file_path: str):
        """
        Initialize PDF parser with file path
        
        Args:
            file_path: Path to PDF file
        
        Raises:
            PDFParsingError: If file doesn't exist or cannot be opened
        """
        try:
            self.file_path = validate_file_path(file_path)
            logger.info(f"Initializing PDF parser for: {self.file_path}")
            
            # Get configuration from centralized manager
            self.config = {
                'field_mappings': config_manager.get('field_mappings', {}),
                'parsing': config_manager.get('parsing', {}),
                'unit_conversions': config_manager.get_unit_conversions()
            }
            
        except FileNotFoundError as e:
            logger.error(f"PDF file not found: {file_path}")
            raise PDFParsingError(f"PDF file not found: {file_path}")
        except Exception as e:
            logger.error(f"Failed to initialize PDF parser: {e}")
            raise PDFParsingError(f"Failed to initialize PDF parser: {e}")
        
    def extract_text(self) -> str:
        """
        Extract all text from PDF with error handling
        
        Returns:
            Combined text from all pages
        
        Raises:
            PDFParsingError: If text extraction fails
        """
        try:
            text = ""
            with pdfplumber.open(self.file_path) as pdf:
                logger.debug(f"Processing {len(pdf.pages)} pages")
                
                for page_num, page in enumerate(pdf.pages, 1):
                    try:
                        page_text = page.extract_text()
                        if page_text:
                            text += page_text + "\n"
                            logger.debug(f"Extracted {len(page_text)} characters from page {page_num}")
                    except Exception as e:
                        logger.warning(f"Failed to extract text from page {page_num}: {e}")
                        continue
            
            logger.info(f"Extracted total of {len(text)} characters from PDF")
            return text
            
        except Exception as e:
            logger.error(f"Failed to extract text from PDF: {e}")
            raise PDFParsingError(f"Failed to extract text from PDF: {e}")
    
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
        
        # Enhanced patterns for order information
        patterns = {
            'order_number': [
                r'P\.?O\.?\s*No\.?[\s:]*([A-Z0-9\-]+)',  # P.O. No.
                r'S\.?O\.?\s*No\.?[\s:]*([A-Z0-9\-]+)',  # S.O. No.
                r'(?:Purchase Order|Sales Order)[\s:#]*([A-Z0-9\-]+)',
                r'(?:PO|SO)[\s:#]*([A-Z0-9\-]+)'
            ],
            'date': [
                r'Date[\s:]*(\d{1,2}/\d{1,2}/\d{4})',
                r'Date[\s:]*(\d{1,2}-\d{1,2}-\d{4})',
                r'(\d{1,2}/\d{1,2}/\d{4})'
            ],
            'total': [
                r'Total[\s:]*\$([\d,]+\.\d{2})',
                r'\$([\d,]+\.\d{2})[\s]*$',  # Total at end of line
                r'Total[\s:]*([\d,]+\.\d{2})'
            ],
            'customer': [
                r'Name / Address[\s:]*([^\n]+)',
                r'Bill To[\s:]*([^\n]+)',
                r'Customer[\s:]*([^\n]+)'
            ],
            'vendor': [
                r'Vendor[\s:]*([^\n]+)',
                r'Supplier[\s:]*([^\n]+)',
                r'From[\s:]*([^\n]+)'
            ],
            'po_reference': [
                r'P\.?O\.?\s*No\.?[\s:]*([A-Z0-9\-]+)',
                r'Customer PO#[\s:]*([^\n]+)',
                r'PO Number[\s:]*([A-Z0-9\-]+)'
            ]
        }
        
        # Try multiple patterns for each field
        for field, pattern_list in patterns.items():
            if not isinstance(pattern_list, list):
                pattern_list = [pattern_list]
            
            for pattern in pattern_list:
                match = re.search(pattern, text, re.IGNORECASE | re.MULTILINE)
                if match:
                    order_info[field] = match.group(1).strip()
                    break
        
        # Determine document type
        if 'Purchase Order' in text:
            order_info['document_type'] = 'PO'
        elif 'Sales Order' in text:
            order_info['document_type'] = 'SO'
        
        return order_info
    
    def extract_line_items(self) -> List[Dict[str, Any]]:
        """
        Extract line items from PDF
        
        Returns:
            List of dictionaries containing line item details
        """
        tables = self.extract_tables()
        line_items = []
        
        # Try to find line items in tables first
        for table in tables:
            if self._is_line_item_table(table):
                line_items = self._process_line_item_table(table)
                if line_items:  # If we found items, use them
                    break
        
        # If no items found in tables, try text extraction
        if not line_items:
            line_items = self._extract_line_items_from_text()
        
        return line_items
    
    def _is_line_item_table(self, df: pd.DataFrame) -> bool:
        """Check if DataFrame contains line items"""
        # Look for common column headers
        common_headers = ['item', 'sku', 'description', 'quantity', 'qty', 'price', 'total', 'ordered', 'rate', 'amount']
        columns_lower = [col.lower() if col else '' for col in df.columns]
        
        # Also check row data for line item patterns
        has_header_match = sum(1 for header in common_headers if any(header in col for col in columns_lower)) >= 2
        
        # Check if the table has typical line item data (SKUs, prices, etc.)
        if not has_header_match and len(df) > 0:
            # Look for SKU patterns in first column
            first_col_vals = df.iloc[:, 0].astype(str)
            has_sku_pattern = any(re.match(r'^[A-Z0-9]+-[A-Z0-9]+', val) for val in first_col_vals if val and val != 'nan')
            
            # Look for numeric data in later columns
            has_numeric = False
            for col in df.columns[2:]:
                try:
                    numeric_vals = pd.to_numeric(df[col].astype(str).str.replace(',', ''), errors='coerce')
                    if numeric_vals.notna().any():
                        has_numeric = True
                        break
                except:
                    pass
            
            return has_sku_pattern and has_numeric
        
        return has_header_match
    
    def _process_line_item_table(self, df: pd.DataFrame) -> List[Dict[str, Any]]:
        """Process DataFrame to extract line items"""
        line_items = []
        
        # Normalize column names
        column_mapping = {
            'item': ['item', 'sku', 'part', 'code', 'product'],
            'description': ['description', 'desc', 'name', 'product'],
            'quantity': ['quantity', 'qty', 'amount', 'units', 'ordered'],
            'unit': ['u/m', 'uom', 'unit', 'units'],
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
            for field in ['item', 'description', 'quantity', 'unit', 'price', 'total']:
                if field in df.columns:
                    value = row[field]
                    if value and str(value).strip() and str(value).strip() != 'nan':
                        if field in ['quantity', 'price', 'total']:
                            # Clean numeric values - handle commas and currency
                            value_str = str(value).replace(',', '').replace('$', '')
                            # Extract numeric value
                            numeric_match = re.search(r'[\d.]+', value_str)
                            if numeric_match:
                                try:
                                    item[field] = float(numeric_match.group())
                                except ValueError:
                                    item[field] = value
                        elif field == 'item':
                            # Extract just the SKU part if it contains description
                            value_str = str(value).strip()
                            # Look for pattern like "EM819MN-P Mother Nature"
                            sku_match = re.match(r'^([A-Z0-9]+-[A-Z0-9]+)\s+(.+)$', value_str)
                            if sku_match:
                                item['item'] = sku_match.group(1)
                                # Add the extra part to description if not already there
                                if 'description' not in item or not item['description']:
                                    item['description'] = sku_match.group(2)
                            else:
                                item[field] = value_str
                        else:
                            item[field] = str(value).strip()
            
            # Skip empty rows or header rows
            if item and any(item.get(f) for f in ['item', 'description']):
                # Don't add if it looks like a header row
                if not (item.get('item', '').lower() in ['item', 'sku', 'product']):
                    line_items.append(item)
        
        return line_items
    
    def _extract_line_items_from_text(self) -> List[Dict[str, Any]]:
        """Fallback method to extract line items from text"""
        text = self.extract_text()
        line_items = []
        
        # Multiple patterns to try for different formats
        patterns = [
            # Pattern 1: EM819MN-P Mother Nature (25.68 sq.ft/CTN) 500 CTN 42.6288 21,314.40
            r'(EM[A-Z0-9]+\-[A-Z0-9]+)\s+([^(]+)\([^)]+\)\s+(\d+[,\d]*(?:\.\d+)?)\s+(\w+)\s+(\d+\.\d+)\s+(\d+[,\d]*\.\d+)',
            # Pattern 2: EM819MN-P Mother Nature... 12,840 sqft 1.66 21,314.40
            r'(EM[A-Z0-9]+\-[A-Z0-9]+)\s+([^\d]+?)\s+(\d+[,\d]*(?:\.\d+)?)\s+(\w+)\s+(\d+\.\d+)\s+(\d+[,\d]*\.\d+)',
            # Pattern 3: More flexible for items that start with known prefixes
            r'(EM\d+[A-Z]*\-[A-Z0-9]+)[^\d]*?(\d+[,\d]*(?:\.\d+)?)\s+(\w+)\s+(\d+\.\d+)\s+(\d+[,\d]*\.\d+)'
        ]
        
        for pattern in patterns:
            matches = list(re.finditer(pattern, text, re.MULTILINE))
            if matches:
                for match in matches:
                    if len(match.groups()) == 6:
                        item = {
                            'item': match.group(1).strip(),
                            'description': match.group(2).strip() if match.group(2) else '',
                            'quantity': float(match.group(3).replace(',', '')),
                            'unit': match.group(4).strip(),
                            'price': float(match.group(5)),
                            'total': float(match.group(6).replace(',', ''))
                        }
                    else:  # Pattern 3 with fewer groups
                        item = {
                            'item': match.group(1).strip(),
                            'description': '',  # Not captured in pattern 3
                            'quantity': float(match.group(2).replace(',', '')),
                            'unit': match.group(3).strip(),
                            'price': float(match.group(4)),
                            'total': float(match.group(5).replace(',', ''))
                        }
                    
                    # Try to enhance description from surrounding text if empty
                    if not item['description'] and item['item']:
                        # Look for description after SKU
                        desc_pattern = f"{re.escape(item['item'])}\\s+([^\\d(]+)"
                        desc_match = re.search(desc_pattern, text)
                        if desc_match:
                            item['description'] = desc_match.group(1).strip()
                    
                    line_items.append(item)
                
                # If we found items, stop trying other patterns
                if line_items:
                    break
        
        return line_items
    
    def detect_document_type(self) -> str:
        """Detect whether this is a PO or SO"""
        text = self.extract_text()
        
        if 'Purchase Order' in text or 'P.O.' in text:
            return 'PO'
        elif 'Sales Order' in text or 'S.O.' in text:
            return 'SO'
        else:
            return 'Unknown'