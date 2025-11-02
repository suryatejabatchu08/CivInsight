"""
Database models and operations for user profiles
"""
from sqlalchemy import create_engine, Column, Integer, String, Boolean, DateTime, Float
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime
import os

# Create database directory if it doesn't exist
DB_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(DB_DIR, "user_profiles.db")

# SQLite database URL
DATABASE_URL = f"sqlite:///{DB_PATH}"

# Create engine
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})

# Create session
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Base class for models
Base = declarative_base()


class UserProfile(Base):
    """User Profile Model"""
    __tablename__ = "user_profiles"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # Basic Information
    name = Column(String, nullable=False)
    age = Column(Integer, nullable=False)
    gender = Column(String, nullable=False)
    
    # Location
    state = Column(String, nullable=False)
    district = Column(String, nullable=False)
    
    # Employment & Income
    occupation = Column(String, nullable=False)
    annual_income = Column(Float, nullable=False)
    
    # Education & Social Category
    education_level = Column(String, nullable=False)
    caste_category = Column(String, nullable=False)
    
    # Family Details
    family_size = Column(Integer, nullable=False)
    
    # Special Categories
    has_bpl_card = Column(Boolean, default=False)
    has_disability = Column(Boolean, default=False)
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # User identifier (optional - for authentication)
    user_email = Column(String, unique=True, nullable=True, index=True)
    
    def to_dict(self):
        """Convert model to dictionary"""
        return {
            "id": self.id,
            "name": self.name,
            "age": self.age,
            "gender": self.gender,
            "state": self.state,
            "district": self.district,
            "occupation": self.occupation,
            "annual_income": self.annual_income,
            "education_level": self.education_level,
            "caste_category": self.caste_category,
            "family_size": self.family_size,
            "has_bpl_card": self.has_bpl_card,
            "has_disability": self.has_disability,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "user_email": self.user_email
        }
    
    def get_eligibility_context(self):
        """
        Generate eligibility context string for RAG system
        This will be used to filter and rank schemes
        """
        context = f"""
User Profile:
- Age: {self.age} years old
- Gender: {self.gender}
- State: {self.state}
- District: {self.district}
- Occupation: {self.occupation}
- Annual Income: ₹{self.annual_income:,.0f}
- Education: {self.education_level}
- Caste Category: {self.caste_category}
- Family Size: {self.family_size} members
- BPL Card: {'Yes' if self.has_bpl_card else 'No'}
- Disability: {'Yes' if self.has_disability else 'No'}
"""
        return context.strip()


# Create tables
def init_db():
    """Initialize database tables"""
    Base.metadata.create_all(bind=engine)
    print("✅ Database tables created successfully!")


# Database helper functions
def get_db():
    """Get database session"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def create_user_profile(db, profile_data: dict):
    """Create a new user profile"""
    user = UserProfile(**profile_data)
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def get_user_profile(db, user_id: int):
    """Get user profile by ID"""
    return db.query(UserProfile).filter(UserProfile.id == user_id).first()


def get_user_profile_by_email(db, email: str):
    """Get user profile by email"""
    return db.query(UserProfile).filter(UserProfile.user_email == email).first()


def update_user_profile(db, user_id: int, profile_data: dict):
    """Update existing user profile"""
    user = db.query(UserProfile).filter(UserProfile.id == user_id).first()
    if user:
        for key, value in profile_data.items():
            setattr(user, key, value)
        user.updated_at = datetime.utcnow()
        db.commit()
        db.refresh(user)
    return user


def delete_user_profile(db, user_id: int):
    """Delete user profile"""
    user = db.query(UserProfile).filter(UserProfile.id == user_id).first()
    if user:
        db.delete(user)
        db.commit()
        return True
    return False


def get_all_profiles(db, skip: int = 0, limit: int = 100):
    """Get all user profiles with pagination"""
    return db.query(UserProfile).offset(skip).limit(limit).all()


if __name__ == "__main__":
    # Initialize database when run directly
    init_db()
    print(f"Database created at: {DB_PATH}")
