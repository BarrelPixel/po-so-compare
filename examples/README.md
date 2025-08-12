# Example PDFs for Testing

This directory contains example PDF files for testing the PO-SO comparison tool.

## Directory Structure

```
examples/
├── matched/          # PDFs where PO and SO match correctly
│   ├── PO_*.pdf     # Purchase Order files
│   └── SO_*.pdf     # Corresponding Sales Order files
│
└── mismatched/       # PDFs with intentional discrepancies
    ├── PO_*.pdf     # Purchase Order files
    └── SO_*.pdf     # Sales Order files with mismatches
```

## Matched Examples

Place PDF pairs in the `matched/` folder that should have:
- Matching SKUs/item codes
- Matching quantities
- Matching prices
- All items present in both documents

## Mismatched Examples

Place PDF pairs in the `mismatched/` folder that demonstrate:
- Quantity discrepancies
- Price variations
- Missing items in either PO or SO
- SKU/item code mismatches

## Usage

Test with matched PDFs:
```bash
python src/main.py compare examples/matched/PO_example.pdf examples/matched/SO_example.pdf
```

Test with mismatched PDFs:
```bash
python src/main.py compare examples/mismatched/PO_example.pdf examples/mismatched/SO_example.pdf --detailed
```

## Adding Your PDFs

1. Place your Purchase Order PDF in the appropriate folder (matched or mismatched)
2. Place the corresponding Sales Order PDF in the same folder
3. Use a naming convention like:
   - `PO_001.pdf` and `SO_001.pdf` for the first pair
   - `PO_002.pdf` and `SO_002.pdf` for the second pair
   - etc.

This helps identify which PO corresponds to which SO.