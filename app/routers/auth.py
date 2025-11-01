from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from typing import List
from datetime import timedelta
from app import crud, schemas, database
from app.dependencies import (
    get_current_active_user, 
    create_access_token, 
    verify_password,
    ACCESS_TOKEN_EXPIRE_MINUTES
)
from dotenv import load_dotenv
import os

load_dotenv()
ADMIN_KEY = os.getenv("ADMIN_KEY", "7060546501")  # Set this in your .env file

router = APIRouter(prefix="/auth", tags=["Authentication"])

@router.post("/signup", response_model=schemas.User)
def user_signup(user: schemas.UserCreate, db: Session = Depends(database.get_db)):
    # Check if user already exists
    db_user = crud.get_user_by_email(db, email=user.email)
    if db_user:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    db_user = crud.get_user_by_username(db, username=user.username)
    if db_user:
        raise HTTPException(status_code=400, detail="Username already taken")
    
    # Create regular user
    return crud.create_user(db=db, user=user)

@router.post("/admin/signup", response_model=schemas.User)
def admin_signup(admin: schemas.AdminCreate, db: Session = Depends(database.get_db)):
    # Verify admin key
    if admin.admin_key != ADMIN_KEY:
        raise HTTPException(status_code=401, detail="Invalid admin key")
    
    # Check if user already exists
    db_user = crud.get_user_by_email(db, email=admin.email)
    if db_user:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    db_user = crud.get_user_by_username(db, username=admin.username)
    if db_user:
        raise HTTPException(status_code=400, detail="Username already taken")
    
    # Create admin user — explicitly set role to admin so clients don't send it
    admin_dict = admin.dict(exclude={'admin_key'})  # Remove admin_key before creating user
    # Pass explicit role to create_user; schemas.UserCreate doesn't include role
    return crud.create_user(db=db, user=schemas.UserCreate(**admin_dict), role=schemas.UserRole.ADMIN)

@router.post("/token", response_model=schemas.Token)
async def login_for_access_token(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(database.get_db)
):
    # Try to find user by username
    user = crud.get_user_by_username(db, form_data.username)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Verify password
    if not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Create access token
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user.username, "role": user.role},
        expires_delta=access_token_expires
    )
    
    return {"access_token": access_token, "token_type": "bearer"}