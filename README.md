# 📦 OptiStock: Predictive Inventory Analytics & SaaS

> **Democratizing Smart Retail Technology** — An AI-powered demand forecasting and proactive inventory management SaaS web application built with **Python (Flask)**, **Machine Learning (Facebook Prophet)**, **PostgreSQL**, **Chart.js**, and **Bootstrap 5 with AOS Motion Animations**.

---

## 🌟 Why OptiStock?
Unlike traditional supermarket systems (such as those used in **Grace Supermarket**) which rely on **reactive stock tracking** through POS billing and static threshold alerts, **OptiStock introduces proactive demand forecasting powered by machine learning**.

- 📈 **Anticipates Demand Spikes:** Predicts weekly rushes and holiday surges *before* shelves run empty.
- 🚫 **Eliminates Stockouts & Overstock:** Calculates exact reorder quantities and prevents excess capital from being trapped in dead stock.
- 📡 **Hybrid Software & IoT Architecture:** Functions as a browser SaaS or connects to low-cost **ESP32 load cell weight sensors** for real-time shelf monitoring.
- 💡 **Democratized Access:** Zero expensive enterprise ERP licensing fees — built for local shops, supermarkets, and college canteens.

---

## 🚀 Tech Stack

| Layer | Technology |
| :--- | :--- |
| **Backend** | Python 3, Flask, Flask-SQLAlchemy, Flask-Login, Werkzeug |
| **Data & ML** | Facebook Prophet, Pandas, NumPy, Scikit-Learn |
| **Database** | PostgreSQL (Production) / SQLite (Local Zero-Config Fallback) |
| **Frontend UI** | HTML5, CSS3 Glassmorphism, Bootstrap 5, AOS (Animate on Scroll) |
| **Visualization** | Chart.js (Dynamic Line & Bar Charts with Confidence Intervals) |
| **Deployment** | Gunicorn, Render (`render.yaml`), Heroku (`Procfile`) |

---

## 💻 Local Setup & Running in VS Code

### 1. Clone or Open the Project
Open the `OPTISTOCK` folder in **VS Code**.

### 2. Create and Activate a Virtual Environment
```bash
# Windows (PowerShell)
python -m venv venv
.\venv\Scripts\Activate.ps1

# macOS / Linux
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Run the Application
```bash
python app.py
```
Open your browser and navigate to:
👉 **`http://127.0.0.1:5000`**

*(On first startup, OptiStock automatically creates database tables and generates `sample_inventory.csv` ready for testing).*

---

## 📊 Testing the App

1. **Register an Account:** Go to `/register`. Check the **"Pre-load realistic Supermarket Demo Data"** box to immediately populate your dashboard with pre-computed Prophet forecasts, or upload your own CSV file.
2. **Explore the Dashboard (`/dashboard`):**
   - Click on different **product pills** (e.g., *Whole Milk 1L*, *Artisan Sourdough Bread*, *Basmati Rice 5kg*) to view the interactive line chart with historical sales, 80% confidence bands, and future forecast curves.
   - Inspect the **Stock vs 14-Day Demand Bar Chart**.
   - Review the **Smart Restock & Overstock Action Planner** with automated reorder quantities and click **"Order Placed"** to resolve.
3. **Upload Your Own CSV (`/upload`):**
   - Drag & drop any CSV file with headers: `Date`, `Product`, `Units Sold`, `Inventory`.
4. **IoT Shelf Telemetry (`/iot-sensors`):**
   - View simulated real-time weight sensor telemetry streaming from shelf load cells.

---

## 🌐 Cloud Deployment Guide

### Deploying to Render (Recommended)

1. Push your code to a **GitHub repository**.
2. Log in to [Render.com](https://render.com).
3. Click **New +** &rarr; **Blueprint** and connect your GitHub repository.
4. Render will read `render.yaml`, automatically provision a **PostgreSQL Database** and a **Web Service**, install requirements, and deploy!

*Manual Web Service on Render:*
- **Environment:** `Python`
- **Build Command:** `pip install -r requirements.txt`
- **Start Command:** `gunicorn app:app`
- **Environment Variables:**
  - `DATABASE_URL`: `postgresql://<user>:<password>@<host>/<database>` (From Render Postgres)
  - `SECRET_KEY`: `your-secure-random-key`

---

### Deploying to Heroku

```bash
# 1. Login to Heroku CLI
heroku login

# 2. Create app
heroku create optistock-app

# 3. Add free PostgreSQL addon
heroku addons:create heroku-postgresql:essential-0

# 4. Deploy code
git add .
git commit -m "Deploy OptiStock SaaS"
git push heroku main

# 5. Open app
heroku open
```

---

## 📁 Project Structure

```
OPTISTOCK/
├── app.py                      # Main Flask application & REST endpoints
├── config.py                   # Configuration (PostgreSQL / SQLite, secret keys)
├── models.py                   # Database models (User, Product, Sales, Forecast, Alert)
├── ml_engine.py                # Prophet ML engine & alert threshold calculator
├── utils.py                    # CSV cleaning, validation, and database pipeline
├── sample_data_generator.py    # Realistic supermarket dataset generator
├── sample_inventory.csv        # Pre-generated sample dataset for quick testing
├── requirements.txt            # Python dependencies
├── Procfile                    # Heroku / Render deployment entrypoint
├── render.yaml                 # Render Blueprint specification
├── static/
│   ├── css/
│   │   ├── style.css           # Modern dark glassmorphism & design system
│   │   └── dashboard.css       # Dashboard KPI cards, chart boxes, tables
│   └── js/
│       ├── main.js             # AOS init, smooth scrolling, alerts
│       ├── dashboard.js        # Dynamic Chart.js logic & AJAX loaders
│       └── iot_simulator.js    # Simulated real-time shelf weight telemetry
└── templates/
    ├── base.html               # Shared responsive layout
    ├── index.html              # SaaS landing page with hero chart & CTA
    ├── login.html              # Modern glassmorphic login
    ├── register.html           # Sign up with 1-click demo loader
    ├── dashboard.html          # Main SaaS dashboard & forecast curves
    ├── upload.html             # Drag-and-drop CSV upload & format guidelines
    ├── alerts.html             # Smart restock & overstock notifications
    ├── iot_sensors.html        # IoT smart shelf monitoring view
    └── about.html              # Project whitepaper & architecture comparison
```

---

## 📜 License
Open-source under the MIT License. Developed for retailers, students, and startups everywhere.
