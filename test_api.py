"""
Billing System API Test Suite
Comprehensive testing script for all API endpoints
"""
import requests
import json
import time

# Configuration
BASE_URL = "http://localhost:5000/api"
HEADERS = {"Content-Type": "application/json"}

# Store IDs for testing
customer_id = None
product_id = None
invoice_id = None
payment_id = None
subscription_id = None
tax_rate_id = None


def print_response(response, endpoint):
    """Helper to print formatted response"""
    print(f"\n{'='*60}")
    print(f"Endpoint: {endpoint}")
    print(f"Status: {response.status_code}")
    print(f"{'='*60}")
    try:
        print(json.dumps(response.json(), indent=2))
    except:
        print(response.text)
    return response.json()


def test_health_check():
    """Test health check endpoint"""
    print("\n\n" + "🔍 Testing Health Check")
    print("-" * 40)
    response = requests.get(f"{BASE_URL}/health")
    print_response(response, "GET /api/health")
    return response.status_code == 200


def test_tax_rates():
    """Test tax rates endpoints"""
    global tax_rate_id
    print("\n\n" + "🔍 Testing Tax Rates")
    print("-" * 40)
    
    # Get all tax rates
    response = requests.get(f"{BASE_URL}/tax-rates")
    data = print_response(response, "GET /api/tax-rates")
    if data.get('tax_rates'):
        tax_rate_id = data['tax_rates'][0]['id']
    
    # Create new tax rate
    tax_data = {
        "name": "Custom Tax",
        "rate": 5.00,
        "country_code": "KE",
        "state_code": "MC",
        "description": "Custom test tax rate"
    }
    response = requests.post(f"{BASE_URL}/tax-rates", json=tax_data, headers=HEADERS)
    data = print_response(response, "POST /api/tax-rates")
    if data.get('tax_rate'):
        tax_rate_id = data['tax_rate']['id']
    
    # Get single tax rate
    if tax_rate_id:
        response = requests.get(f"{BASE_URL}/tax-rates/{tax_rate_id}")
        print_response(response, f"GET /api/tax-rates/{tax_rate_id}")
    
    return True


def test_customers():
    """Test customer endpoints"""
    global customer_id
    print("\n\n" + "🔍 Testing Customers")
    print("-" * 40)
    
    # Create customer
    customer_data = {
        "email": f"test{int(time.time())}@example.com",
        "name": "John Doe",
        "phone": "+254712345678",
        "company": "Acme Kenya Ltd",
        "address": "123 Moi Avenue",
        "city": "Nairobi",
        "state": "Nairobi County",
        "country": "KE",
        "postal_code": "00100",
        "tax_id": "KRA-PIN-123456",
        "notes": "Test customer for API"
    }
    response = requests.post(f"{BASE_URL}/customers", json=customer_data, headers=HEADERS)
    data = print_response(response, "POST /api/customers")
    if data.get('customer'):
        customer_id = data['customer']['id']
    
    # List customers
    response = requests.get(f"{BASE_URL}/customers")
    print_response(response, "GET /api/customers")
    
    # Get single customer
    if customer_id:
        response = requests.get(f"{BASE_URL}/customers/{customer_id}")
        print_response(response, f"GET /api/customers/{customer_id}")
        
        # Get customer invoices
        response = requests.get(f"{BASE_URL}/customers/{customer_id}/invoices")
        print_response(response, f"GET /api/customers/{customer_id}/invoices")
        
        # Get customer subscriptions
        response = requests.get(f"{BASE_URL}/customers/{customer_id}/subscriptions")
        print_response(response, f"GET /api/customers/{customer_id}/subscriptions")
        
        # Get customer payments
        response = requests.get(f"{BASE_URL}/customers/{customer_id}/payments")
        print_response(response, f"GET /api/customers/{customer_id}/payments")
    
    # Update customer
    if customer_id:
        update_data = {"name": "John Doe Updated", "phone": "+254798765432"}
        response = requests.put(f"{BASE_URL}/customers/{customer_id}", json=update_data, headers=HEADERS)
        print_response(response, f"PUT /api/customers/{customer_id}")
    
    return customer_id is not None


