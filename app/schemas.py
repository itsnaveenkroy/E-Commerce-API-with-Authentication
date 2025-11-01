from pydantic import BaseModel, EmailStr, constr
from typing import Optional, List
from datetime import datetime
from enum import Enum

class UserRole(str, Enum):
    ADMIN = "admin"
    USER = "user"

class UserBase(BaseModel):
    name: str
    email: EmailStr
    username: str


class UserCreate(UserBase):
    password: str  # Will be validated in the route handler
    phone_number: Optional[str] = None
    # `role` is intentionally omitted from the request schema so the server
    # assigns it internally. This keeps the field out of the Swagger request body.

class AdminCreate(UserBase):
    password: str
    phone_number: Optional[str] = None
    admin_key: str  # Required key for admin signup
    # `role` is omitted from admin signup input as well; the server will set
    # the admin role internally after validating `admin_key`.

class UserUpdate(BaseModel):
    name: Optional[str] = None
    email: Optional[EmailStr] = None
    phone_number: Optional[str] = None
    password: Optional[str] = None  # Will be validated in the route handler
    role: Optional[UserRole] = None  # Admins may set this when updating a user

class User(UserBase):
    id: int
    role: UserRole
    is_active: bool
    phone_number: Optional[str] = None
    joined_at: datetime

    class Config:
        from_attributes = True

# Token schemas for authentication
class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"

class TokenData(BaseModel):
    username: Optional[str] = None
    role: Optional[UserRole] = None




class AddressBase(BaseModel):
    street: str
    city: str
    state: str
    zip_code: str
    country: str

class AddressCreate(AddressBase):
    user_id: int  # ID of the user the address belongs to

class Address(AddressBase):
    id: int
    user_id: int
    created_at: datetime

    class Config:
        from_attributes = True

class CategoryBase(BaseModel):
    name: str
    description: Optional[str] = None

class CategoryCreate(CategoryBase):
    pass

class CategoryUpdate(CategoryBase):
    pass

class Category(CategoryBase):
    id: int
    created_at: datetime
    created_by_id: int

    class Config:
        from_attributes = True

class ProductBase(BaseModel):
    name: str
    description: Optional[str] = None
    price: float
    stock_qty: int
    category_id: int
    brand: Optional[str] = None

class ProductCreate(ProductBase):
    pass

class ProductUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    price: Optional[float] = None
    stock_qty: Optional[int] = None
    category_id: Optional[int] = None
    brand: Optional[str] = None

class Product(ProductBase):
    id: int
    created_at: datetime
    created_by_id: int

    class Config:
        from_attributes = True

class OrderItemBase(BaseModel):
    product_id: int
    quantity: int

class OrderItemCreate(OrderItemBase):
    pass

class OrderItem(OrderItemBase):
    id: int
    order_id: int
    unit_price: float
    total_price: float

    class Config:
        from_attributes = True

class OrderBase(BaseModel):
    pass

class OrderCreate(BaseModel):
    # Create an order from a cart. Clients provide the cart_id; the server
    # will derive the user from the cart and create the order for that user.
    cart_id: int

class Order(OrderBase):
    id: int
    user_id: int
    status: str
    total_amount: float
    created_at: datetime
    items: List[OrderItem]

    class Config:
        from_attributes = True


class PaymentCreate(BaseModel):
    order_id: int
    method: Optional[str] = "card"  # 'card' or 'cod'
    street: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    zip_code: Optional[str] = None
    country: Optional[str] = None


class Payment(BaseModel):
    id: int
    order_id: int
    user_id: int
    amount: float
    method: str
    status: str
    street: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    zip_code: Optional[str] = None
    country: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True

class CartItemBase(BaseModel):
    product_id: int
    quantity: int

class CartItemCreate(CartItemBase):
    pass

class CartItemUpdate(BaseModel):
    quantity: int

class CartItem(CartItemBase):
    id: int
    cart_id: int
    product: Product

    class Config:
        from_attributes = True

class Cart(BaseModel):
    id: int
    user_id: int
    created_at: datetime
    items: List[CartItem] = []

    class Config:
        from_attributes = True


