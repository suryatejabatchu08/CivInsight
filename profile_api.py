"""
User Profile API endpoints
Add these to your main app.py file
"""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, EmailStr
from typing import Optional
from sqlalchemy.orm import Session
from database import (
    get_db, UserProfile, 
    create_user_profile, get_user_profile,
    update_user_profile, delete_user_profile,
    get_user_profile_by_email, init_db
)

# Initialize database on import
init_db()

# Create router
router = APIRouter(prefix="/profile", tags=["User Profile"])


# Pydantic models for request/response
class UserProfileCreate(BaseModel):
    name: str
    age: int
    gender: str
    state: str
    district: str
    occupation: str
    annual_income: float
    education_level: str
    caste_category: str
    family_size: int
    has_bpl_card: bool = False
    has_disability: bool = False
    user_email: Optional[str] = None


class UserProfileResponse(BaseModel):
    id: int
    name: str
    age: int
    gender: str
    state: str
    district: str
    occupation: str
    annual_income: float
    education_level: str
    caste_category: str
    family_size: int
    has_bpl_card: bool
    has_disability: bool
    user_email: Optional[str]
    
    class Config:
        from_attributes = True


class PersonalizedRecommendationRequest(BaseModel):
    user_id: int
    language: Optional[str] = "en"
    limit: Optional[int] = 10


# ==================== PROFILE ENDPOINTS ====================

@router.post("/create", response_model=UserProfileResponse)
async def create_profile(profile: UserProfileCreate, db: Session = Depends(get_db)):
    """
    Create a new user profile
    
    - **name**: User's full name
    - **age**: Age in years
    - **gender**: Male/Female/Other
    - **state**: State of residence
    - **district**: District of residence
    - **occupation**: Current occupation
    - **annual_income**: Annual income in rupees
    - **education_level**: Highest education level
    - **caste_category**: Caste category (General/OBC/SC/ST)
    - **family_size**: Number of family members
    - **has_bpl_card**: Whether user has BPL card
    - **has_disability**: Whether user has disability
    - **user_email**: Optional email for identification
    """
    try:
        # Check if email already exists
        if profile.user_email:
            existing = get_user_profile_by_email(db, profile.user_email)
            if existing:
                raise HTTPException(
                    status_code=400, 
                    detail="Profile with this email already exists. Use update endpoint."
                )
        
        # Create profile
        user = create_user_profile(db, profile.dict())
        return user
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error creating profile: {str(e)}")


@router.get("/get/{user_id}", response_model=UserProfileResponse)
async def get_profile(user_id: int, db: Session = Depends(get_db)):
    """
    Get user profile by ID
    
    - **user_id**: Unique user ID
    """
    user = get_user_profile(db, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="Profile not found")
    return user


@router.get("/get-by-email/{email}", response_model=UserProfileResponse)
async def get_profile_by_email(email: str, db: Session = Depends(get_db)):
    """
    Get user profile by email
    
    - **email**: User's email address
    """
    user = get_user_profile_by_email(db, email)
    if not user:
        raise HTTPException(status_code=404, detail="Profile not found")
    return user


@router.put("/update/{user_id}", response_model=UserProfileResponse)
async def update_profile(user_id: int, profile: UserProfileCreate, db: Session = Depends(get_db)):
    """
    Update existing user profile
    
    - **user_id**: User ID to update
    - Provide all profile fields to update
    """
    existing = get_user_profile(db, user_id)
    if not existing:
        raise HTTPException(status_code=404, detail="Profile not found")
    
    try:
        updated_user = update_user_profile(db, user_id, profile.dict())
        return updated_user
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error updating profile: {str(e)}")


@router.delete("/delete/{user_id}")
async def delete_profile(user_id: int, db: Session = Depends(get_db)):
    """
    Delete user profile
    
    - **user_id**: User ID to delete
    """
    result = delete_user_profile(db, user_id)
    if not result:
        raise HTTPException(status_code=404, detail="Profile not found")
    
    return {"message": "Profile deleted successfully", "user_id": user_id}


# ==================== PERSONALIZED RECOMMENDATIONS ====================

@router.post("/recommendations")
async def get_personalized_recommendations(
    request: PersonalizedRecommendationRequest,
    db: Session = Depends(get_db)
):
    """
    Get personalized scheme recommendations based on user profile
    
    - **user_id**: User ID for profile lookup
    - **language**: Language code for results (default: 'en')
    - **limit**: Maximum number of recommendations (default: 10)
    
    This endpoint:
    1. Fetches user profile
    2. Generates eligibility query based on profile
    3. Uses RAG system to find matching schemes
    4. Returns ranked recommendations
    """
    # Get user profile
    user = get_user_profile(db, request.user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User profile not found")
    
    # Generate personalized query
    query = f"""
Based on the following user profile, recommend the most relevant government schemes:

{user.get_eligibility_context()}

Please list schemes that this person is eligible for, focusing on:
1. State-specific schemes for {user.state}
2. Central schemes available nationwide
3. Schemes for their occupation category ({user.occupation})
4. Schemes based on their income level (₹{user.annual_income:,.0f})
5. Education-related schemes for {user.education_level}
6. Category-specific schemes for {user.caste_category}
"""
    
    # Add special category mentions
    if user.has_bpl_card:
        query += "\n7. BPL card holder schemes"
    if user.has_disability:
        query += "\n8. Schemes for persons with disabilities"
    
    query += "\n\nProvide scheme name, eligibility, benefits, and how to apply for each."
    
    try:
        # Import RAG system from main app
        from app import rag_system, TranslationService, SUPPORTED_LANGUAGES
        
        # Validate language
        if request.language not in SUPPORTED_LANGUAGES:
            request.language = 'en'
        
        # Query RAG system
        result = rag_system.query_with_memory(
            question=query,
            session_id=f"profile_{request.user_id}",
            state=user.state
        )
        
        answer_english = result['answer']
        
        # Translate if needed
        if request.language != 'en':
            final_answer = TranslationService.translate_text(
                answer_english,
                source_lang='en',
                target_lang=request.language
            )
        else:
            final_answer = answer_english
        
        # Extract sources
        sources = []
        for doc in result.get('source_documents', [])[:5]:
            sources.append(doc.page_content[:200] + "...")
        
        return {
            "user_id": request.user_id,
            "user_name": user.name,
            "recommendations": final_answer,
            "sources": sources,
            "profile_summary": user.get_eligibility_context(),
            "language": request.language
        }
    
    except Exception as e:
        raise HTTPException(
            status_code=500, 
            detail=f"Error generating recommendations: {str(e)}"
        )


@router.get("/recommendations-simple/{user_id}")
async def get_simple_recommendations(
    user_id: int,
    language: str = "en",
    db: Session = Depends(get_db)
):
    """
    Simplified endpoint for getting recommendations
    
    - **user_id**: User ID
    - **language**: Language code (default: 'en')
    """
    return await get_personalized_recommendations(
        PersonalizedRecommendationRequest(
            user_id=user_id,
            language=language,
            limit=10
        ),
        db
    )
