from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from .. import schemas, crud, database, models
from ..dependencies import get_current_active_user

router = APIRouter(prefix="/payments", tags=["Payments"])

@router.post("/pay", response_model=schemas.Payment)
def pay_now(payment_in: schemas.PaymentCreate, db: Session = Depends(database.get_db), current_user: models.User = Depends(get_current_active_user)):
    """Process an immediate payment for an order. Only the order owner can pay."""
    # Ensure the cart->order flow created an order; use order_id
    shipment = {
        "street": payment_in.street,
        "city": payment_in.city,
        "state": payment_in.state,
        "zip_code": payment_in.zip_code,
        "country": payment_in.country,
    }
    payment = crud.process_payment(db=db, order_id=payment_in.order_id, user_id=current_user.id, method=payment_in.method or "card", shipment=shipment)
    return payment

@router.get("/", response_model=List[schemas.Payment])
def list_my_payments(db: Session = Depends(database.get_db), current_user: models.User = Depends(get_current_active_user)):
    """List payments for the current user."""
    return crud.get_payments_for_user(db=db, user_id=current_user.id)

@router.get("/order/{order_id}", response_model=schemas.Payment)
def get_payment_for_order(order_id: int, db: Session = Depends(database.get_db), current_user: models.User = Depends(get_current_active_user)):
    payment = db.query(models.Payment).filter(models.Payment.order_id == order_id).first()
    if not payment:
        raise HTTPException(status_code=404, detail="Payment not found")
    if payment.user_id != current_user.id and current_user.role != models.UserRole.ADMIN:
        raise HTTPException(status_code=403, detail="Not authorized to view this payment")
    return payment
