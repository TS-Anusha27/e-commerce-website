# Novara — Modern Full-Stack E-Commerce Web Application

A complete, commercial-grade **light-theme** e-commerce platform built with **HTML5, CSS3, JavaScript, Bootstrap 5, Django 5.2, Django REST Framework, and MySQL**.

## Key Features

### Customer Storefront
- **Premium Light-Theme UI**: Pure white (`#FFFFFF`) and cool grey (`#F8FAFC`) surfaces, royal blue (`#2563EB`) and soft sky blue (`#DBEAFE`) accents, dark navy (`#172554`) typography, smooth micro-interactions, and responsive mobile-first layouts.
- **Home Page**: Sticky navbar with search, wishlist/cart badges, hero banner (*"Discover Products You'll Love"*), featured categories, featured products, best sellers, special offers, verified customer testimonials, newsletter subscription, and complete footer.
- **Product Catalog / Shop**: Real-time search, category filter, price range filter, star rating filter, discounted/in-stock filters, sorting (Price Low–High, Price High–Low, Newest, Popularity, Ratings), and pagination.
- **Product Details**: Multi-image gallery switcher, specs table, stock availability badge, stock-capped quantity selector, **Add to Cart** & **Buy Now**, wishlist toggle, customer reviews with rating breakdown, and related products.
- **Authentication & RBAC**: Registration (with duplicate email prevention), Login (show/hide password, remember me), Logout, Profile & Address Management, Password Change, Password Reset flow, and strict **Admin vs. Customer** role-based access control.
- **Persistent Shopping Cart**: Guest session cart automatically merges into the user's database cart on login. Live quantity steppers (`+`/`-`), remove item, server-side subtotal/discount/delivery/total calculations, and stock enforcement.
- **Checkout & Order Confirmation**: Full delivery form, server-side price & stock validation inside an atomic DB transaction (`select_for_update`), Cash on Delivery (and env-gated Online Payment that never fakes verification for unconfigured gateways), unique order ID generation (`NVR-YYYYMMDD-XXXXXX`), and stock deduction.
- **Order History & Real-Time Tracking**: Filterable **My Orders** page, visual 6-step tracking timeline backed by `OrderStatusHistory` database records, full itemized purchase-price snapshots, and self-service order cancellation (with automatic stock restoration).

### Dedicated Admin Dashboard (`/admin-dashboard/`)
Protected strictly by `@admin_required` and DRF `IsAdminRole` permissions:
- **Analytics Overview**: 6 KPI stat cards + 4 interactive **Chart.js** charts (Monthly Sales, Revenue Trends, Order Status Distribution, Best-Selling Products).
- **Product Management**: Add, edit, delete products, upload primary & gallery images, set prices/discounts, assign categories, manage specs, active/featured/bestseller flags.
- **Category Management**: Create, edit, delete categories with product counts and delete protection when products exist.
- **Order Management**: Search by Order ID/customer, filter by date & status, inspect order items, and update order/payment status with customer-visible tracking notes.
- **User Management**: Search/filter registered users, inspect order history, activate/deactivate accounts, and manage roles safely (with self-lockout protection).
- **Inventory Management**: Healthy/Low/Out-of-stock summary cards, alerts, and inline stock quantity updates.

---

## Project Structure

```text
ecommerce_project/
├── manage.py
├── requirements.txt
├── .env.example
├── README.md
├── config/          # Settings, URLs, WSGI/ASGI, context processors, permissions, validators
├── accounts/        # Custom User (Admin/Customer), Wishlist, Newsletter, Auth & Reset
├── categories/      # Category model & DRF API
├── products/        # Product, ProductImage, Storefront views, seed_data command & API
├── reviews/         # Product reviews & automatic rating aggregation
├── cart/            # Persistent Cart, CartItem, guest-to-user merge & live Cart API
├── orders/          # Order, OrderItem, OrderStatusHistory, atomic checkout & tracking
├── dashboard/       # Role-protected Admin Dashboard views, forms & Admin REST APIs
├── templates/       # Bootstrap 5 light-theme HTML templates
├── static/          # Custom CSS design system, JS API client, studio product imagery
└── media/           # Uploaded product/category images
```

