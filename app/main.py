from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import timedelta

from . import models, schemas, crud
from .database import engine, get_db
from .dependencies import (
    get_current_user,
    get_current_active_user,
    admin_required,
    create_access_token,
    ACCESS_TOKEN_EXPIRE_MINUTES,
    verify_password
)


models.Base.metadata.create_all(bind=engine)


app = FastAPI(
    title="E-Commerce API with Authentication",
    version="1.0.0",
    openapi_tags=[
        {"name": "Authentication", "description": "Login / Signup endpoints"},
        {"name": "Users", "description": "User management endpoints"},
        {"name": "Addresses", "description": "Address management endpoints"},
        {"name": "Categories", "description": "Category management endpoints"},
        {"name": "Products", "description": "Product management endpoints"},
        {"name": "Cart", "description": "Shopping cart endpoints"},
        {"name": "Orders", "description": "Order management endpoints"},
        {"name": "Payments", "description": "Payment endpoints"},
    ],
)



@app.get("/")
def root():
    return {"message": "Welcome to the E-Commerce API"}



# AUTHENTICATION ENDPOINTS

# Import routers
from .routers import auth as auth_router

# Include auth router early
app.include_router(auth_router.router)



@app.get("/users/me", response_model=schemas.User, tags=["Authentication"])
async def read_users_me(
    current_user: models.User = Depends(get_current_active_user)
):
    return current_user



# User management endpoints (admin only except for user's own data)
@app.get("/users", response_model=List[schemas.User], tags=["Users"])
def get_users(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(admin_required)  # Only admins can list all users
):
    """
    List all users (requires admin privileges).
    """
    return crud.get_users(db, skip=skip, limit=limit)

@app.get("/users/{user_id}", response_model=schemas.User, tags=["Users"])
def get_user(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_active_user)
):
    """
    Get user details. Users can only access their own data unless they're admins.
    """
    if current_user.role != models.UserRole.ADMIN and current_user.id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to access this user's data"
        )
    
    user = crud.get_user(db, user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    return user

@app.put("/users/{user_id}", response_model=schemas.User, tags=["Users"])
def update_user(
    user_id: int,
    user_update: schemas.UserUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_active_user)
):
    """
    Update user details. Users can only update their own data unless they're admins.
    """
    if current_user.role != models.UserRole.ADMIN and current_user.id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to modify this user's data"
        )
    
    # Only admins can change user roles
    if (
        user_update.role
        and user_update.role != current_user.role
        and current_user.role != models.UserRole.ADMIN
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only admins can change user roles"
        )
    
    updated_user = crud.update_user(db, user_id, user_update)
    if not updated_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    return updated_user

@app.delete("/users/{user_id}", tags=["Users"])
def delete_user(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(admin_required)  # Only admins can delete users
):
    """
    Delete a user (requires admin privileges).
    """
    # Prevent admin from deleting themselves
    if current_user.id == user_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Admin cannot delete their own account"
        )
    
    if not crud.delete_user(db, user_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    return {"message": "User deleted successfully"}



@app.post("/addresses", response_model=schemas.Address, tags=["Addresses"])
def add_address(
    address: schemas.AddressCreate, 
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_active_user)
):
    # Users can only add addresses for themselves unless they're admins
    if current_user.role != models.UserRole.ADMIN and current_user.id != address.user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to add address for this user"
        )

    user = db.query(models.User).filter(models.User.id == address.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    db_address = models.Address(**address.dict())
    db.add(db_address)
    db.commit()
    db.refresh(db_address)
    return db_address

@app.get("/addresses", response_model=List[schemas.Address], tags=["Addresses"])
def list_addresses(
    skip: int = 0, 
    limit: int = 100, 
    db: Session = Depends(get_db),
    current_user: models.User = Depends(admin_required)  # Only admins can list all addresses
):
    """
    List all addresses (requires admin privileges).
    """
    return db.query(models.Address).offset(skip).limit(limit).all()

@app.get("/addresses/{user_id}", response_model=List[schemas.Address], tags=["Addresses"])
def get_user_addresses(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_active_user)
):
    """
    Get addresses for a specific user.
    Admins can view any user's addresses; regular users can view only their own.
    """
    user = db.query(models.User).filter(models.User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    if current_user.role != models.UserRole.ADMIN and current_user.id != user_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to view these addresses")

    return db.query(models.Address).filter(models.Address.user_id == user_id).all()


#authentication

# Category endpoints
@app.post("/categories", response_model=schemas.Category, tags=["Categories"])
def create_category(
    category: schemas.CategoryCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(admin_required)  # Only admins can create categories
):
    """
    Create a new category (requires admin privileges).
    """
    return crud.create_category(db=db, category=category, current_user_id=current_user.id)

@app.get("/categories", response_model=List[schemas.Category], tags=["Categories"])
def get_categories(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    # Categories are public — no authentication required to view
):
    """
    Get all categories (requires authentication).
    """
    return crud.get_categories(db=db, skip=skip, limit=limit)


# -------------------------------
# Product endpoints
@app.post("/products", response_model=schemas.Product, tags=["Products"])
def create_product(
    product: schemas.ProductCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(admin_required)  # Only admins can create products
):
    """
    Create a new product (requires admin privileges).
    """
    # Verify category exists
    if not crud.get_category(db, product.category_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Category not found"
        )
    
    return crud.create_product(db=db, product=product, current_user_id=current_user.id)

@app.get("/products", response_model=List[schemas.Product], tags=["Products"])
def list_products(
    skip: int = 0,
    limit: int = 100,
    category_id: Optional[int] = None,
    db: Session = Depends(get_db),
    # Products are public — no authentication required to view
):
    """
    List all products (requires authentication).
    Optionally filter by category_id.
    """
    return crud.get_products(db, skip=skip, limit=limit, category_id=category_id)

@app.get("/products/{product_id}", response_model=schemas.Product, tags=["Products"])
def get_product(
    product_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_active_user)  # Any active user can view products
):
    """
    Get a specific product by ID (requires authentication).
    """
    product = crud.get_product(db, product_id=product_id)
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found"
        )
    return product


