# Saffron & Slate — Restaurant Management System

A full-stack **Restaurant Management System** built with **Python Django**, **Django REST Framework**, **SQLite**, and a responsive **HTML / CSS / JavaScript** frontend featuring custom branding, dark/light themes, real-time analytics, and atomic inventory tracking.

*(CodeAlpha Backend Development Internship — Task 3)*

---

## Features

- **Custom Branding & Responsive UI**: Original **Saffron & Slate** vector logo displayed in the sidebar, top bar, login screen, and dashboard, with custom SVG food illustrations and interactive HTML5 Canvas charts.
- **Persistent Dark & Light Modes**: Zero-flicker theme switcher saved in `localStorage` across every page, with theme-aware charts and UI tokens.
- **Role-Based Authentication**:
  - **Admin**: Full access to Menu CRUD, Categories, Inventory CRUD & restocking, Table creation/deletion, Orders, and Reservations.
  - **Staff**: Operational access to Dashboard, Menu browsing, Order creation & status updates, Table availability updates, Inventory monitoring, and Reservation scheduling/seating/cancellation.
- **Operations Dashboard**: Live SQLite metrics for total & today's orders, table availability, menu counts, low-stock alerts, 7-day sales revenue & trend chart, category mix donut chart, recent orders, and upcoming reservations.
- **Menu Management**: Add, edit, and delete dishes and categories, toggle availability, search/filter, and configure recipe ingredient links.
- **Order Management (POS & History)**: Multi-item order builder with automatic subtotal, 5% tax, and grand total calculation, atomic ingredient stock deduction on order creation, stock restoration on cancellation, and automatic dine-in table occupancy sync.
- **Table Floor Plan**: Real-time table status tracking (`Available`, `Occupied`, `Reserved`, `Maintenance`), zone filtering, quick reservation modal, and Admin floor CRUD.
- **Inventory & Pantry**: Track ingredient stock levels, SKU codes, unit costs, reorder thresholds, low-stock alerts, and quick restock adjustments.
- **Reservation Management**: Customer booking records with server-side validation preventing party size overflows, past dates, and overlapping time slots on the same table.

---

## Tech Stack

- **Backend**: Python 3, Django 6.1, Django REST Framework 3.18
- **Database**: SQLite (`db.sqlite3`)
- **Frontend**: Django Templates, Vanilla JavaScript (`fetch` + CSRF SessionAuth), CSS Custom Properties, HTML5 Canvas

---

## Project Structure

```text
RestaurantManage/
├── manage.py
├── requirements.txt
├── README.md
├── .gitignore
├── restaurant_project/
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
├── restaurant/
│   ├── models.py              # Category, MenuItem, MenuItemIngredient, RestaurantTable, Order, OrderItem, InventoryItem, Reservation
│   ├── serializers.py         # DRF serializers & validation logic
│   ├── api_views.py           # REST ViewSets & Dashboard stats API
│   ├── services.py            # Atomic inventory deduction/restoration & table sync
│   ├── permissions.py         # Admin vs Staff role permissions
│   ├── views.py               # Authentication & page views
│   ├── urls.py                # Web + REST API routes
│   ├── admin.py               # Django Admin registration
│   ├── tests.py               # Automated test suite
│   └── management/commands/
│       └── seed_restaurant.py # Sample data & demo users command
├── static/
│   ├── css/styles.css
│   ├── js/app.js
│   └── img/logo.svg
└── templates/restaurant/
    ├── _logo.html
    ├── base.html
    ├── login.html
    ├── dashboard.html
    ├── menu.html
    ├── orders.html
    ├── tables.html
    ├── inventory.html
    └── reservations.html
```

---

## Installation & Execution

1. **Clone the repository**
   ```bash
   git clone <your-repo-url>
   cd RestaurantManage
   ```

2. **Create and activate a virtual environment**
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate   # On Windows: .venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Apply database migrations and seed sample data**
   ```bash
   python manage.py migrate
   python manage.py seed_restaurant
   ```

5. **Run the development server**
   ```bash
   python manage.py runserver
   ```

6. **Open in your browser**
   Visit `http://127.0.0.1:8000/`

### Demo Credentials

| Role  | Username | Password   | Capabilities |
|-------|----------|------------|--------------|
| Admin | `admin`  | `Admin@123`| Full management CRUD + operations |
| Staff | `staff`  | `Staff@123`| Orders, table availability, reservations, read-only menu & inventory |

---

## REST API Endpoints

| Endpoint | Methods | Description |
|----------|---------|-------------|
| `/api/dashboard/` | `GET` | Live metrics, 7-day sales chart, category mix, alerts |
| `/api/me/` | `GET` | Authenticated user details and role |
| `/api/categories/` | `GET, POST, PUT, PATCH, DELETE` | Menu categories (write: Admin) |
| `/api/menu-items/` | `GET, POST, PUT, PATCH, DELETE` | Menu items & recipe links (write: Admin) |
| `/api/inventory/` | `GET, POST, PUT, PATCH, DELETE` | Pantry inventory (write: Admin) |
| `/api/inventory/<id>/adjust_stock/` | `POST` | Restock or adjust stock quantity (Admin) |
| `/api/tables/` | `GET, POST, PUT, PATCH, DELETE` | Dining tables (create/edit/delete: Admin) |
| `/api/tables/<id>/availability/` | `PATCH, POST` | Update table status (Staff & Admin) |
| `/api/orders/` | `GET, POST` | List & create multi-item orders with stock deduction |
| `/api/orders/<id>/` | `GET, PATCH` | Retrieve order or update status / cancel |
| `/api/reservations/` | `GET, POST, PUT, PATCH, DELETE` | Conflict-checked table reservations |
| `/api/reservations/<id>/seat/` | `POST` | Mark confirmed reservation as seated |
| `/api/reservations/<id>/complete/` | `POST` | Complete reservation and release table |
| `/api/reservations/<id>/cancel/` | `POST` | Cancel reservation and release table |

---

## Running Tests

```bash
python manage.py test restaurant -v 2
```
