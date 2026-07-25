# 🩸 LifeLink - Blood Donation Management System

A web application for blood banks/NGOs to manage donor records: add, edit, delete,
search, filter, sort, and paginate through donor data.

## Tech Stack
- Python 3
- Flask
- Flask-SQLAlchemy
- SQLite
- Bootstrap 5
- Jinja2

## Features
- Dashboard with live summary cards (total donors, available donors, blood groups, cities)
- Full CRUD on donor records
- Search by name, phone, or city
- Filter by blood group, city, and availability (combinable)
- Sort by name, age, last donation date, or blood group
- Pagination (10 donors per page)
- Server-side form validation (10-digit phone, unique email, age 18-65, required fields)
- Flash messages on add/update/delete
- Responsive, mobile-friendly UI with Bootstrap 5
- Color-coded blood group badges and availability indicators

## Project Structure
```
blood-donation-management/
├── app.py                 # Routes / application logic
├── models.py               # Donor database model
├── requirements.txt
├── README.md
├── static/
│   ├── css/style.css
│   └── images/
└── templates/
    ├── base.html
    ├── dashboard.html
    ├── donors.html
    ├── add_donor.html
    ├── edit_donor.html
    └── about.html
```

## Setup & Run Locally

1. **Clone the repository**
   ```bash
   git clone <your-repo-url>
   cd blood-donation-management
   ```

2. **Create and activate a virtual environment**
   ```bash
   python -m venv venv

   # Windows
   venv\Scripts\activate

   # macOS/Linux
   source venv/bin/activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Run the app**
   ```bash
   python app.py
   ```
   The database (`instance/database.db`) is created automatically on first run.

5. **Open in browser**
   ```
   http://127.0.0.1:5000
   ```

## Database Schema (Donor)

| Field | Type |
|---|---|
| id | Integer (PK) |
| name | String |
| blood_group | String |
| age | Integer |
| gender | String |
| phone | String |
| email | String (unique) |
| city | String |
| last_donation | Date |
| available | Boolean |
| notes | Text |

## Author
Built by Dip as a learning project.
