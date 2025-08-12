"""
Main CLI Application
Entry point for PO-SO comparison tool
"""

import sys
from pathlib import Path
from typing import Optional

import click
from rich.console import Console

from pdf_parser import PDFParser
from document_models import PurchaseOrder, SalesOrder, LineItem, OrderDocument
from comparator import OrderComparator
from reporter import Reporter
from exceptions import DocumentExtractionError
from utils import safe_float_conversion, validate_file_path
from logger import setup_logger, setup_application_logging
from typing import Union

console = Console()
logger = setup_logger('main')


def parse_document(file_path: str, document_type: str = 'AUTO') -> OrderDocument:
    """
    Parse document from PDF with automatic type detection
    
    Args:
        file_path: Path to PDF file
        document_type: Document type ('PO', 'SO', or 'AUTO' for automatic detection)
    
    Returns:
        Parsed document (PurchaseOrder or SalesOrder)
    
    Raises:
        DocumentExtractionError: If parsing fails
    """
    try:
        # Validate file path
        file_path = validate_file_path(file_path)
        logger.info(f"Parsing document: {file_path}")
        
        # Initialize parser
        parser = PDFParser(str(file_path))
        
        # Auto-detect document type if needed
        if document_type == 'AUTO':
            detected_type = parser.detect_document_type()
            document_type = 'PO' if detected_type == 'PO' else 'SO'
            logger.info(f"Auto-detected document type: {document_type}")
        
        # Extract order information
        order_info = parser.extract_order_info()
        
        # Create appropriate document type
        if document_type.upper() == 'PO':
            document = PurchaseOrder(
                document_number=order_info.get('order_number', 'Unknown'),
                vendor_name=order_info.get('vendor', ''),
            )
        else:
            document = SalesOrder(
                document_number=order_info.get('order_number', 'Unknown'),
                customer_name=order_info.get('customer', ''),
            )
        
        # Extract and add line items
        line_items_data = parser.extract_line_items()
        logger.debug(f"Extracted {len(line_items_data)} line items")
        
        for item_data in line_items_data:
            line_item = LineItem(
                item_code=item_data.get('item', ''),
                description=item_data.get('description', ''),
                quantity=safe_float_conversion(item_data.get('quantity', 0)),
                unit=item_data.get('unit', 'pcs'),
                unit_price=safe_float_conversion(item_data.get('price', 0)),
                total_price=safe_float_conversion(item_data.get('total', 0))
            )
            document.add_line_item(line_item)
        
        logger.info(f"Successfully parsed {document_type}: {document.document_number} with {len(document.line_items)} items")
        return document
        
    except Exception as e:
        logger.error(f"Failed to parse document {file_path}: {e}")
        raise DocumentExtractionError(f"Failed to parse document: {e}")


def parse_po(file_path: str) -> PurchaseOrder:
    """Parse Purchase Order from PDF (backward compatibility)"""
    return parse_document(file_path, 'PO')


def parse_so(file_path: str) -> SalesOrder:
    """Parse Sales Order from PDF (backward compatibility)"""
    return parse_document(file_path, 'SO')


@click.group()
def cli():
    """PO-SO Compare: Purchase Order and Sales Order comparison tool"""
    pass


@cli.command()
@click.argument('po_file', type=click.Path(exists=True))
@click.argument('so_file', type=click.Path(exists=True))
@click.option('--output', '-o', help='Output file path for report')
@click.option('--format', '-f', type=click.Choice(['console', 'excel', 'json']), 
              default='console', help='Output format')
@click.option('--quantity-tolerance', default=0.005, type=float,
              help='Acceptable quantity variance (default: 0.5%)')
@click.option('--price-tolerance', default=0.05, type=float,
              help='Acceptable price variance (default: 5%)')
@click.option('--description-threshold', default=0.85, type=float,
              help='Minimum similarity for description matching (default: 85%)')
@click.option('--detailed', '-d', is_flag=True, help='Show detailed comparison')
@click.option('--debug', is_flag=True, help='Enable debug logging')
@click.option('--log-dir', default='logs', help='Directory for log files')
def compare(
    po_file: str,
    so_file: str,
    output: Optional[str],
    format: str,
    quantity_tolerance: float,
    price_tolerance: float,
    description_threshold: float,
    detailed: bool,
    debug: bool,
    log_dir: str
):
    """Compare a Purchase Order with a Sales Order"""
    
    # Setup logging if debug mode
    if debug:
        setup_application_logging(log_dir, debug=True)
        logger.info("Debug logging enabled")
    
    console.print(f"\n[bold blue]Comparing documents...[/bold blue]")
    console.print(f"PO: {po_file}")
    console.print(f"SO: {so_file}\n")
    
    try:
        # Parse documents
        with console.status("Parsing Purchase Order..."):
            po = parse_po(po_file)
            console.print(f"[green]OK[/green] Parsed PO: {po.document_number} ({len(po.line_items)} items)")
        
        with console.status("Parsing Sales Order..."):
            so = parse_so(so_file)
            console.print(f"[green]OK[/green] Parsed SO: {so.document_number} ({len(so.line_items)} items)")
        
        # Compare documents
        with console.status("Comparing documents..."):
            comparator = OrderComparator(
                quantity_tolerance=quantity_tolerance,
                price_tolerance=price_tolerance,
                description_threshold=description_threshold
            )
            result = comparator.compare(po, so)
        
        # Generate report
        reporter = Reporter()
        
        if format == 'console' or not output:
            reporter.print_summary(result)
            if detailed:
                reporter.print_details(result)
        
        if output:
            if format == 'excel' or output.endswith('.xlsx'):
                reporter.export_to_excel(result, output)
            elif format == 'json' or output.endswith('.json'):
                reporter.export_to_json(result, output)
        
        # Exit with appropriate code
        if result.has_discrepancies:
            console.print("\n[yellow]WARNING: Discrepancies found![/yellow]")
            sys.exit(1)
        else:
            console.print("\n[green]SUCCESS: All items match perfectly![/green]")
            sys.exit(0)
    
    except FileNotFoundError as e:
        console.print(f"[red]Error: {e}[/red]")
        sys.exit(1)
    except Exception as e:
        console.print(f"[red]Error processing documents: {e}[/red]")
        sys.exit(1)


@cli.command()
def version():
    """Show version information"""
    from __init__ import __version__
    console.print(f"PO-SO Compare version {__version__}")


if __name__ == '__main__':
    cli()