from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from .. import crud, schemas, database

router = APIRouter(prefix="/admins", tags=["admins"])

@router.post("/", response_model=schemas.Admin)
def create_admin(admin: schemas.AdminCreate, db: Session = Depends(database.get_db)):
    return crud.create_admin(db=db, admin=admin)

@router.get("/{admin_id}", response_model=schemas.Admin)
def read_admin(admin_id: int, db: Session = Depends(database.get_db)):
    db_admin = crud.get_admin(db=db, admin_id=admin_id)
    if db_admin is None:
        raise HTTPException(status_code=404, detail="Admin not found")
    return db_admin