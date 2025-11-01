from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import and_
from sqlalchemy.exc import IntegrityError
from fastapi import HTTPException, status
from . import models, schemas
from .dependencies import get_password_hash

# User operations
def create_user(db: Session, user: schemas.UserCreate, role: models.UserRole | str | None = None) -> models.User:
    """Create a new user.

    The `role` can be provided explicitly (models.UserRole or string). If not
    provided, a sensible default of USER is used. The input schema no longer
    contains `role` so admin routes should pass role=models.UserRole.ADMIN.
    """
    hashed_password = get_password_hash(user.password)

    # Extract user data and determine role
    user_data = user.dict()
    if role is None:
        role = models.UserRole.USER
    else:
        # Accept string enums from schemas or raw strings and coerce to models.UserRole
        try:
            if not isinstance(role, models.UserRole):
                # If it's an Enum from schemas, get its value; else use role directly
                role_value = role.value if hasattr(role, "value") else role
                role = models.UserRole(role_value)
        except Exception:
            # Fallback to USER if coercion fails
            role = models.UserRole.USER

    db_user = models.User(
        name=user_data['name'],
        email=user_data['email'],
        username=user_data['username'],
        hashed_password=hashed_password,
        phone_number=user_data.get('phone_number'),
        role=role,
        is_active=True
    )
    
    db.add(db_user)
    try:
        db.commit()
        db.refresh(db_user)
    except IntegrityError:
        db.rollback()
        raise
    return db_user


def get_user(db: Session, user_id: int) -> Optional[models.User]:
    return db.query(models.User).filter(models.User.id == user_id).first()

def get_users(
    db: Session,
    skip: int = 0,
    limit: int = 100,
    name: Optional[str] = None
) -> List[models.User]:
    query = db.query(models.User)
    if name:
        query = query.filter(models.User.name.ilike(f"%{name}%"))
    # Apply order_by before limit and offset
    query = query.order_by(models.User.id)
    return query.offset(skip).limit(limit).all()

def get_user_by_email(db: Session, email: str) -> Optional[models.User]:
    return db.query(models.User).filter(models.User.email == email).first()

def get_user_by_username(db: Session, username: str) -> Optional[models.User]:
    return db.query(models.User).filter(models.User.username == username).first()

def update_user(
    db: Session,
    user_id: int,
    user_update: schemas.UserUpdate
) -> Optional[models.User]:
    db_user = get_user(db, user_id)
    if not db_user:
        return None

    update_data = user_update.dict(exclude_unset=True)
    if "password" in update_data:
        update_data["hashed_password"] = get_password_hash(update_data.pop("password"))

    # Coerce role if provided so it matches the models.UserRole enum
    if "role" in update_data:
        try:
            role_val = update_data["role"]
            if hasattr(role_val, "value"):
                role_val = role_val.value
            update_data["role"] = models.UserRole(role_val)
        except Exception:
            # If coercion fails, remove the role change to avoid a DB error
            update_data.pop("role", None)

    for field, value in update_data.items():
        setattr(db_user, field, value)

    try:
        db.commit()
        db.refresh(db_user)
    except IntegrityError:
        db.rollback()
        raise
    return db_user

def delete_user(db: Session, user_id: int) -> bool:
    db_user = get_user(db, user_id)
    if not db_user:
        return False
    db.delete(db_user)
    db.commit()
    return True

# Category operations
def get_category(db: Session, category_id: int) -> Optional[models.Category]:
    return db.query(models.Category).filter(models.Category.id == category_id).first()

def get_categories(
    db: Session,
    skip: int = 0,
    limit: int = 100
) -> List[models.Category]:
    return db.query(models.Category).offset(skip).limit(limit).all()

def create_category(
    db: Session,
    category: schemas.CategoryCreate,
    current_user_id: int
) -> models.Category:
    db_category = models.Category(
        **category.dict(),
        created_by_id=current_user_id
    )
    db.add(db_category)
    db.commit()
    db.refresh(db_category)
    return db_category