# Cart endpoints
@app.get("/cart", response_model=schemas.Cart, tags=["Cart"])
def get_user_cart(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_active_user)
):
    """
    Get the current user's cart.
    """
    cart = crud.get_cart(db, current_user.id)
    if not cart:
        cart = crud.create_cart(db, current_user.id)
    return cart

@app.post("/cart/items", response_model=schemas.CartItem, tags=["Cart"])
def add_cart_item(
    item: schemas.CartItemCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_active_user)
):
    """
    Add an item to the current user's cart.
    """
    cart = crud.get_cart(db, current_user.id)
    if not cart:
        cart = crud.create_cart(db, current_user.id)
    return crud.add_cart_item(db, cart.id, item)

@app.put("/cart/items/{item_id}", response_model=schemas.CartItem, tags=["Cart"])
def update_cart_item(
    item_id: int,
    item_update: schemas.CartItemUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_active_user)
):
    """
    Update an item in the current user's cart.
    """
    cart = crud.get_cart(db, current_user.id)
    if not cart:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Cart not found"
        )
    
    updated_item = crud.update_cart_item(db, item_id, item_update.quantity)
    if not updated_item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Cart item not found"
        )
    return updated_item

@app.delete("/cart/items/{item_id}", tags=["Cart"])
def remove_cart_item(
    item_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_active_user)
):
    """
    Remove an item from the current user's cart.
    """
    if not crud.delete_cart_item(db, item_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Cart item not found"
        )
    return {"message": "Item removed from cart"}

# Order endpoints
@app.post("/orders", response_model=schemas.Order, tags=["Orders"])
def create_order(
    order: schemas.OrderCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_active_user)
):
    """
    Create a new order from a cart. The client provides `cart_id`; the server
    will ensure the current user owns the cart (or is admin) and create the
    order for the cart's user.
    """
    # Find the cart and check ownership
    cart = db.query(models.Cart).filter(models.Cart.id == order.cart_id).first()
    if not cart:
        raise HTTPException(status_code=404, detail="Cart not found")

    # Only admins or the cart owner can create an order from this cart
    if current_user.role != models.UserRole.ADMIN and cart.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to create order for this cart")

    created = crud.create_order_from_cart(db=db, cart_id=order.cart_id)
    if not created:
        raise HTTPException(status_code=400, detail="Failed to create order from cart")
    return created

@app.get("/orders", response_model=List[schemas.Order], tags=["Orders"])
def get_orders(
    skip: int = 0,
    limit: int = 100,
    user_id: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_active_user)
):
    """
    Get orders. Regular users can only see their own orders.
    Admins can see all orders or filter by user_id.
    """
    if current_user.role != models.UserRole.ADMIN:
        # Regular users can only see their own orders
        user_id = current_user.id
    
    if user_id:
        # Check if user exists
        if not crud.get_user(db, user_id):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        return crud.get_user_orders(db, user_id=user_id, skip=skip, limit=limit)
    
    # For admins when no user_id is specified
    if current_user.role == models.UserRole.ADMIN:
        return db.query(models.Order).offset(skip).limit(limit).all()
    
    return crud.get_user_orders(db, user_id=current_user.id, skip=skip, limit=limit)


# Include payments router after the Orders endpoints so Payments show after Orders in docs
from .routers import payments as payments_router
app.include_router(payments_router.router)


@app.get("/", tags=["default"])
def root():
    return {"message": "Welcome to the E-Commerce API"}