def test_products():
    """Test product endpoints"""
    global product_id
    print("\n\n" + "🔍 Testing Products")
    print("-" * 40)
    
    # Create product
    product_data = {
        "name": "Web Development Service",
        "sku": f"WEB-{int(time.time())}",
        "description": "Professional web development services",
        "unit_price": 15000.00,
        "currency": "KES",
        "category": "Services",
        "tax_rate": 16.0,
        "quantity": 100
    }
    response = requests.post(f"{BASE_URL}/products", json=product_data, headers=HEADERS)
    data = print_response(response, "POST /api/products")
    if data.get('product'):
        product_id = data['product']['id']
    
    # List products
    response = requests.get(f"{BASE_URL}/products")
    print_response(response, "GET /api/products")
    
    # Get single product
    if product_id:
        response = requests.get(f"{BASE_URL}/products/{product_id}")
        print_response(response, f"GET /api/products/{product_id}")
    
    # Update product
    if product_id:
        update_data = {"unit_price": 17500.00, "quantity": 50}
        response = requests.put(f"{BASE_URL}/products/{product_id}", json=update_data, headers=HEADERS)
        print_response(response, f"PUT /api/products/{product_id}")
    
    return product_id is not None


def test_invoices():
    """Test invoice endpoints"""
    global invoice_id
    print("\n\n" + "🔍 Testing Invoices")
    print("-" * 40)
    
    # Create invoice
    invoice_data = {
        "customer_id": customer_id,
        "due_days": 30,
        "currency": "KES",
        "notes": "Payment due within 30 days",
        "terms": "Net 30",
        "discount": 500.00,
        "items": [
            {
                "product_id": product_id,
                "quantity": 5
            }
        ]
    }
    response = requests.post(f"{BASE_URL}/invoices", json=invoice_data, headers=HEADERS)
    data = print_response(response, "POST /api/invoices")
    if data.get('invoice'):
        invoice_id = data['invoice']['id']
    
    # List invoices
    response = requests.get(f"{BASE_URL}/invoices")
    print_response(response, "GET /api/invoices")
    
    # Get single invoice
    if invoice_id:
        response = requests.get(f"{BASE_URL}/invoices/{invoice_id}")
        print_response(response, f"GET /api/invoices/{invoice_id}")
        
        # Send invoice
        response = requests.post(f"{BASE_URL}/invoices/{invoice_id}/send")
        print_response(response, f"POST /api/invoices/{invoice_id}/send")
    
    # Get overdue invoices
    response = requests.get(f"{BASE_URL}/invoices/overdue")
    print_response(response, "GET /api/invoices/overdue")
    
    # Get invoice summary
    response = requests.get(f"{BASE_URL}/invoices/summary")
    print_response(response, "GET /api/invoices/summary")
    
    # Add item to invoice
    if invoice_id:
        item_data = {"product_id": product_id, "quantity": 3, "description": "Additional service"}
        response = requests.post(f"{BASE_URL}/invoices/{invoice_id}/items", json=item_data, headers=HEADERS)
        print_response(response, f"POST /api/invoices/{invoice_id}/items")
    
    return invoice_id is not None


