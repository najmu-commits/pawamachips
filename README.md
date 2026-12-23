# 🍟 PAWA MACHIPS - Food Ordering & Order Management System

A modern, responsive, full-stack web application designed and built for **PAWA MACHIPS**, a premier Tanzanian restaurant located in Dar es Salaam specializing in golden chips, iconic Swahili Chips Mayai (*Zege*), crispy fried & grilled chicken (*kuku choma*), flame-grilled beef skewers (*mishkaki*), tilapia fish, burgers, and chilled drinks.

---

## 🚀 Key Features

### 🛒 Customer Experience
- **Interactive Homepage**: Hero banner, popular food highlights, restaurant story, contact details with Dar es Salaam location and operating hours.
- **Dynamic Food Menu**: Filter by Tanzanian delicacies (*Chips, Chips Mayai, Chicken, Beef, Fish, Burgers, Drinks, Other meals*), live text search, item status badges (*Available* / *Sold Out*).
- **Food Details**: Detailed description, ingredients, preparation notes, price in **TSh**, and category recommendations.
- **Dynamic Shopping Cart**: Real-time quantity increment/decrement, item removal, instant subtotal and total calculations without page reloads, persisted via browser `localStorage`.
- **Checkout Flow**: Real-time validation for Tanzanian phone numbers (`07...`, `06...`, `+255...`), delivery address, kitchen notes, and server-side recalculation of totals.
- **Order Confirmation Receipt**: Unique sequential order numbers (e.g. `PM-20260903-001`), item breakdown, and direct live tracking.
- **Live Order Tracking**: Visual 6-step progression stepper (*Pending &rarr; Confirmed &rarr; Preparing &rarr; Ready &rarr; Out for Delivery &rarr; Completed / Cancelled*) with bilingual Swahili & English status messages.

### 🔒 Administrator Portal
- **Secure Authentication**: Werkzeug password hashing with salted algorithms, Flask session management, protected admin routes with unauthorized access guards.
- **Real-Time KPI Dashboard**: Metrics for Today's Orders, Pending Orders, Completed Orders, Today's Sales in **TSh**, All-Time Revenue, and Recent Orders.
- **Order Management**: Search by order number or customer phone, filter by order state, view detailed customer & delivery info, and update order statuses via AJAX dropdowns.
- **Food Catalog Management**: Add new food items, edit titles, categories, descriptions, images, prices, toggle instant availability (*In Stock* / *Unavailable*), and delete foods safely.

---

## 🛠️ Technologies Used

- **Frontend**: HTML5, CSS3, Vanilla JavaScript (ES6+), Fetch API, SVG Vector Graphics.
- **Backend**: Python 3, Flask 3, Werkzeug 3, Jinja2.
- **Database**: Aiven MySQL (Cloud Managed) with SSL encryption and InnoDB foreign keys (with seamless local SQLite fallback).
- **Design**: Mobile-first, tablet, and desktop responsive layout. No external heavy JS frameworks.

---

## 📁 Project Structure

```text
pawa_machips/
│
├── app.py                     # Flask application factory, filters, error handlers, and CLI runner
├── config.py                  # Application configuration, secret keys, restaurant defaults
├── database.py                # SQLite connection provider, context teardown, and table schema
├── seed_data.py               # Seed script with default admin and 14 Tanzanian delicacies
├── requirements.txt           # Python dependencies
├── README.md                  # Complete documentation and setup guide
│
├── models/                    # Data models and business logic
│   ├── __init__.py
│   ├── admin.py               # Admin account lookup and Werkzeug password verification
│   ├── food.py                # Food querying, category filtering, and CRUD operations
│   ├── customer.py            # Customer lookup and creation by phone
│   └── order.py               # Order generation, server-side price validation, stats
│
├── routes/                    # Flask route Blueprints
│   ├── __init__.py
│   ├── main.py                # Customer UI routes (Home, Menu, Food, Cart, Checkout, Track)
│   ├── admin.py               # Admin portal routes with session protection
│   └── api.py                 # REST API endpoints for foods, orders, stats, and auth
│
├── static/                    # Frontend static assets
│   ├── css/
│   │   ├── style.css          # Main responsive stylesheet for customer portal
│   │   └── admin.css          # Admin portal stylesheet with sidebar and tables
│   │
│   ├── js/
│   │   ├── main.js            # General utilities, mobile nav toggle, toast notifications
│   │   ├── cart.js            # Shopping cart management and localStorage synchronization
│   │   ├── checkout.js        # Checkout validation and Fetch API submission
│   │   ├── track.js           # Real-time order status stepper and tracking lookup
│   │   └── admin.js           # Admin AJAX status updates, food modal CRUD, toggles
│   │
│   └── images/                # Standalone SVG illustrations for menu items & logo
│       ├── logo.svg
│       ├── chips_kavu.svg
│       ├── chips_mayai.svg
│       ├── chips_kuku.svg
│       ├── kuku_choma.svg
│       ├── mishkaki.svg
│       ├── samaki.svg
│       ├── burger.svg
│       ├── soda.svg
│       ├── juice.svg
│       ├── water.svg
│       ├── kachumbari.svg
│       └── default_food.svg
│
└── templates/                 # Jinja2 HTML templates
    ├── base.html              # Customer base layout with navbar and footer
    ├── index.html             # Homepage with hero, popular foods, about, and contact
    ├── menu.html              # Full menu with category tabs and search
    ├── food_details.html      # Individual food detail view
    ├── cart.html              # Dedicated shopping cart page
    ├── checkout.html          # Order delivery checkout form
    ├── confirmation.html      # Order success receipt
    ├── track.html             # Customer order tracking page
    ├── 404.html               # Not found page
    ├── 500.html               # Server error page
    │
    └── admin/                 # Administrator portal templates
        ├── base_admin.html    # Admin layout with sidebar navigation
        ├── login.html         # Admin login form
        ├── dashboard.html     # KPI metrics & recent orders
        ├── orders.html        # Filterable orders table
        ├── order_detail.html  # Full order & customer detail
        └── foods.html         # Food catalog management & modals
```

