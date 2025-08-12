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
from document_models import PurchaseOrder, SalesOrder, LineItem
from comparator import OrderComparator
from reporter import Reporter


console = Console()


def parse_po(file_path: str) -> PurchaseOrder:
    """Parse Purchase Order from PDF"""
    parser = PDFParser(file_path)
    
    # Extract order information
    order_info = parser.extract_order_info()
    
    po = PurchaseOrder(
        document_number=order_info.get('order_number', 'Unknown'),
        vendor_name=order_info.get('vendor', ''),
    )
    
    # Extract line items
    line_items_data = parser.extract_line_items()
    for item_data in line_items_data:
        line_item = LineItem(
            item_code=item_data.get('item'),
            description=item_data.get('description', ''),
            quantity=float(item_data.get('quantity', 0)),
            unit_price=float(item_data.get('price', 0)),
            total_price=float(item_data.get('total', 0))
        )
        po.add_line_item(line_item)
    
    return po


def parse_so(file_path: str) -> SalesOrder:
    """Parse Sales Order from PDF"""
    parser = PDFParser(file_path)
    
    # Extract order information
    order_info = parser.extract_order_info()
    
    so = SalesOrder(
        document_number=order_info.get('order_number', 'Unknown'),
        customer_name=order_info.get('customer', ''),
    )
    
    # Extract line items
    line_items_data = parser.extract_line_items()
    for item_data in line_items_data:
        line_item = LineItem(
            item_code=item_data.get('item'),
            description=item_data.get('description', ''),
            quantity=float(item_data.get('quantity', 0)),
            unit_price=float(item_data.get('price', 0)),
            total_price=float(item_data.get('total', 0))
        )
        so.add_line_item(line_item)
    
    return so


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
@click.option('--quantity-tolerance', default=0.01, type=float,
              help='Acceptable quantity variance (default: 1%)')
@click.option('--price-tolerance', default=0.05, type=float,
              help='Acceptable price variance (default: 5%)')
@click.option('--description-threshold', default=0.85, type=float,
              help='Minimum similarity for description matching (default: 85%)')
@click.option('--detailed', '-d', is_flag=True, help='Show detailed comparison')
def compare(
    po_file: str,
    so_file: str,
    output: Optional[str],
    format: str,
    quantity_tolerance: float,
    price_tolerance: float,
    description_threshold: float,
    detailed: bool
):
    """Compare a Purchase Order with a Sales Order"""
    
    console.print(f"\n[bold blue]Comparing documents...[/bold blue]")
    console.print(f"PO: {po_file}")
    console.print(f"SO: {so_file}\n")
    
    try:
        # Parse documents
        with console.status("Parsing Purchase Order..."):
            po = parse_po(po_file)
            console.print(f"[green]✓[/green] Parsed PO: {po.document_number} ({len(po.line_items)} items)")
        
        with console.status("Parsing Sales Order..."):
            so = parse_so(so_file)
            console.print(f"[green]✓[/green] Parsed SO: {so.document_number} ({len(so.line_items)} items)")
        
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
            console.print("\n[yellow]⚠️ Discrepancies found![/yellow]")
            sys.exit(1)
        else:
            console.print("\n[green]✅ All items match perfectly![/green]")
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