def test_payments():
    """Test payment endpoints"""
    global payment_id
    print("\n\n" + "🔍 Testing Payments")
    print("-" * 40)
    
    # Create payment
    payment_data = {
        "customer_id": customer_id,
        "invoice_id": invoice_id,
        "amount": 50000.00,
        "currency": "KES",
        "payment_method": "mpesa",
        "notes": "Payment via M-Pesa"
    }
    response = requests.post(f"{BASE_URL}/payments", json=payment_data, headers=HEADERS)
    data = print_response(response, "POST /api/payments")
    if data.get('payment'):
        payment_id = data['payment']['id']
    
    # List payments
    response = requests.get(f"{BASE_URL}/payments")
    print_response(response, "GET /api/payments")
    
    # Get single payment
    if payment_id:
        response = requests.get(f"{BASE_URL}/payments/{payment_id}")
        print_response(response, f"GET /api/payments/{payment_id}")
        
        # Get payments by customer
        response = requests.get(f"{BASE_URL}/payments/by-customer/{customer_id}")
        print_response(response, f"GET /api/payments/by-customer/{customer_id}")
        
        # Get payments by invoice
        response = requests.get(f"{BASE_URL}/payments/by-invoice/{invoice_id}")
        print_response(response, f"GET /api/payments/by-invoice/{invoice_id}")
        
        # Mark invoice as paid
        response = requests.post(f"{BASE_URL}/invoices/{invoice_id}/mark-paid")
        print_response(response, f"POST /api/invoices/{invoice_id}/mark-paid")
    
    # Get payment summary
    response = requests.get(f"{BASE_URL}/payments/summary")
    print_response(response, "GET /api/payments/summary")
    
    # Refund payment
    if payment_id:
        refund_data = {"amount": 5000.00, "reason": "Partial refund requested"}
        response = requests.post(f"{BASE_URL}/payments/{payment_id}/refund", json=refund_data, headers=HEADERS)
        print_response(response, f"POST /api/payments/{payment_id}/refund")
    
    return payment_id is not None


def test_subscriptions():
    """Test subscription endpoints"""
    global subscription_id
    print("\n\n" + "🔍 Testing Subscriptions")
    print("-" * 40)
    
    # Create subscription
    subscription_data = {
        "customer_id": customer_id,
        "name": "Premium Hosting Plan",
        "billing_cycle": "monthly",
        "start_date": "2024-01-15",
        "auto_renew": True,
        "notes": "Annual contract",
        "items": [
            {
                "product_id": product_id,
                "quantity": 1,
                "description": "Premium hosting service"
            }
        ]
    }
    response = requests.post(f"{BASE_URL}/subscriptions", json=subscription_data, headers=HEADERS)
    data = print_response(response, "POST /api/subscriptions")
    if data.get('subscription'):
        subscription_id = data['subscription']['id']
    
    # List subscriptions
    response = requests.get(f"{BASE_URL}/subscriptions")
    print_response(response, "GET /api/subscriptions")
    
    # Get single subscription
    if subscription_id:
        response = requests.get(f"{BASE_URL}/subscriptions/{subscription_id}")
        print_response(response, f"GET /api/subscriptions/{subscription_id}")
        
        # Pause subscription
        response = requests.post(f"{BASE_URL}/subscriptions/{subscription_id}/pause")
        print_response(response, f"POST /api/subscriptions/{subscription_id}/pause")
        
        # Resume subscription
        response = requests.post(f"{BASE_URL}/subscriptions/{subscription_id}/resume")
        print_response(response, f"POST /api/subscriptions/{subscription_id}/resume")
    
    # Get subscriptions due today
    response = requests.get(f"{BASE_URL}/subscriptions/due-today")
    print_response(response, "GET /api/subscriptions/due-today")
    
    # Get subscription summary
    response = requests.get(f"{BASE_URL}/subscriptions/summary")
    print_response(response, "GET /api/subscriptions/summary")
    
    return subscription_id is not None


def test_dashboard():
    """Test dashboard endpoints"""
    print("\n\n" + "🔍 Testing Dashboard")
    print("-" * 40)
    
    # Dashboard overview
    response = requests.get(f"{BASE_URL}/dashboard/overview")
    print_response(response, "GET /api/dashboard/overview")
    
    # Revenue chart
    response = requests.get(f"{BASE_URL}/dashboard/revenue-chart")
    print_response(response, "GET /api/dashboard/revenue-chart")
    
    # Invoices chart
    response = requests.get(f"{BASE_URL}/dashboard/invoices-chart")
    print_response(response, "GET /api/dashboard/invoices-chart")
    
    # Top customers
    response = requests.get(f"{BASE_URL}/dashboard/top-customers")
    print_response(response, "GET /api/dashboard/top-customers")
    
    # Recent activity
    response = requests.get(f"{BASE_URL}/dashboard/recent-activity")
    print_response(response, "GET /api/dashboard/recent-activity")
    
    # Upcoming billing
    response = requests.get(f"{BASE_URL}/dashboard/upcoming-billing")
    print_response(response, "GET /api/dashboard/upcoming-billing")
    
    return True