---

## ⚙️ Installation & Setup

### 1. Prerequisites
- Python 3.10+ installed on your system.

### 2. Setup on Windows (PowerShell / CMD)

```powershell
# Navigate into the project folder
cd pawa_machips

# Create a virtual environment
python -m venv venv

# Activate the virtual environment
.\venv\Scripts\Activate.ps1
# Or in CMD:
# .\venv\Scripts\activate.bat

# Install dependencies
pip install -r requirements.txt

# Configure Aiven MySQL:
# Open .env and add your Aiven Service URI:
# MYSQL_URI=mysql://avnadmin:password@host:port/defaultdb?ssl-mode=REQUIRED

# Test Aiven MySQL connection & seed:
python test_aiven_connection.py

# Start the Flask web server
python app.py
```

### 3. Setup on Linux / macOS

```bash
# Navigate into project folder
cd pawa_machips

# Create virtual environment
python3 -m venv venv

# Activate virtual environment
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Initialize and seed database
python3 seed_data.py

# Start the Flask server
python3 app.py
```

---

## 🔑 Default Administrator Credentials

When initialized, the database is automatically seeded with an administrator account:

- **Admin URL**: [http://127.0.0.1:5000/admin/login](http://127.0.0.1:5000/admin/login)
- **Username**: `admin`
- **Password**: `admin123`

---

## 🌐 Complete End-to-End Workflow

1. **Customer Visit**: Open [http://127.0.0.1:5000](http://127.0.0.1:5000) to browse popular foods.
2. **Explore Menu**: Click **Menu** or filter by *Chips Mayai* / *Chicken*.
3. **Cart Operations**: Add items, adjust quantities using `+` / `-`, or remove items.
4. **Checkout**: Enter Full Name, Tanzanian phone (e.g. `0712345678`), delivery address, and click **Place Order Now**.
5. **Confirmation**: Receive unique order number (e.g. `PM-20260903-001`).
6. **Order Tracking**: Open `/track` or `/track/PM-20260903-001` to view the live stepper.
7. **Admin Portal**: Log into `/admin`, observe the live KPI stats update immediately, view the new order, and transition the status:
   $$\text{Pending} \longrightarrow \text{Confirmed} \longrightarrow \text{Preparing} \longrightarrow \text{Ready} \longrightarrow \text{Out for Delivery} \longrightarrow \text{Completed}$$
8. **Customer Live Update**: Refresh or re-check the tracking page to observe real-time status progression.

---

## 📡 REST API Reference

| Method | Endpoint | Description | Auth Required |
|---|---|---|---|
| `GET` | `/api/foods` | List all foods (query: `category`, `search`, `available_only`) | No |
| `GET` | `/api/foods/<id>` | Fetch single food item details | No |
| `POST` | `/api/orders` | Place new customer order (server-side price validation) | No |
| `GET` | `/api/orders/<order_number>` | Fetch order details and tracking status | No |
| `POST` | `/api/admin/login` | Authenticate admin session | No |
| `POST` | `/api/admin/logout` | Terminate admin session | No |
| `GET` | `/api/admin/stats` | Dashboard statistics & today's sales | **Yes (Admin)** |
| `GET` | `/api/admin/orders` | List customer orders (query: `status`, `search`) | **Yes (Admin)** |
| `GET` | `/api/admin/orders/<id>` | Detailed customer & food order view | **Yes (Admin)** |
| `PUT` | `/api/admin/orders/<id>/status` | Update order progression status | **Yes (Admin)** |
| `POST` | `/api/admin/foods` | Add new food item | **Yes (Admin)** |
| `PUT` | `/api/admin/foods/<id>` | Update food item details & price | **Yes (Admin)** |
| `DELETE`| `/api/admin/foods/<id>` | Delete food or mark unavailable | **Yes (Admin)** |
| `PATCH` | `/api/admin/foods/<id>/toggle` | Toggle availability on/off | **Yes (Admin)** |

---

## 🛡️ Security & Reliability Features

- **Server-Side Price Recalculation**: The frontend sends only `food_id` and `quantity`. Unit prices and order subtotals are queried directly from the SQLite database on the server to prevent price manipulation.
- **Food Availability Verification**: Out-of-stock items cannot be ordered; the backend checks availability before recording orders.
- **SQL Injection Prevention**: All database queries use SQLite parameterized placeholders (`?`).
- **Session Protection**: Admin blueprints check session identity and redirect unauthenticated requests to login.
- **Zero Missing Assets**: All food illustrations are bundled locally as lightweight SVG graphics.

---

## 🚀 Production Deployment Guidelines

For deployment to production (e.g. Linux Ubuntu / VPS / Render / DigitalOcean):

1. Set environment variables:
   ```bash
   export SECRET_KEY="your-strong-production-secret-key"
   export FLASK_ENV="production"
   ```
2. Use a WSGI HTTP Server such as **Gunicorn**:
   ```bash
   pip install gunicorn
   gunicorn -w 4 -b 0.0.0.0:8000 app:app
   ```
3. Setup Nginx as a reverse proxy with SSL certificates via Let's Encrypt / Certbot.

---

## 📞 Restaurant Information

- **Name**: PAWA MACHIPS
- **Location**: Morogoro Road, Ubungo, Dar es Salaam, Tanzania 🇹🇿
- **Phone**: +255 754 123 456
- **Email**: info@pawamachips.co.tz
- **Hours**: Monday - Sunday: 10:00 AM - 11:30 PM
