"""
File validation utilities for marksheet extraction API.
"""

ALLOWED_EXTENSIONS = {'.png', '.jpg', '.jpeg', '.pdf'}
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB in bytes


def validate_file(filename: str, size: int) -> None:
    """
    Validate uploaded file against size and format constraints.
    
    Args:
        filename: Name of the uploaded file
        size: Size of the file in bytes
        
    Raises:
        ValueError: If validation fails with descriptive error message
    """
    # Check file size
    if size > MAX_FILE_SIZE:
        size_mb = size / (1024 * 1024)
        raise ValueError(
            f"File size ({size_mb:.2f} MB) exceeds maximum allowed size of 10 MB"
        )
    
    # Check for empty file
    if size == 0:
        raise ValueError("Uploaded file is empty")
    
    # Check file extension
    if not filename:
        raise ValueError("Filename is missing")
    
    # Get file extension
    file_ext = None
    for ext in ALLOWED_EXTENSIONS:
        if filename.lower().endswith(ext):
            file_ext = ext
            break
    
    if file_ext is None:
        raise ValueError(
            f"Unsupported file format. Only PNG, JPG, JPEG, and PDF files are allowed. "
            f"Received: {filename}"
        )


def get_file_type(filename: str) -> str:
    """
    Determine file type from filename.
    
    Args:
        filename: Name of the file
        
    Returns:
        "pdf" or "image"
    """
    if filename.lower().endswith('.pdf'):
        return 'pdf'
    return 'image'


def format_file_size(size_bytes: int) -> str:
    """
    Format file size in human-readable format.
    
    Args:
        size_bytes: File size in bytes
        
    Returns:
        Formatted string (e.g., "2.5 MB")
    """
    if size_bytes < 1024:
        return f"{size_bytes} B"
    elif size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.2f} KB"
    else:
        return f"{size_bytes / (1024 * 1024):.2f} MB"