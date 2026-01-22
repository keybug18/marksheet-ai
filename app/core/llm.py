import json
import os
import re
import google.generativeai as genai
from app.utils.confidence import calculate_confidence

genai.configure(api_key=os.getenv("GOOGLE_API_KEY"))
model = genai.GenerativeModel("gemini-1.5-flash")

PROMPT = """
You are an AI system extracting information from an academic marksheet OCR text.

Extract ALL available information and return ONLY valid JSON matching this EXACT schema:

{
  "candidate_details": {
    "name": {"value": "", "confidence": 0.0},
    "father_name": {"value": "", "confidence": 0.0},
    "mother_name": {"value": "", "confidence": 0.0},
    "roll_number": {"value": "", "confidence": 0.0},
    "registration_number": {"value": "", "confidence": 0.0},
    "dob": {"value": "", "confidence": 0.0},
    "exam_year": {"value": "", "confidence": 0.0},
    "board": {"value": "", "confidence": 0.0},
    "institution": {"value": "", "confidence": 0.0}
  },
  "subjects": [
    {
      "subject": {"value": "", "confidence": 0.0},
      "max_marks": {"value": "", "confidence": 0.0},
      "obtained_marks": {"value": "", "confidence": 0.0},
      "grade": {"value": "", "confidence": 0.0}
    }
  ],
  "overall_result": {"value": "", "confidence": 0.0},
  "division": {"value": "", "confidence": 0.0},
  "percentage": {"value": "", "confidence": 0.0},
  "issue_date": {"value": "", "confidence": 0.0},
  "issue_place": {"value": "", "confidence": 0.0}
}

CONFIDENCE SCORING RULES:
- 0.9-1.0: Clearly printed, unambiguous field with proper label
- 0.7-0.89: Field found but formatting inconsistent or label unclear
- 0.5-0.69: Inferred from context, no explicit label
- 0.3-0.49: Uncertain extraction, partial match
- 0.0-0.29: Not found or highly uncertain

EXTRACTION RULES:
1. Look for common field labels: "Name", "Father's Name", "Mother's Name", "Roll No", "Reg No", "DOB", "Date of Birth", "Board", "University", "School", "College"
2. For subjects: Extract subject name, maximum marks/credits, obtained marks/credits, and grade (if present)
3. For result: Look for "Result", "Division", "Grade", "CGPA", "Percentage", "Pass/Fail"
4. For dates: Look for "Issue Date", "Date of Issue", "Issued on"
5. If a field is not found, set value to empty string ("") and confidence to 0.0
6. Return ONLY the JSON, no markdown formatting, no explanations

TEXT TO EXTRACT FROM:
"""

def structure_text(raw_text: str) -> dict:
    """
    Uses LLM to structure OCR text into JSON format with confidence scores.
    
    Confidence calculation approach:
    1. LLM provides initial confidence based on:
       - Field label clarity and presence
       - Text formatting consistency
       - Contextual validation
    2. Post-processing validates and normalizes scores
    """
    try:
        response = model.generate_content(PROMPT + raw_text)
        text = response.text.strip()

        # Remove markdown code blocks if present
        if "```" in text:
            # Extract JSON from code blocks
            json_match = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', text, re.DOTALL)
            if json_match:
                text = json_match.group(1)
            else:
                # Try to find JSON between first { and last }
                start = text.find('{')
                end = text.rfind('}')
                if start != -1 and end != -1:
                    text = text[start:end+1]

        # Parse JSON
        data = json.loads(text)
        
        # Post-process and validate confidence scores
        data = normalize_all_confidences(data)
        
        return data
        
    except json.JSONDecodeError as e:
        raise ValueError(f"Failed to parse LLM response as JSON: {str(e)}")
    except Exception as e:
        raise ValueError(f"LLM processing failed: {str(e)}")


def normalize_all_confidences(data: dict) -> dict:
    """
    Recursively normalize all confidence scores to [0, 1] range
    and apply validation rules.
    """
    if isinstance(data, dict):
        if "value" in data and "confidence" in data:
            # This is a field object
            value = data.get("value", "")
            confidence = data.get("confidence", 0.0)
            
            # Normalize confidence to [0, 1]
            confidence = max(0.0, min(1.0, float(confidence)))
            
            # If value is empty or None, confidence should be low
            if not value or value.strip() == "":
                confidence = min(confidence, 0.2)
            
            data["confidence"] = round(confidence, 2)
            return data
        else:
            # Recursively process nested dicts
            return {k: normalize_all_confidences(v) for k, v in data.items()}
    elif isinstance(data, list):
        # Recursively process lists
        return [normalize_all_confidences(item) for item in data]
    else:
        return data