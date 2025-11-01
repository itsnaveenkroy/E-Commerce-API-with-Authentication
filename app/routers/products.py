from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from app import crud, schemas, database, auth

router = APIRouter(prefix="/products", tags=["Products"], dependencies=[Depends(auth.verify_admin_token)])

@router.get("/", response_model=List[schemas.Product])
def get_products(db: Session = Depends(database.get_db)):
    return crud.get_products(db)

@router.post("/", response_model=schemas.Product)
def create_product(product: schemas.ProductCreate, db: Session = Depends(database.get_db)):
    return crud.create_product(db, product)