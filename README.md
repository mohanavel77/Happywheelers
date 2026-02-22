# 🛵 Happy Wheelers – Setup Guide

## Prerequisites
- Python 3.9+
- MySQL 8.0+
- Google Maps API Key (with Distance Matrix + Maps JavaScript API enabled)

---

## 1. Create MySQL Database

```sql
CREATE DATABASE happy_wheelers CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

---

## 2. Create `.env` file

Create a `.env` file in the project root:

```
SECRET_KEY=your-secret-key-here
DATABASE_URL=mysql+pymysql://root:YOUR_PASSWORD@localhost/happy_wheelers
GOOGLE_MAPS_API_KEY=YOUR_GOOGLE_MAPS_API_KEY
```

---

## 3. Install Dependencies

```bash
cd happy_wheelers
pip install -r requirements.txt
```

---

## 4. Initialize Database

```bash
python app.py
# OR
flask --app app init-db
```

---

## 5. Run the App

```bash
python app.py
```

App will be available at: **http://localhost:5000**

---

## 6. Google Maps API Setup

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project
3. Enable: **Maps JavaScript API** + **Distance Matrix API**
4. Create an API key → paste in `.env`

---

## Project Structure

```
happy_wheelers/
├── app.py              # Main Flask app + all routes
├── config.py           # Configuration
├── models.py           # SQLAlchemy models
├── requirements.txt    # Python dependencies
├── .env                # Environment variables (create this)
│
├── static/
│   ├── css/style.css   # Mobile-first CSS
│   ├── js/main.js      # JavaScript
│   └── uploads/        # ID card images stored here
│
└── templates/
    ├── base.html           # Base layout with mobile nav
    ├── index.html          # Landing page
    ├── login.html          # Login
    ├── register.html       # Registration
    ├── rider_dashboard.html
    ├── pillion_dashboard.html
    ├── create_ride.html    # With Google Maps
    ├── ride_requests.html
    ├── profile.html
    ├── rate.html
    └── error.html
```

---

## Mobile Features
- ✅ Mobile-first responsive design
- ✅ Bottom navigation bar (mobile)
- ✅ Touch-friendly buttons
- ✅ Camera access for ID upload
- ✅ Safe area insets (iPhone notch)
- ✅ Auto-dismiss flash messages
- ✅ PWA-ready meta tags

---

## Cost Calculation Logic
```python
petrol_needed = distance / mileage
total_cost = petrol_needed * petrol_price
pillion_share = total_cost * 0.5
if pillion_share > 75:
    pillion_share = 75  # ₹75 maximum cap
```
