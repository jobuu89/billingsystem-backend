# Billing System Backend - Installation Guide

## Prerequisites
- Python 3.8 or higher
- pip package manager

## Installation Steps

### 1. Create Virtual Environment
```bash
python3 -m venv venv
```

### 2. Activate Virtual Environment
On Linux/Mac:
```bash
source venv/bin/activate
```

On Windows:
```bash
venv\Scripts\activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

## Running the Application

### 1. Start the Server
```bash
python app.py
```

### 2. Access the API
- API Base URL: http://localhost:5000
- Health Check: http://localhost:5000/api/health

## Development Mode

For development, you can use Flask's debug mode:
```bash
FLASK_ENV=development python app.py
```

Or set environment variables in a `.env` file:
```
FLASK_ENV=development
SECRET_KEY=your-secret-key
DATABASE_URI=sqlite:///billing_system.db
STRIPE_SECRET_KEY=sk_test_your_key
```

## Dependencies Included
- Flask==3.0.0 - Web framework
- Flask-SQLAlchemy==3.1.1 - Database ORM
- Flask-Migrate==4.0.5 - Database migrations
- Flask-Cors==4.0.0 - CORS support
- SQLAlchemy==2.0.23 - Database toolkit
- python-dotenv==1.0.0 - Environment variables
- stripe==7.8.0 - Payment gateway integration
- python-dateutil==2.8.2 - Date utilities
- gunicorn==21.2.0 - Production WSGI server
- Werkzeug==3.0.1 - WSGI utilities

## Testing the API

### Create a Customer
```bash
curl -X POST http://localhost:5000/api/customers \
  -H "Content-Type: application/json" \
  -d '{
    "email": "customer@example.com",
    "name": "John Doe",
    "company": "Acme Inc"
  }'
```

### List Customers
```bash
curl http://localhost:5000/api/customers
```

### Health Check
```bash
curl http://localhost:5000/api/health
```

## Project Structure
```
billingsystem-backend/
├── app.py                 # Main Flask application
├── config.py              # Configuration settings
├── models.py              # Database models
├── requirements.txt       # Python dependencies
├── INSTALL.md            # This file
├── routes/
│   ├── customers.py       # Customer endpoints
│   ├── products.py        # Product endpoints
│   ├── invoices.py        # Invoice endpoints
│   ├── payments.py        # Payment endpoints
│   ├── subscriptions.py  # Subscription endpoints
│   ├── dashboard.py       # Dashboard endpoints
│   └── tax_rates.py      # Tax rate endpoints
└── venv/                  # Virtual environment (created after install)
```

