"""
Confidence Scoring Module

This module provides utilities for calculating and normalizing confidence scores
for extracted marksheet fields.

CONFIDENCE SCORING METHODOLOGY:

The confidence score (0-1 range) represents how certain we are about an extracted field.
It is calculated based on multiple factors:

1. PRIMARY SCORING (Done by LLM):
   - Label Clarity (40%): Is the field properly labeled? (e.g., "Name:", "Roll No:")
   - Text Quality (30%): Is the text clear, no OCR artifacts?
   - Format Consistency (20%): Does the value match expected format? (dates, numbers)
   - Contextual Validation (10%): Does it make sense in context?

2. SCORE RANGES:
   - 0.9 - 1.0: Perfect extraction with clear label and clean text
   - 0.7 - 0.89: Good extraction but minor issues (formatting, unclear label)
   - 0.5 - 0.69: Moderate confidence (inferred from context, no label)
   - 0.3 - 0.49: Low confidence (partial match, uncertain)
   - 0.0 - 0.29: Very low confidence or field not found

3. POST-PROCESSING RULES:
   - Empty values automatically get confidence ≤ 0.2
   - Confidence scores are normalized to [0, 1] range
   - Scores are rounded to 2 decimal places for consistency

4. VALIDATION FACTORS:
   - Name fields: Should contain alphabets, proper case
   - Dates: Should match common date formats
   - Numbers (marks, roll no): Should be numeric
   - Grades: Should match standard grading patterns (A+, B, etc.)
"""

import re
from datetime import datetime
from typing import Optional


def normalize_confidence(score: float) -> float:
    """
    Normalize confidence score to [0, 1] range.
    
    Args:
        score: Raw confidence score
        
    Returns:
        Normalized score between 0.0 and 1.0
    """
    return round(min(max(score, 0.0), 1.0), 2)


def calculate_confidence(value: str, field_type: str = "general") -> float:
    """
    Calculate confidence score for an extracted field based on value characteristics.
    
    Args:
        value: Extracted field value
        field_type: Type of field (name, date, number, grade, etc.)
        
    Returns:
        Confidence score between 0.0 and 1.0
    """
    if not value or not value.strip():
        return 0.0
    
    base_confidence = 0.5  # Start with moderate confidence
    
    # Adjust based on field type
    if field_type == "name":
        base_confidence = validate_name(value)
    elif field_type == "date":
        base_confidence = validate_date(value)
    elif field_type == "number":
        base_confidence = validate_number(value)
    elif field_type == "grade":
        base_confidence = validate_grade(value)
    
    # General quality checks
    if len(value.strip()) < 2:
        base_confidence *= 0.7
    
    # Check for common OCR artifacts
    if has_ocr_artifacts(value):
        base_confidence *= 0.8
    
    return normalize_confidence(base_confidence)


def validate_name(value: str) -> float:
    """Validate name field and return confidence."""
    # Names should primarily contain alphabets
    alpha_ratio = sum(c.isalpha() or c.isspace() for c in value) / len(value)
    
    if alpha_ratio > 0.9:
        return 0.85
    elif alpha_ratio > 0.7:
        return 0.65
    else:
        return 0.40


def validate_date(value: str) -> float:
    """Validate date field and return confidence."""
    date_patterns = [
        r'\d{2}[-/]\d{2}[-/]\d{4}',  # DD-MM-YYYY or DD/MM/YYYY
        r'\d{4}[-/]\d{2}[-/]\d{2}',  # YYYY-MM-DD
        r'\d{2}[-/]\d{2}[-/]\d{2}',  # DD-MM-YY
    ]
    
    for pattern in date_patterns:
        if re.search(pattern, value):
            return 0.90
    
    # Try parsing with common formats
    common_formats = ['%d-%m-%Y', '%d/%m/%Y', '%Y-%m-%d', '%d.%m.%Y']
    for fmt in common_formats:
        try:
            datetime.strptime(value.strip(), fmt)
            return 0.85
        except:
            continue
    
    return 0.30


def validate_number(value: str) -> float:
    """Validate numeric field and return confidence."""
    # Remove common separators
    cleaned = value.replace(',', '').replace(' ', '').strip()
    
    try:
        float(cleaned)
        return 0.90
    except:
        # Check if mostly numeric
        digit_ratio = sum(c.isdigit() for c in value) / len(value)
        if digit_ratio > 0.7:
            return 0.60
        return 0.30


def validate_grade(value: str) -> float:
    """Validate grade field and return confidence."""
    # Common grade patterns
    grade_patterns = [
        r'^[A-F][+\-]?$',  # A+, B-, C, etc.
        r'^[O]$',  # O for Outstanding
        r'^\d+\.?\d*$',  # Numeric grades
        r'^(Pass|Fail|PASS|FAIL)$',  # Pass/Fail
    ]
    
    for pattern in grade_patterns:
        if re.match(pattern, value.strip(), re.IGNORECASE):
            return 0.85
    
    return 0.40


def has_ocr_artifacts(value: str) -> bool:
    """Check if value contains common OCR artifacts."""
    artifacts = ['|', '~', '`', '§', '°', '¬', '¦']
    return any(artifact in value for artifact in artifacts)


def adjust_confidence_by_context(
    confidence: float, 
    has_label: bool = False,
    text_quality: str = "medium"
) -> float:
    """
    Adjust confidence based on contextual factors.
    
    Args:
        confidence: Base confidence score
        has_label: Whether the field had a clear label
        text_quality: Quality of OCR text ("high", "medium", "low")
    
    Returns:
        Adjusted confidence score
    """
    # Boost if clear label present
    if has_label:
        confidence = min(confidence + 0.15, 1.0)
    
    # Adjust based on text quality
    quality_multipliers = {
        "high": 1.1,
        "medium": 1.0,
        "low": 0.8
    }
    confidence *= quality_multipliers.get(text_quality, 1.0)
    
    return normalize_confidence(confidence)