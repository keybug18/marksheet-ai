import os
os.environ["FLAGS_use_oneDNN"] = "0"  # Critical fix for PaddleOCR

from paddleocr import PaddleOCR
from pdf2image import convert_from_bytes
import numpy as np
import cv2
from typing import List

# Initialize PaddleOCR with optimal settings for document extraction
ocr = PaddleOCR(
    use_angle_cls=True,  # Enable angle classification for rotated text
    lang="en",           # English language
    use_gpu=False,       # Set to True if GPU available
    show_log=False       # Reduce console output
)


def extract_text(file_bytes: bytes, file_type: str) -> str:
    """
    Extract text from image or PDF file using OCR.
    
    Args:
        file_bytes: File content as bytes
        file_type: Type of file ("pdf" or "image")
        
    Returns:
        Extracted text as a single string
        
    Raises:
        ValueError: If file processing fails
    """
    images = []

    try:
        if file_type == "pdf":
            # Convert PDF pages to images
            pages = convert_from_bytes(file_bytes, dpi=300)  # Higher DPI for better quality
            for page in pages:
                images.append(np.array(page))
        else:
            # Process image file
            file_array = np.frombuffer(file_bytes, np.uint8)
            img = cv2.imdecode(file_array, cv2.IMREAD_COLOR)
            
            if img is None:
                raise ValueError("Invalid or corrupted image file")
            
            # Preprocess image for better OCR
            img = preprocess_image(img)
            images.append(img)
    
    except Exception as e:
        raise ValueError(f"Failed to process file: {str(e)}")

    if not images:
        raise ValueError("No images to process")

    # Extract text from all images
    full_text = []
    
    for idx, img in enumerate(images):
        try:
            result = ocr.ocr(img, cls=True)
            
            if not result or result[0] is None:
                print(f"Warning: No text detected in image/page {idx + 1}")
                continue

            # Extract text with spatial awareness (top to bottom, left to right)
            page_text = extract_structured_text(result[0])
            full_text.append(page_text)
            
        except Exception as e:
            print(f"Warning: OCR failed for image/page {idx + 1}: {str(e)}")
            continue

    if not full_text:
        raise ValueError("No text could be extracted from any page")

    return "\n\n".join(full_text)


def preprocess_image(img: np.ndarray) -> np.ndarray:
    """
    Preprocess image to improve OCR accuracy.
    
    Args:
        img: Input image as numpy array
        
    Returns:
        Preprocessed image
    """
    # Convert to grayscale
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    
    # Apply slight Gaussian blur to reduce noise
    blurred = cv2.GaussianBlur(gray, (3, 3), 0)
    
    # Adaptive thresholding for better text extraction
    processed = cv2.adaptiveThreshold(
        blurred,
        255,
        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY,
        11,
        2
    )
    
    # Convert back to BGR for PaddleOCR
    return cv2.cvtColor(processed, cv2.COLOR_GRAY2BGR)


def extract_structured_text(ocr_result: List) -> str:
    """
    Extract text from OCR result while preserving spatial structure.
    
    Args:
        ocr_result: OCR result from PaddleOCR
        
    Returns:
        Structured text with line breaks
    """
    if not ocr_result:
        return ""
    
    # Extract text with bounding boxes for sorting
    text_blocks = []
    
    for line in ocr_result:
        if len(line) < 2:
            continue
            
        bbox = line[0]  # Bounding box coordinates
        text_info = line[1]  # (text, confidence)
        
        if len(text_info) < 2:
            continue
        
        text = text_info[0]
        confidence = text_info[1]
        
        # Calculate vertical position (average Y coordinate)
        y_coords = [point[1] for point in bbox]
        avg_y = sum(y_coords) / len(y_coords)
        
        # Calculate horizontal position (average X coordinate)
        x_coords = [point[0] for point in bbox]
        avg_x = sum(x_coords) / len(x_coords)
        
        text_blocks.append({
            'text': text,
            'y': avg_y,
            'x': avg_x,
            'confidence': confidence
        })
    
    # Sort by Y coordinate (top to bottom), then X coordinate (left to right)
    text_blocks.sort(key=lambda b: (round(b['y'] / 10), b['x']))
    
    # Group lines that are vertically close (on the same line)
    lines = []
    current_line = []
    last_y = -1
    y_threshold = 15  # Pixels difference to consider same line
    
    for block in text_blocks:
        if last_y == -1 or abs(block['y'] - last_y) < y_threshold:
            current_line.append(block['text'])
            last_y = block['y']
        else:
            if current_line:
                lines.append(' '.join(current_line))
            current_line = [block['text']]
            last_y = block['y']
    
    # Add the last line
    if current_line:
        lines.append(' '.join(current_line))
    
    return '\n'.join(lines)