def test_delete_operations():
    """Test delete operations"""
    print("\n\n" + "🔍 Testing Delete Operations")
    print("-" * 40)
    
    # Delete item from invoice
    if invoice_id:
        response = requests.get(f"{BASE_URL}/invoices/{invoice_id}")
        invoice_data = response.json()
        if invoice_data.get('invoice') and invoice_data['invoice']['items']:
            item_id = invoice_data['invoice']['items'][0]['id']
            response = requests.delete(f"{BASE_URL}/invoices/{invoice_id}/items/{item_id}")
            print_response(response, f"DELETE /api/invoices/{invoice_id}/items/{item_id}")
    
    # Delete item from subscription
    if subscription_id:
        response = requests.get(f"{BASE_URL}/subscriptions/{subscription_id}")
        sub_data = response.json()
        if sub_data.get('subscription') and sub_data['subscription']['items']:
            item_id = sub_data['subscription']['items'][0]['id']
            response = requests.delete(f"{BASE_URL}/subscriptions/{subscription_id}/items/{item_id}")
            print_response(response, f"DELETE /api/subscriptions/{subscription_id}/items/{item_id}")
    
    # Delete subscription
    if subscription_id:
        response = requests.delete(f"{BASE_URL}/subscriptions/{subscription_id}")
        print_response(response, f"DELETE /api/subscriptions/{subscription_id}")
    
    # Delete invoice
    if invoice_id:
        response = requests.delete(f"{BASE_URL}/invoices/{invoice_id}")
        print_response(response, f"DELETE /api/invoices/{invoice_id}")
    
    # Delete product
    if product_id:
        response = requests.delete(f"{BASE_URL}/products/{product_id}")
        print_response(response, f"DELETE /api/products/{product_id}")
    
    # Delete customer
    if customer_id:
        response = requests.delete(f"{BASE_URL}/customers/{customer_id}")
        print_response(response, f"DELETE /api/customers/{customer_id}")
    
    # Delete tax rate
    if tax_rate_id:
        response = requests.delete(f"{BASE_URL}/tax-rates/{tax_rate_id}")
        print_response(response, f"DELETE /api/tax-rates/{tax_rate_id}")
    
    return True


def run_all_tests():
    """Run all API tests"""
    print("\n" + "="*60)
    print("🧪 BILLING SYSTEM API TEST SUITE")
    print("="*60)
    
    results = []
    
    # Run tests in order
    results.append(("Health Check", test_health_check()))
    results.append(("Tax Rates", test_tax_rates()))
    results.append(("Customers", test_customers()))
    results.append(("Products", test_products()))
    results.append(("Invoices", test_invoices()))
    results.append(("Payments", test_payments()))
    results.append(("Subscriptions", test_subscriptions()))
    results.append(("Dashboard", test_dashboard()))
    results.append(("Delete Operations", test_delete_operations()))
    
    # Print summary
    print("\n\n" + "="*60)
    print("📊 TEST SUMMARY")
    print("="*60)
    
    passed = 0
    failed = 0
    for name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{name:.<40} {status}")
        if result:
            passed += 1
        else:
            failed += 1
    
    print("-" * 60)
    print(f"Total: {len(results)} | Passed: {passed} | Failed: {failed}")
    print("="*60)
    
    return passed == len(results)


if __name__ == "__main__":
    import sys
    try:
        success = run_all_tests()
        sys.exit(0 if success else 1)
    except requests.exceptions.ConnectionError:
        print("\n❌ ERROR: Cannot connect to the server!")
        print("Please make sure the Flask app is running:")
        print("  cd /home/thug-life/mine/billingsystem-backend")
        print("  source venv/bin/activate")
        print("  python app.py")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        sys.exit(1)
