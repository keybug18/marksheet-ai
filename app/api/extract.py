from fastapi import APIRouter, UploadFile, File, HTTPException
from app.utils.file_handler import validate_file
from app.core.ocr import extract_text
from app.core.llm import structure_text
import traceback

router = APIRouter()

@router.post("/extract")
async def extract_marksheet(file: UploadFile = File(...)):
    """
    Extract structured data from marksheet (image or PDF).
    
    Returns:
        JSON with extracted fields and confidence scores
    """
    try:
        # Read file content
        content = await file.read()
        
        # Validate file
        try:
            validate_file(file.filename, len(content))
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e))

        # Determine file type
        file_type = "pdf" if file.filename.lower().endswith(".pdf") else "image"

        # Extract text using OCR
        try:
            text = extract_text(content, file_type)
        except Exception as e:
            raise HTTPException(
                status_code=500, 
                detail=f"OCR extraction failed: {str(e)}"
            )
        
        if not text or not text.strip():
            raise HTTPException(
                status_code=400, 
                detail="No text could be extracted from the file. Please ensure the image/PDF is clear and contains text."
            )

        # Structure text using LLM
        try:
            data = structure_text(text)
        except ValueError as e:
            raise HTTPException(
                status_code=500,
                detail=f"Failed to structure extracted text: {str(e)}"
            )
        except Exception as e:
            raise HTTPException(
                status_code=500,
                detail=f"Unexpected error during text structuring: {str(e)}"
            )
        
        return {
            "status": "success",
            "data": data
        }
        
    except HTTPException:
        raise
    except Exception as e:
        # Log the full traceback for debugging
        print(f"Unexpected error: {traceback.format_exc()}")
        raise HTTPException(
            status_code=500,
            detail=f"An unexpected error occurred: {str(e)}"
        )