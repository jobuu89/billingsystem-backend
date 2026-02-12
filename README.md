# Billing System Backend

A complete billing system backend built with Python and Flask. This system provides RESTful APIs for managing customers, products, invoices, payments, and subscriptions.

## Features

- **Customer Management** - Create, update, and manage customer profiles
- **Product Catalog** - Manage products and services with pricing
- **Invoice Generation** - Create and send invoices with line items
- **Payment Processing** - Record payments and process refunds
- **Subscription Management** - Handle recurring billing subscriptions
- **Dashboard Analytics** - Revenue tracking and business insights
- **Tax Rate Management** - Configure tax rates for different regions

## Tech Stack

- **Framework**: Flask 3.0
- **Database**: SQLite (easily switchable to PostgreSQL)
- **ORM**: SQLAlchemy
- **CORS**: Flask-CORS
- **Payment Gateway**: Stripe integration ready

## Getting Started

### Prerequisites

- Python 3.8+
- pip

### Installation

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Run the application
python app.py
```

The server will start at `http://localhost:5000`

## API Endpoints

### Health Check
```
GET /api/health
```
Returns the health status of the API.

### Customers
```
POST   /api/customers              - Create a new customer
GET    /api/customers              - List all customers (with pagination)
GET    /api/customers/<id>        - Get customer details
PUT    /api/customers/<id>        - Update customer
DELETE /api/customers/<id>        - Delete customer (soft delete)
GET    /api/customers/<id>/invoices    - Get customer's invoices
GET    /api/customers/<id>/subscriptions - Get customer's subscriptions
GET    /api/customers/<id>/payments     - Get customer's payments
```

**Create Customer Request Body:**
```json
{
  "email": "customer@example.com",
  "name": "John Doe",
  "phone": "+1234567890",
  "company": "Acme Corp",
  "address": "123 Main St",
  "city": "Nairobi",
  "state": "Nairobi County",
  "country": "KE",
  "postal_code": "00100",
  "tax_id": "KRA-PIN-12345",
  "notes": "VIP customer"
}
```

### Products
```
POST   /api/products              - Create a new product
GET    /api/products              - List all products
GET    /api/products/<id>         - Get product details
PUT    /api/products/<id>         - Update product
DELETE /api/products/<id>         - Delete product (soft delete)
```

**Create Product Request Body:**
```json
{
  "name": "Web Development Service",
  "sku": "WEB-001",
  "description": "Hourly web development service",
  "unit_price": 150.00,
  "currency": "KES",
  "category": "Services",
  "tax_rate": 16.0,
  "quantity": 100
}
```

### Invoices
```
POST   /api/invoices              - Create a new invoice
GET    /api/invoices              - List all invoices (with filters)
GET    /api/invoices/<id>         - Get invoice details
PUT    /api/invoices/<id>         - Update invoice (draft only)
DELETE /api/invoices/<id>         - Delete invoice (draft only)
POST   /api/invoices/<id>/send    - Send invoice
POST   /api/invoices/<id>/mark-paid  - Mark invoice as paid
POST   /api/invoices/<id>/items   - Add item to invoice
DELETE /api/invoices/<id>/items/<item_id> - Delete item from invoice
GET    /api/invoices/overdue      - Get overdue invoices
GET    /api/invoices/summary      - Get invoice statistics
```

**Create Invoice Request Body:**
```json
{
  "customer_id": 1,
  "issue_date": "2024-01-15",
  "due_days": 30,
  "currency": "KES",
  "notes": "Payment due within 30 days",
  "terms": "Net 30",
  "discount": 500.00,
  "items": [
    {
      "product_id": 1,
      "quantity": 10,
      "description": "Custom description (optional)"
    }
  ]
}
```

### Payments
```
POST   /api/payments              - Create a new payment
GET    /api/payments              - List all payments (with filters)
GET    /api/payments/<id>         - Get payment details
POST   /api/payments/<id>/refund  - Refund a payment
GET    /api/payments/summary       - Get payment statistics
GET    /api/payments/by-customer/<id>   - Get customer's payments
GET    /api/payments/by-invoice/<id>    - Get invoice's payments
```

**Create Payment Request Body:**
```json
{
  "customer_id": 1,
  "invoice_id": 1,
  "amount": 15000.00,
  "currency": "KES",
  "payment_method": "mpesa",
  "notes": "Payment for invoice INV-001"
}
```

**Refund Payment Request Body:**
```json
{
  "amount": 1000.00,
  "reason": "Customer request"
}
```