# Order operations
def create_order_from_cart(db: Session, cart_id: int) -> Optional[models.Order]:
    """Create an order based on the cart contents. Returns created Order or None."""
    # Find cart
    cart = db.query(models.Cart).filter(models.Cart.id == cart_id).first()
    if not cart:
        return None

    # Get cart items
    cart_items = db.query(models.CartItem).filter(models.CartItem.cart_id == cart_id).all()
    if not cart_items:
        return None

    # Compute total and create order
    total = 0.0
    for ci in cart_items:
        product = get_product(db, ci.product_id)
        if not product:
            raise HTTPException(status_code=404, detail=f"Product {ci.product_id} not found")
        total += product.price * ci.quantity

    order = models.Order(user_id=cart.user_id, total_amount=total)
    db.add(order)
    db.commit()
    db.refresh(order)

    # Create OrderItem entries
    for ci in cart_items:
        product = get_product(db, ci.product_id)
        oi = models.OrderItem(
            order_id=order.id,
            product_id=ci.product_id,
            quantity=ci.quantity,
            unit_price=product.price,
            total_price=product.price * ci.quantity
        )
        db.add(oi)

    # Optionally clear cart items
    for ci in cart_items:
        db.delete(ci)

    db.commit()
    db.refresh(order)
    return order


def process_payment(db: Session, order_id: int, user_id: int, method: str = "card", shipment: dict | None = None) -> Optional[models.Payment]:
    """Process a payment for an order: verify ownership, decrement stock, mark order completed, and create a payment record.

    Returns the Payment record or raises HTTPException on failure.
    """
    order = db.query(models.Order).filter(models.Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    if order.user_id != user_id:
        raise HTTPException(status_code=403, detail="Not authorized to pay for this order")

    if order.status != "pending":
        raise HTTPException(status_code=400, detail=f"Order is not pending (status={order.status})")

    # Load items
    items = db.query(models.OrderItem).filter(models.OrderItem.order_id == order_id).all()
    if not items:
        raise HTTPException(status_code=400, detail="Order has no items")

    # Verify stock and decrement
    for oi in items:
        product = get_product(db, oi.product_id)
        if not product:
            raise HTTPException(status_code=404, detail=f"Product {oi.product_id} not found")
        if product.stock_qty < oi.quantity:
            raise HTTPException(status_code=400, detail=f"Insufficient stock for product {product.name}")

    for oi in items:
        product = get_product(db, oi.product_id)
        product.stock_qty -= oi.quantity
        if product.stock_qty < 0:
            product.stock_qty = 0
        db.add(product)

    # Mark order as completed / successful
    order.status = "completed"
    db.add(order)

    # Create Payment record
    payment = models.Payment(
        order_id=order.id,
        user_id=user_id,
        amount=order.total_amount,
        method=method,
        status="success",
        street=shipment.get("street") if shipment else None,
        city=shipment.get("city") if shipment else None,
        state=shipment.get("state") if shipment else None,
        zip_code=shipment.get("zip_code") if shipment else None,
        country=shipment.get("country") if shipment else None,
    )
    db.add(payment)

    db.commit()
    db.refresh(payment)
    return payment


def get_payments_for_user(db: Session, user_id: int) -> List[models.Payment]:
    return db.query(models.Payment).filter(models.Payment.user_id == user_id).order_by(models.Payment.id.desc()).all()

# Product operations
def get_product(db: Session, product_id: int) -> Optional[models.Product]:
    return db.query(models.Product).filter(models.Product.id == product_id).first()

def get_products(
    db: Session,
    skip: int = 0,
    limit: int = 100,
    category_id: Optional[int] = None
) -> List[models.Product]:
    query = db.query(models.Product)
    if category_id:
        query = query.filter(models.Product.category_id == category_id)
    return query.offset(skip).limit(limit).all()

def create_product(
    db: Session,
    product: schemas.ProductCreate,
    current_user_id: int
) -> models.Product:
    db_product = models.Product(
        **product.dict(),
        created_by_id=current_user_id
    )
    db.add(db_product)
    db.commit()
    db.refresh(db_product)
    return db_product

# Cart operations
def get_cart(db: Session, user_id: int) -> Optional[models.Cart]:
    return db.query(models.Cart).filter(models.Cart.user_id == user_id).first()


def create_cart(db: Session, user_id: int) -> models.Cart:
    """Create a cart for the given user and return it."""
    cart = models.Cart(user_id=user_id)
    db.add(cart)
    db.commit()
    db.refresh(cart)
    return cart

def add_item_to_cart(
    db: Session,
    user_id: int,
    item: schemas.CartItemCreate
) -> models.CartItem:
    cart = get_cart(db, user_id)
    if not cart:
        cart = models.Cart(user_id=user_id)
        db.add(cart)
        db.commit()
        db.refresh(cart)

    # Check if product exists and has enough stock
    product = get_product(db, item.product_id)
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found"
        )

    if product.stock_qty < item.quantity:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Insufficient stock for product {product.name}"
        )

    # Check if item already exists in cart
    cart_item = db.query(models.CartItem).filter(
        and_(
            models.CartItem.cart_id == cart.id,
            models.CartItem.product_id == item.product_id
        )
    ).first()

    if cart_item:
        cart_item.quantity += item.quantity
    else:
        cart_item = models.CartItem(
            cart_id=cart.id,
            **item.dict()
        )
        db.add(cart_item)

    db.commit()
    db.refresh(cart_item)
    return cart_item


