# Smart Inventory Management System (SIMS)

SIMS is a professional, lightweight, and modern **Model-View-Controller (MVC)** web application designed for retail store inventory management, Point-of-Sale (POS) checkouts, and transactional auditing. 

Built using Python, Flask, SQLAlchemy, and a beautiful Bootstrap 5 dashboard layout.

---

## 🚀 Features

*   **Secure Authentication**: Role-based access controls (`Admin` vs `Staff`).
*   **Analytics Dashboard**: Visual reports displaying Total Products, Live Stock Quantities, Revenue Metrics, Low Stock Warnings, and interactive trend charts mapped via Chart.js.
*   **Product Catalog Management**: Dynamic paginated catalog grid to add, edit, and delete products safely with database integrity checks.
*   **Live Stock Controls**: Enforce stock constraints with reorder level alerts and manual audit adjust screens.
*   **Point-of-Sale Billing**: Fast POS search autocompleter, interactive shopping cart, tax/discount modifiers, and atomic database transaction checkout.
*   **Printable Invoice receipts**: Custom-designed, printable document receipts.
*   **Audit Ledger logs**: Chronological tracking of all inventory actions (intakes, sales, and corrections).

---

## 🛠️ Technology Stack

*   **Backend**: Python, Flask, Flask-SQLAlchemy, Flask-Login, Flask-WTF (CSRF)
*   **Database**: SQLite
*   **Frontend**: Jinja2 HTML Templates, CSS3, JavaScript (Vanilla ES6, Fetch API)
*   **Theme UI**: Bootstrap 5, Bootstrap Icons, Google Fonts (Plus Jakarta Sans)
*   **Charting Library**: Chart.js

---

## 📂 Project Structure

```text
smart-inventory-system/
│
├── app/                        # Application Package
│   ├── __init__.py             # Factory initializer & extension setups
│   ├── models.py               # SQLAlchemy Database Models
│   ├── routes/                 # Blueprint Controllers
│   │   ├── auth.py, dashboard.py, products.py, inventory.py, billing.py, sales.py
│   ├── static/                 # Static Assets (css, js)
│   └── templates/              # Jinja2 Layouts
│
├── instance/                   # Local Database folder (excluded from Git)
├── config.py                   # Configuration environments (Dev, Testing, Prod)
├── requirements.txt            # Python dependencies
└── run.py                      # Main entrypoint runner
```

---

## 💻 Local Quick Start

1.  Clone the repository:
    ```bash
    git clone https://github.com/YOUR-USERNAME/smart-inventory-system.git
    cd smart-inventory-system
    ```
2.  Set up and activate virtual environment:
    ```bash
    python -m venv venv
    # Windows PowerShell:
    .\venv\Scripts\Activate.ps1
    # Linux / macOS:
    source venv/bin/activate
    ```
3.  Install dependencies:
    ```bash
    pip install -r requirements.txt
    ```
4.  Run the application:
    ```bash
    python run.py
    ```
5.  Open `http://127.0.0.1:5000` on your web browser and sign in using:
    *   **Username**: `admin`
    *   **Password**: `admin123`

---

## 📄 License
This project is open-source under the MIT License.

---

## ✍️ Author
Developed by **Anisha Upadhyaya**.