---

## REST API Endpoints

| Domain | Endpoints |
|---|---|
| **Auth & Account** | `POST /api/auth/register/`, `POST /api/auth/login/`, `POST /api/auth/logout/`, `GET/PATCH /api/auth/profile/`, `POST /api/auth/wishlist/toggle/<product_id>/`, `POST /api/auth/newsletter/` |
| **Categories** | `GET/POST /api/categories/`, `GET/PATCH/DELETE /api/categories/<id>/` |
| **Products** | `GET/POST /api/products/`, `GET/PATCH/DELETE /api/products/<id>/` (supports `q`, `category`, `min_price`, `max_price`, `rating`, `offers`, `in_stock`, `sort`) |
| **Reviews** | `GET/POST /api/reviews/product/<product_id>/`, `DELETE /api/reviews/<review_id>/` |
| **Cart** | `GET /api/cart/`, `POST /api/cart/items/`, `PATCH/DELETE /api/cart/items/<item_id>/`, `POST /api/cart/clear/` |
| **Orders** | `GET/POST /api/orders/`, `GET /api/orders/<order_number>/`, `GET /api/orders/<order_number>/track/`, `POST /api/orders/<order_number>/cancel/` |
| **Admin** | `GET /api/admin/stats/`, `GET /api/admin/users/`, `PATCH /api/admin/users/<id>/`, `GET /api/admin/orders/`, `PATCH /api/admin/orders/<order_number>/status/`, `GET /api/admin/inventory/`, `PATCH /api/admin/inventory/<id>/` |

---

## Setup & Installation (MySQL Primary Database)

### 1. Create & Activate Virtual Environment
```bash
python -m venv .venv
# Windows (PowerShell)
.\.venv\Scripts\Activate.ps1
# macOS / Linux
source .venv/bin/activate
```

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

### 3. Configure MySQL Database
Create a MySQL database:
```sql
CREATE DATABASE novara_ecommerce CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```
Copy `.env.example` to `.env` and fill in your MySQL credentials:
```env
DB_ENGINE=mysql
DB_NAME=novara_ecommerce
DB_USER=root
DB_PASSWORD=your_mysql_password
DB_HOST=127.0.0.1
DB_PORT=3306
USE_SQLITE_FALLBACK=False
```
*(PyMySQL is configured automatically in `config/__init__.py` as Django's MySQL driver — no C++ compiler required on Windows. If you want to test locally without MySQL installed, set `USE_SQLITE_FALLBACK=True`.)*

### 4. Run Migrations & Seed Sample Data
```bash
python manage.py makemigrations
python manage.py migrate
python manage.py seed_data
```

### 5. Start the Server
```bash
python manage.py runserver
```

- **Storefront:** http://127.0.0.1:8000/
- **Admin Dashboard:** http://127.0.0.1:8000/admin-dashboard/
- **Django Admin:** http://127.0.0.1:8000/django-admin/

### Demo Accounts (created by `seed_data`)
| Role | Email | Password |
|---|---|---|
| **Admin** | `admin@novara.shop` | `Admin@12345` |
| **Customer** | `ananya.rao@example.com` | `Customer@123` |
| **Customer** | `kabir.mehta@example.com` | `Customer@123` |

---

## Running Automated Tests
```bash
python manage.py test
```
The automated test suite validates user registration/login, duplicate email rejection, catalog search/filtering, persistent cart & stock capping, atomic checkout & stock deduction, purchase-price snapshot immutability, order tracking & cancellation stock restoration, wishlist & newsletter APIs, reviews rating recalculation, and strict RBAC blocking normal users from admin dashboard & admin APIs.
