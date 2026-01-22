from pydantic import BaseModel, Field as PydanticField, field_validator
from typing import List, Optional


class Field(BaseModel):
    """
    Represents an extracted field with its value and confidence score.
    
    Attributes:
        value: Extracted value (empty string if not found)
        confidence: Confidence score between 0 and 1
    """
    value: str = ""
    confidence: float = PydanticField(ge=0.0, le=1.0, default=0.0)
    
    @field_validator('confidence')
    @classmethod
    def validate_confidence(cls, v):
        """Ensure confidence is between 0 and 1."""
        return max(0.0, min(1.0, v))


class Subject(BaseModel):
    """
    Represents subject-wise marks information.
    
    Attributes:
        subject: Subject name
        max_marks: Maximum marks/credits for the subject
        obtained_marks: Marks/credits obtained by the candidate
        grade: Grade obtained (optional, if present in marksheet)
    """
    subject: Field
    max_marks: Field
    obtained_marks: Field
    grade: Optional[Field] = None


class CandidateDetails(BaseModel):
    """
    Represents candidate personal and academic information.
    
    Attributes:
        name: Candidate's full name
        father_name: Father's name (optional)
        mother_name: Mother's name (optional)
        roll_number: Roll number/enrollment number
        registration_number: Registration number (optional)
        dob: Date of birth (optional)
        exam_year: Examination year (optional)
        board: Board/University name (optional)
        institution: School/College name (optional)
    """
    name: Field
    father_name: Optional[Field] = None
    mother_name: Optional[Field] = None
    roll_number: Field
    registration_number: Optional[Field] = None
    dob: Optional[Field] = None
    exam_year: Optional[Field] = None
    board: Optional[Field] = None
    institution: Optional[Field] = None


class MarksheetResponse(BaseModel):
    """
    Complete marksheet extraction response.
    
    Attributes:
        candidate_details: Personal and academic details of candidate
        subjects: List of subject-wise marks
        overall_result: Overall result/grade/division
        division: Division/Class obtained (optional)
        percentage: Overall percentage (optional)
        issue_date: Date of issue (optional)
        issue_place: Place of issue (optional)
    """
    candidate_details: CandidateDetails
    subjects: List[Subject]
    overall_result: Optional[Field] = None
    division: Optional[Field] = None
    percentage: Optional[Field] = None
    issue_date: Optional[Field] = None
    issue_place: Optional[Field] = None
    
    class Config:
        json_schema_extra = {
            "example": {
                "candidate_details": {
                    "name": {"value": "JOHN DOE", "confidence": 0.95},
                    "father_name": {"value": "RICHARD DOE", "confidence": 0.90},
                    "roll_number": {"value": "12345", "confidence": 0.98},
                    "board": {"value": "CBSE", "confidence": 0.92}
                },
                "subjects": [
                    {
                        "subject": {"value": "Mathematics", "confidence": 0.95},
                        "max_marks": {"value": "100", "confidence": 0.98},
                        "obtained_marks": {"value": "85", "confidence": 0.98},
                        "grade": {"value": "A+", "confidence": 0.90}
                    }
                ],
                "overall_result": {"value": "PASS", "confidence": 0.95},
                "percentage": {"value": "85.5", "confidence": 0.92}
            }
        }