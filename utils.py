"""
Utility functions for Billing System
"""
import uuid
from datetime import datetime


def generate_unique_id():
    """Generate a unique ID for records"""
    return str(uuid.uuid4())[:8].upper()


def generate_invoice_number():
    """Generate a unique invoice number"""
    prefix = 'INV'
    unique_id = generate_unique_id()
    timestamp = datetime.now().strftime('%Y%m')
    return f"{prefix}-{timestamp}-{unique_id}"


def generate_payment_number():
    """Generate a unique payment number"""
    prefix = 'PAY'
    unique_id = generate_unique_id()
    timestamp = datetime.now().strftime('%Y%m%d')
    return f"{prefix}-{timestamp}-{unique_id}"


def generate_subscription_number():
    """Generate a unique subscription number"""
    prefix = 'SUB'
    unique_id = generate_unique_id()
    return f"{prefix}-{unique_id}"