def add_cart_item(db: Session, cart_id: int, item: schemas.CartItemCreate) -> models.CartItem:
    """Add an item to a specific cart by cart_id."""
    cart = db.query(models.Cart).filter(models.Cart.id == cart_id).first()
    if not cart:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cart not found")

    # Check if product exists and has enough stock
    product = get_product(db, item.product_id)
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found"
        )

    if product.stock_qty < item.quantity:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Insufficient stock for product {product.name}"
        )

    # Check if item already exists in cart
    cart_item = db.query(models.CartItem).filter(
        and_(
            models.CartItem.cart_id == cart.id,
            models.CartItem.product_id == item.product_id
        )
    ).first()

    if cart_item:
        cart_item.quantity += item.quantity
    else:
        cart_item = models.CartItem(
            cart_id=cart.id,
            **item.dict()
        )
        db.add(cart_item)

    db.commit()
    db.refresh(cart_item)
    return cart_item

def update_cart_item(
    db: Session,
    cart_item_id: int,
    quantity: int
) -> Optional[models.CartItem]:
    cart_item = db.query(models.CartItem).filter(
        models.CartItem.id == cart_item_id
    ).first()
    
    if not cart_item:
        return None

    # Check if enough stock
    product = get_product(db, cart_item.product_id)
    if product.stock_qty < quantity:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Insufficient stock for product {product.name}"
        )

    cart_item.quantity = quantity
    db.commit()
    db.refresh(cart_item)
    return cart_item

def delete_cart_item(db: Session, cart_item_id: int) -> bool:
    cart_item = db.query(models.CartItem).filter(
        models.CartItem.id == cart_item_id
    ).first()
    
    if not cart_item:
        return False
    
    db.delete(cart_item)
    db.commit()
    return True


# Order queries
def get_order(db: Session, order_id: int) -> Optional[models.Order]:
    return db.query(models.Order).filter(models.Order.id == order_id).first()


def get_user_orders(db: Session, user_id: int, skip: int = 0, limit: int = 100) -> List[models.Order]:
    query = db.query(models.Order).filter(models.Order.user_id == user_id).order_by(models.Order.id.desc())
    return query.offset(skip).limit(limit).all()

