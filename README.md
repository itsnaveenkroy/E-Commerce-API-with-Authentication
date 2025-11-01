# 🛒 E-Commerce API with Authentication

A fully functional **E-Commerce REST API** built using **FastAPI**, **PostgreSQL**, and **SQLAlchemy**, featuring **Admin and User authentication**, product browsing, cart management, order processing, and optional payment support.

The API is documented with **Swagger UI** and is easily extensible for real-world use cases.

---

## 🚀 Features

### 🔐 Authentication

* User and Admin signup & login
* JWT-based authentication & authorization
* Secure password hashing using **Argon2**

### 👤 Users

* User registration and profile management
* View products, categories, orders, and cart

### 🛠️ Admin

* Full access to manage all entities:

  * Users, Products, Categories, Orders, Shipments, etc.
* Track orders, manage stock, and monitor user activity

### 🛍️ Core E-Commerce

* Product catalog with categories and brands
* Cart functionality: add, update, remove items
* Place orders with multiple products
* Automatic calculation of subtotals and totals
* Manage order status and shipping details

### 🧩 Optional Modules

* Payments (One-to-One with Order)
* Reviews & Ratings
* Discounts/Coupons
* Inventory Management
* Activity Logs / Auditing

---

## 🧰 Tech Stack

* **Backend:** [FastAPI](https://fastapi.tiangolo.com/)
* **Database:** PostgreSQL
* **ORM:** SQLAlchemy + Alembic (for migrations)
* **Authentication:** OAuth2 + JWT
* **Environment Management:** `python-dotenv`
* **Password Hashing:** Argon2

---

## 🗂️ ER Diagram

The database schema follows a normalized and scalable design with key relationships:

### One-to-Many (1 → N)

* User → Orders
* Category → Products
* Order → Order_Items

### Many-to-Many (M → N)

* Users ↔ Products (via Cart_Items and Order_Items)

### One-to-One (1 → 1)

* Order → Payment
* Order → Shipping

### Key Entities

* Users
* Admins
* Categories
* Products
* Cart
* Cart_Items
* Orders
* Order_Items
* Payments *(optional)*
* Reviews *(optional)*
* Shipping
* Inventory

📌 **[View ER Diagram](./ER_Diagram.png)**

---

## ⚙️ Setup Instructions

### 1️⃣ Clone the Repository

```bash
git clone https://github.com/your-username/ecommerce-fastapi.git
cd ecommerce-fastapi
```

### 2️⃣ Create and Activate a Virtual Environment

```bash
python3 -m venv venv
source venv/bin/activate        # Linux / macOS
venv\Scripts\activate           # Windows
```

### 3️⃣ Install Dependencies

```bash
pip install -r requirements.txt
```

### 4️⃣ Configure Environment Variables

Create a `.env` file in the root directory:

```ini
DATABASE_URL=postgresql://postgres:yourpassword@localhost:5432/ecommerce
SECRET_KEY=your_secret_key
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
```

### 5️⃣ Run Database Migrations

```bash
alembic upgrade head
```

### 6️⃣ Start the Development Server

```bash
uvicorn main:app --reload
```

---

## 📘 API Documentation

Once the server is running, explore the API docs:

* **Swagger UI:** [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
* **ReDoc:** [http://127.0.0.1:8000/redoc](http://127.0.0.1:8000/redoc)

---

## 🧪 Testing the API

You can use **Swagger UI**, **Postman**, or **cURL** to interact with the API.
The API supports full **CRUD operations** for:

* Users
* Categories
* Products
* Cart
* Orders
* Shipping
* Admin Operations

---

## 🔮 Future Enhancements

* Wishlist & Coupon support
* Payment gateway integration (e.g., Stripe)
* Admin dashboard frontend
* Dockerized deployment

---