### Subscriptions
```
POST   /api/subscriptions              - Create a new subscription
GET    /api/subscriptions               - List all subscriptions
GET    /api/subscriptions/<id>          - Get subscription details
PUT    /api/subscriptions/<id>          - Update subscription
DELETE /api/subscriptions/<id>          - Cancel subscription
POST   /api/subscriptions/<id>/pause   - Pause subscription
POST   /api/subscriptions/<id>/resume   - Resume subscription
POST   /api/subscriptions/<id>/items    - Add item to subscription
DELETE /api/subscriptions/<id>/items/<item_id> - Delete item from subscription
GET    /api/subscriptions/due-today     - Get subscriptions due for billing
GET    /api/subscriptions/summary       - Get subscription statistics
```

**Create Subscription Request Body:**
```json
{
  "customer_id": 1,
  "name": "Premium Plan",
  "billing_cycle": "monthly",
  "start_date": "2024-01-15",
  "auto_renew": true,
  "notes": "Annual contract",
  "items": [
    {
      "product_id": 1,
      "quantity": 1,
      "description": "Service subscription"
    }
  ]
}
```

### Dashboard
```
GET /api/dashboard/overview         - Dashboard overview statistics
GET /api/dashboard/revenue-chart    - Revenue data for charts
GET /api/dashboard/invoices-chart   - Invoice status distribution
GET /api/dashboard/top-customers     - Top customers by revenue
GET /api/dashboard/recent-activity  - Recent activity feed
GET /api/dashboard/upcoming-billing - Upcoming subscription billings
```

### Tax Rates
```
POST   /api/tax-rates               - Create a new tax rate
GET    /api/tax-rates               - List all tax rates
GET    /api/tax-rates/<id>          - Get tax rate details
PUT    /api/tax-rates/<id>          - Update tax rate
DELETE /api/tax-rates/<id>          - Delete tax rate
```

**Create Tax Rate Request Body:**
```json
{
  "name": "Standard VAT",
  "rate": 16.00,
  "country_code": "KE",
  "description": "Standard Kenya VAT rate"
}
```

### Default Kenya Tax Rates

The system comes pre-configured with Kenya tax rates (country_code: "KE"):

| Tax Name | Rate | Description |
|----------|------|-------------|
| Standard VAT | 16% | Standard Kenya VAT rate |
| PAYE - Up to KES 24,000 | 10% | Income tax bracket |
| PAYE - KES 24,001 - 32,333 | 15% | Income tax bracket |
| PAYE - KES 32,334 - 38,000 | 20% | Income tax bracket |
| PAYE - KES 38,001 - 48,000 | 25% | Income tax bracket |
| PAYE - Above KES 48,000 | 30% | Income tax bracket |
| Corporate Tax | 30% | Corporate income tax |
| Turnover Tax | 3% | Turnover tax for small businesses |
| Export VAT | 0% | Zero-rated export VAT |
| Exempt | 0% | Exempt from VAT |

## Invoice Statuses
- `draft` - Invoice is being prepared
- `sent` - Invoice has been sent to customer
- `paid` - Invoice has been paid in full
- `overdue` - Invoice is past due date
- `cancelled` - Invoice has been cancelled

## Payment Statuses
- `pending` - Payment is being processed
- `completed` - Payment was successful
- `failed` - Payment failed
- `refunded` - Payment was refunded

## Subscription Statuses
- `active` - Subscription is active
- `paused` - Subscription is temporarily paused
- `cancelled` - Subscription has been cancelled
- `expired` - Subscription has expired

## Response Format

All responses follow this format:
```json
{
  "message": "Success message",
  "data": { ... }  // or the main object
}
```

Error responses:
```json
{
  "error": "Error type",
  "message": "Detailed error message"
}
```

## Testing with cURL

### Create a Customer
```bash
curl -X POST http://localhost:5000/api/customers \
  -H "Content-Type: application/json" \
  -d '{"email":"test@example.com","name":"John Doe","company":"Acme Inc","country":"KE"}'
```

### List Customers
```bash
curl http://localhost:5000/api/customers?page=1&per_page=10
```

### Create an Invoice
```bash
curl -X POST http://localhost:5000/api/invoices \
  -H "Content-Type: application/json" \
  -d '{"customer_id":1,"items":[{"product_id":1,"quantity":10}],"due_days":30}'
```

### Record a Payment
```bash
curl -X POST http://localhost:5000/api/payments \
  -H "Content-Type: application/json" \
  -d '{"customer_id":1,"invoice_id":1,"amount":15000.00,"payment_method":"mpesa"}'
```

### View Kenya Tax Rates
```bash
curl http://localhost:5000/api/tax-rates
```

## Environment Variables

Create a `.env` file for production settings:

```env
FLASK_ENV=production
SECRET_KEY=your-secret-key
DATABASE_URI=postgresql://user:password@localhost/billing_system
STRIPE_SECRET_KEY=sk_test_xxx
STRIPE_PUBLISHABLE_KEY=pk_test_xxx
STRIPE_WEBHOOK_SECRET=whsec_xxx
```

## License

MIT License
