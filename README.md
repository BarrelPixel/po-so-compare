# PO-SO Compare

A Python-based tool for automatically comparing Purchase Orders (PO) and Sales Orders (SO) from PDF documents to identify discrepancies in quantities, prices, and line items.

## Features

- **PDF Parsing**: Extract structured data from both native and scanned PDFs
- **Intelligent Matching**: Match items by SKU or description using fuzzy matching
- **Comprehensive Comparison**: Detect quantity mismatches, price variations, and missing items
- **Multiple Output Formats**: Console, Excel, and JSON reports
- **Configurable Tolerances**: Set custom thresholds for quantity and price variations
- **CLI Interface**: Easy-to-use command-line interface
- **Batch Processing**: Process entire directories of POs and SOs with automatic pairing (Coming Soon)

## Installation

### Prerequisites

- Python 3.8 or higher
- pip package manager

### Setup

1. Clone the repository:
```bash
git clone https://github.com/BarrelPixel/po-so-compare.git
cd po-so-compare
```

2. Create a virtual environment:
```bash
python -m venv venv
# On Windows:
venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Install the package in development mode:
```bash
pip install -e .
```

## Usage

### Basic Comparison

Compare two PDF files and display results in console:

```bash
python src/main.py compare PO_document.pdf SO_document.pdf
```

### Export to Excel

Generate an Excel report with detailed comparison:

```bash
python src/main.py compare PO_document.pdf SO_document.pdf -o report.xlsx
```

### JSON Export

Export results as JSON for integration with other systems:

```bash
python src/main.py compare PO_document.pdf SO_document.pdf -f json -o report.json
```

### Advanced Options

Customize matching tolerances:

```bash
python src/main.py compare PO.pdf SO.pdf \
  --quantity-tolerance 0.02 \
  --price-tolerance 0.10 \
  --description-threshold 0.90 \
  --detailed
```

### Batch Processing (Coming Soon)

Process an entire directory of POs and SOs with automatic pairing:

```bash
# Scan directory and auto-match documents
python src/main.py batch ./documents --output batch_report.xlsx

# With specific patterns
python src/main.py batch ./documents \
  --po-pattern "PO*.pdf" \
  --so-pattern "SO*.pdf" \
  --output results.xlsx
```

The batch processor will:
1. Scan the directory for all PDF files
2. Automatically detect document types (PO vs SO)
3. Match POs with corresponding SOs using:
   - PO reference numbers found in SOs
   - Similar order totals and dates
   - Customer/vendor relationships
4. Process all matched pairs
5. Generate a consolidated Excel report with:
   - Summary statistics
   - Individual comparison results
   - List of unmatched documents

### Command Options

- `--output, -o`: Output file path for report
- `--format, -f`: Output format (console, excel, json)
- `--quantity-tolerance`: Acceptable quantity variance (default: 0.5%)
- `--price-tolerance`: Acceptable price variance (default: 5%)
- `--description-threshold`: Minimum similarity for description matching (default: 85%)
- `--detailed, -d`: Show detailed comparison in console
- `--debug`: Enable debug logging
- `--log-dir`: Directory for log files (default: logs)

## Project Structure

```
po-so-compare/
├── src/
│   ├── __init__.py
│   ├── pdf_parser.py       # PDF extraction logic
│   ├── document_models.py  # Data models for PO/SO
│   ├── comparator.py       # Comparison logic
│   ├── reporter.py         # Report generation
│   ├── config_manager.py   # Configuration management
│   ├── exceptions.py       # Custom exceptions
│   ├── logger.py          # Logging configuration
│   ├── utils.py           # Utility functions
│   └── main.py            # CLI interface
├── config/
│   └── conversions.yaml   # Unit conversions and settings
├── tests/
│   ├── __init__.py
│   ├── test_comparator.py # Unit tests
│   └── test_real_pdfs.py  # Integration tests
├── examples/
│   ├── matched/           # Example matched PO/SO pairs
│   └── mismatched/        # Example mismatched pairs
├── requirements.txt        # Python dependencies
├── setup.py               # Package configuration
├── LICENSE                # MIT License
├── PRD.md                 # Product Requirements Document
└── README.md              # This file
```

## Development

### Running Tests

Execute the test suite:

```bash
pytest tests/ -v
```

With coverage report:

```bash
pytest tests/ --cov=src --cov-report=html
```

### Code Formatting

Format code with Black:

```bash
black src/ tests/
```

### Linting

Check code quality:

```bash
flake8 src/ tests/
mypy src/
```

## How It Works

### Single Document Comparison
1. **PDF Parsing**: The tool extracts text and tables from PDF documents using `pdfplumber`
2. **Data Extraction**: Identifies order numbers, dates, and line items with quantities and prices
3. **Intelligent Matching**: Matches items between PO and SO using:
   - Exact SKU/product code matching
   - Fuzzy description matching for items without codes
4. **Comparison**: Identifies:
   - Perfect matches
   - Quantity discrepancies (with unit conversion support)
   - Price variations
   - Items present in only one document
5. **Reporting**: Generates comprehensive reports highlighting all findings

### Batch Processing (Directory Scanning)
1. **Directory Scan**: Recursively finds all PDF files in the specified directory
2. **Document Classification**: Automatically detects each file as PO or SO based on content
3. **Auto-Matching**: Pairs POs with SOs using:
   - PO reference numbers extracted from SO documents
   - Date proximity matching (orders within configurable time window)
   - Total amount similarity
   - Customer/vendor relationship mapping
4. **Bulk Processing**: Processes all matched pairs in parallel for efficiency
5. **Consolidated Reporting**: Creates a single Excel workbook with:
   - Summary dashboard showing overall statistics
   - Individual sheets for each comparison
   - Unmatched documents report
   - Processing log with confidence scores

## Troubleshooting

### Common Issues

1. **PDF not readable**: Ensure PDFs are not password-protected or corrupted
2. **Poor extraction quality**: For scanned PDFs, install OCR dependencies:
   ```bash
   pip install pytesseract pdf2image
   ```
3. **No tables detected**: Some PDFs may require custom parsing rules

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Acknowledgments

- Built with [pdfplumber](https://github.com/jsvine/pdfplumber) for PDF parsing
- Uses [rapidfuzz](https://github.com/maxbachmann/RapidFuzz) for fuzzy string matching
- CLI powered by [Click](https://click.palletsprojects.com/)
- Console output enhanced with [Rich](https://github.com/Textualize/rich)

## Contact

For questions or support, please open an issue on GitHub.