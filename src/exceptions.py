"""
Custom exceptions for PO-SO Compare
"""


class POSOCompareError(Exception):
    """Base exception for PO-SO Compare application"""
    pass


class PDFParsingError(POSOCompareError):
    """Raised when PDF parsing fails"""
    pass


class DocumentExtractionError(POSOCompareError):
    """Raised when document data extraction fails"""
    pass


class ConfigurationError(POSOCompareError):
    """Raised when configuration loading or validation fails"""
    pass


class ComparisonError(POSOCompareError):
    """Raised when document comparison fails"""
    pass


class ReportGenerationError(POSOCompareError):
    """Raised when report generation fails"""
    pass