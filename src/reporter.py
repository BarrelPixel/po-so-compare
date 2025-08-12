"""
Reporter Module
Generate comparison reports in various formats
"""

import json
from pathlib import Path
from typing import Optional
from datetime import datetime

import pandas as pd
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.text import Text

from document_models import ComparisonResult, LineItem


class Reporter:
    """Generate reports from comparison results"""
    
    def __init__(self):
        self.console = Console()
    
    def print_summary(self, result: ComparisonResult):
        """
        Print comparison summary to console
        
        Args:
            result: ComparisonResult object
        """
        summary = result.get_summary()
        
        # Create summary panel
        summary_text = Text()
        summary_text.append(f"PO: {summary['po_number']}", style="bold cyan")
        summary_text.append(" vs ", style="white")
        summary_text.append(f"SO: {summary['so_number']}\n", style="bold cyan")
        summary_text.append(f"Match Rate: {summary['match_percentage']:.1f}%\n", 
                          style="bold green" if summary['match_percentage'] >= 90 else "bold yellow")
        
        self.console.print(Panel(summary_text, title="Comparison Summary", border_style="blue"))
        
        # Create results table
        table = Table(title="Detailed Results")
        table.add_column("Category", style="cyan", no_wrap=True)
        table.add_column("Count", justify="right")
        table.add_column("Status", justify="center")
        
        table.add_row(
            "Perfect Matches", 
            str(summary['perfect_matches']),
            "✅" if summary['perfect_matches'] > 0 else "➖"
        )
        
        table.add_row(
            "Quantity Mismatches",
            str(summary['quantity_mismatches']),
            "⚠️" if summary['quantity_mismatches'] > 0 else "✅"
        )
        
        table.add_row(
            "Price Mismatches",
            str(summary['price_mismatches']),
            "⚠️" if summary['price_mismatches'] > 0 else "✅"
        )
        
        table.add_row(
            "Unmatched PO Items",
            str(summary['unmatched_po_items']),
            "❌" if summary['unmatched_po_items'] > 0 else "✅"
        )
        
        table.add_row(
            "Unmatched SO Items",
            str(summary['unmatched_so_items']),
            "❌" if summary['unmatched_so_items'] > 0 else "✅"
        )
        
        self.console.print(table)
    
    def print_details(self, result: ComparisonResult):
        """
        Print detailed comparison results
        
        Args:
            result: ComparisonResult object
        """
        # Print perfect matches
        if result.matched_items:
            self.console.print("\n[bold green]✅ Perfect Matches:[/bold green]")
            for po_item, so_item in result.matched_items:
                self.console.print(f"  • {po_item.item_code or po_item.description}: {po_item.quantity} units")
        
        # Print quantity mismatches
        if result.quantity_mismatches:
            self.console.print("\n[bold yellow]⚠️ Quantity Mismatches:[/bold yellow]")
            for po_item, so_item in result.quantity_mismatches:
                self.console.print(
                    f"  • {po_item.item_code or po_item.description}: "
                    f"PO={po_item.quantity}, SO={so_item.quantity}"
                )
        
        # Print price mismatches
        if result.price_mismatches:
            self.console.print("\n[bold yellow]⚠️ Price Mismatches:[/bold yellow]")
            for po_item, so_item in result.price_mismatches:
                self.console.print(
                    f"  • {po_item.item_code or po_item.description}: "
                    f"PO=${po_item.unit_price:.2f}, SO=${so_item.unit_price:.2f}"
                )
        
        # Print unmatched items
        if result.unmatched_po_items:
            self.console.print("\n[bold red]❌ Unmatched PO Items:[/bold red]")
            for item in result.unmatched_po_items:
                self.console.print(f"  • {item.item_code or item.description}: {item.quantity} units")
        
        if result.unmatched_so_items:
            self.console.print("\n[bold red]❌ Unmatched SO Items:[/bold red]")
            for item in result.unmatched_so_items:
                self.console.print(f"  • {item.item_code or item.description}: {item.quantity} units")
    
    def export_to_excel(self, result: ComparisonResult, output_path: str):
        """
        Export comparison results to Excel
        
        Args:
            result: ComparisonResult object
            output_path: Path to output Excel file
        """
        output_path = Path(output_path)
        
        with pd.ExcelWriter(output_path, engine='xlsxwriter') as writer:
            # Summary sheet
            summary_df = pd.DataFrame([result.get_summary()])
            summary_df.to_excel(writer, sheet_name='Summary', index=False)
            
            # Perfect matches sheet
            if result.matched_items:
                matches_data = []
                for po_item, so_item in result.matched_items:
                    matches_data.append({
                        'Item Code': po_item.item_code,
                        'Description': po_item.description,
                        'PO Quantity': po_item.quantity,
                        'SO Quantity': so_item.quantity,
                        'PO Price': po_item.unit_price,
                        'SO Price': so_item.unit_price,
                        'Status': 'Matched'
                    })
                matches_df = pd.DataFrame(matches_data)
                matches_df.to_excel(writer, sheet_name='Matched Items', index=False)
            
            # Mismatches sheet
            mismatches_data = []
            
            for po_item, so_item in result.quantity_mismatches:
                mismatches_data.append({
                    'Type': 'Quantity Mismatch',
                    'Item Code': po_item.item_code,
                    'Description': po_item.description,
                    'PO Value': po_item.quantity,
                    'SO Value': so_item.quantity,
                    'Difference': po_item.quantity - so_item.quantity
                })
            
            for po_item, so_item in result.price_mismatches:
                mismatches_data.append({
                    'Type': 'Price Mismatch',
                    'Item Code': po_item.item_code,
                    'Description': po_item.description,
                    'PO Value': po_item.unit_price,
                    'SO Value': so_item.unit_price,
                    'Difference': po_item.unit_price - so_item.unit_price
                })
            
            if mismatches_data:
                mismatches_df = pd.DataFrame(mismatches_data)
                mismatches_df.to_excel(writer, sheet_name='Mismatches', index=False)
            
            # Unmatched items sheet
            unmatched_data = []
            
            for item in result.unmatched_po_items:
                unmatched_data.append({
                    'Source': 'PO',
                    'Item Code': item.item_code,
                    'Description': item.description,
                    'Quantity': item.quantity,
                    'Price': item.unit_price
                })
            
            for item in result.unmatched_so_items:
                unmatched_data.append({
                    'Source': 'SO',
                    'Item Code': item.item_code,
                    'Description': item.description,
                    'Quantity': item.quantity,
                    'Price': item.unit_price
                })
            
            if unmatched_data:
                unmatched_df = pd.DataFrame(unmatched_data)
                unmatched_df.to_excel(writer, sheet_name='Unmatched Items', index=False)
        
        self.console.print(f"\n[green]✅ Report exported to: {output_path}[/green]")
    
    def export_to_json(self, result: ComparisonResult, output_path: str):
        """
        Export comparison results to JSON
        
        Args:
            result: ComparisonResult object
            output_path: Path to output JSON file
        """
        output_path = Path(output_path)
        
        # Convert result to dictionary
        export_data = {
            'summary': result.get_summary(),
            'timestamp': datetime.now().isoformat(),
            'matched_items': [
                {
                    'po_item': self._item_to_dict(po_item),
                    'so_item': self._item_to_dict(so_item)
                }
                for po_item, so_item in result.matched_items
            ],
            'quantity_mismatches': [
                {
                    'po_item': self._item_to_dict(po_item),
                    'so_item': self._item_to_dict(so_item)
                }
                for po_item, so_item in result.quantity_mismatches
            ],
            'price_mismatches': [
                {
                    'po_item': self._item_to_dict(po_item),
                    'so_item': self._item_to_dict(so_item)
                }
                for po_item, so_item in result.price_mismatches
            ],
            'unmatched_po_items': [
                self._item_to_dict(item) for item in result.unmatched_po_items
            ],
            'unmatched_so_items': [
                self._item_to_dict(item) for item in result.unmatched_so_items
            ]
        }
        
        with open(output_path, 'w') as f:
            json.dump(export_data, f, indent=2)
        
        self.console.print(f"\n[green]✅ Report exported to: {output_path}[/green]")
    
    def _item_to_dict(self, item: LineItem) -> dict:
        """Convert LineItem to dictionary"""
        return {
            'item_code': item.item_code,
            'description': item.description,
            'quantity': item.quantity,
            'unit': item.unit,
            'unit_price': item.unit_price,
            'total_price': item.total_price
        }