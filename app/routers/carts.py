from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from .. import crud, schemas, database

router = APIRouter(prefix="/carts", tags=["carts"])

@router.post("/", response_model=schemas.Cart)
def create_cart(user_id: int, db: Session = Depends(database.get_db)):
    return crud.create_cart(db=db, user_id=user_id)

@router.post("/{cart_id}/items", response_model=schemas.CartItem)
def add_to_cart(cart_id: int, cart_item: schemas.CartItemCreate, db: Session = Depends(database.get_db)):
    return crud.add_to_cart(db=db, cart_id=cart_id, cart_item=cart_item)

@router.get("/{cart_id}", response_model=schemas.Cart)
def read_cart(cart_id: int, db: Session = Depends(database.get_db)):
    db_cart = crud.get_cart(db=db, cart_id=cart_id)
    if db_cart is None:
        raise HTTPException(status_code=404, detail="Cart not found")
    return db_cart