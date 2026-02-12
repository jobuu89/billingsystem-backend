"""
Database models for Billing System Backend
"""
from datetime import datetime
from decimal import Decimal
from sqlalchemy import CheckConstraint
from extensions import db


class Customer(db.Model):
    """Customer model for storing customer information"""
    
    __tablename__ = 'customers'
    
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    name = db.Column(db.String(200), nullable=False)
    phone = db.Column(db.String(20), nullable=True)
    company = db.Column(db.String(200), nullable=True)
    address = db.Column(db.Text, nullable=True)
    city = db.Column(db.String(100), nullable=True)
    state = db.Column(db.String(100), nullable=True)
    country = db.Column(db.String(100), nullable=True)
    postal_code = db.Column(db.String(20), nullable=True)
    tax_id = db.Column(db.String(50), nullable=True)
    stripe_customer_id = db.Column(db.String(100), nullable=True, index=True)
    notes = db.Column(db.Text, nullable=True)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    invoices = db.relationship('Invoice', backref='customer', lazy='dynamic')
    subscriptions = db.relationship('Subscription', backref='customer', lazy='dynamic')
    payments = db.relationship('Payment', backref='customer', lazy='dynamic')
    
    def to_dict(self):
        """Convert customer to dictionary"""
        return {
            'id': self.id,
            'email': self.email,
            'name': self.name,
            'phone': self.phone,
            'company': self.company,
            'address': self.address,
            'city': self.city,
            'state': self.state,
            'country': self.country,
            'postal_code': self.postal_code,
            'tax_id': self.tax_id,
            'stripe_customer_id': self.stripe_customer_id,
            'notes': self.notes,
            'is_active': self.is_active,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
    
    def __repr__(self):
        return f'<Customer {self.name}>'


class Product(db.Model):
    """Product/Service model for catalog management"""
    
    __tablename__ = 'products'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=True)
    sku = db.Column(db.String(100), unique=True, nullable=False, index=True)
    unit_price = db.Column(db.Numeric(10, 2), nullable=False)
    currency = db.Column(db.String(3), default='USD')
    quantity = db.Column(db.Integer, default=0)
    category = db.Column(db.String(100), nullable=True)
    tax_rate = db.Column(db.Numeric(5, 2), default=0)
    is_active = db.Column(db.Boolean, default=True)
    image_url = db.Column(db.String(500), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    invoice_items = db.relationship('InvoiceItem', backref='product', lazy='dynamic')
    subscription_items = db.relationship('SubscriptionItem', backref='product', lazy='dynamic')
    
    def to_dict(self):
        """Convert product to dictionary"""
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'sku': self.sku,
            'unit_price': float(self.unit_price),
            'currency': self.currency,
            'quantity': self.quantity,
            'category': self.category,
            'tax_rate': float(self.tax_rate),
            'is_active': self.is_active,
            'image_url': self.image_url,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
    
    def __repr__(self):
        return f'<Product {self.sku}>'


class Invoice(db.Model):
    """Invoice model for billing"""
    
    __tablename__ = 'invoices'
    
    id = db.Column(db.Integer, primary_key=True)
    invoice_number = db.Column(db.String(50), unique=True, nullable=False, index=True)
    customer_id = db.Column(db.Integer, db.ForeignKey('customers.id'), nullable=False)
    
    # Invoice details
    issue_date = db.Column(db.Date, nullable=False)
    due_date = db.Column(db.Date, nullable=False)
    status = db.Column(db.String(20), default='draft', index=True)  # draft, sent, paid, overdue, cancelled
    
    # Financial fields
    subtotal = db.Column(db.Numeric(10, 2), default=0)
    tax_total = db.Column(db.Numeric(10, 2), default=0)
    discount = db.Column(db.Numeric(10, 2), default=0)
    total = db.Column(db.Numeric(10, 2), default=0)
    amount_paid = db.Column(db.Numeric(10, 2), default=0)
    amount_due = db.Column(db.Numeric(10, 2), default=0)
    currency = db.Column(db.String(3), default='USD')
    
    # Stripe integration
    stripe_invoice_id = db.Column(db.String(100), nullable=True, index=True)
    stripe_payment_intent_id = db.Column(db.String(100), nullable=True)
    
    # Notes and terms
    notes = db.Column(db.Text, nullable=True)
    terms = db.Column(db.Text, nullable=True)
    
    # Timestamps
    sent_at = db.Column(db.DateTime, nullable=True)
    paid_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    items = db.relationship('InvoiceItem', backref='invoice', lazy='dynamic', cascade='all, delete-orphan')
    payments = db.relationship('Payment', backref='invoice', lazy='dynamic')
    
    __table_args__ = (
        CheckConstraint('amount_due >= 0', name='check_amount_due_non_negative'),
    )
    
    def to_dict(self):
        """Convert invoice to dictionary"""
        return {
            'id': self.id,
            'invoice_number': self.invoice_number,
            'customer_id': self.customer_id,
            'issue_date': self.issue_date.isoformat() if self.issue_date else None,
            'due_date': self.due_date.isoformat() if self.due_date else None,
            'status': self.status,
            'subtotal': float(self.subtotal),
            'tax_total': float(self.tax_total),
            'discount': float(self.discount),
            'total': float(self.total),
            'amount_paid': float(self.amount_paid),
            'amount_due': float(self.amount_due),
            'currency': self.currency,
            'stripe_invoice_id': self.stripe_invoice_id,
            'notes': self.notes,
            'terms': self.terms,
            'sent_at': self.sent_at.isoformat() if self.sent_at else None,
            'paid_at': self.paid_at.isoformat() if self.paid_at else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'items': [item.to_dict() for item in self.items]
        }
    
    def __repr__(self):
        return f'<Invoice {self.invoice_number}>'


class InvoiceItem(db.Model):
    """Individual items within an invoice"""
    
    __tablename__ = 'invoice_items'
    
    id = db.Column(db.Integer, primary_key=True)
    invoice_id = db.Column(db.Integer, db.ForeignKey('invoices.id'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=True)
    
    description = db.Column(db.String(500), nullable=False)
    quantity = db.Column(db.Integer, nullable=False, default=1)
    unit_price = db.Column(db.Numeric(10, 2), nullable=False)
    tax_rate = db.Column(db.Numeric(5, 2), default=0)
    tax_amount = db.Column(db.Numeric(10, 2), default=0)
    subtotal = db.Column(db.Numeric(10, 2), default=0)
    total = db.Column(db.Numeric(10, 2), default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def calculate_totals(self):
        """Calculate line item totals"""
        self.subtotal = self.quantity * self.unit_price
        self.tax_amount = self.subtotal * (self.tax_rate / 100)
        self.total = self.subtotal + self.tax_amount
    
    def to_dict(self):
        """Convert invoice item to dictionary"""
        return {
            'id': self.id,
            'invoice_id': self.invoice_id,
            'product_id': self.product_id,
            'description': self.description,
            'quantity': self.quantity,
            'unit_price': float(self.unit_price),
            'tax_rate': float(self.tax_rate),
            'tax_amount': float(self.tax_amount),
            'subtotal': float(self.subtotal),
            'total': float(self.total),
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
    
    def __repr__(self):
        return f'<InvoiceItem {self.id}>'


class Payment(db.Model):
    """Payment records"""
    
    __tablename__ = 'payments'
    
    id = db.Column(db.Integer, primary_key=True)
    payment_number = db.Column(db.String(50), unique=True, nullable=False, index=True)
    customer_id = db.Column(db.Integer, db.ForeignKey('customers.id'), nullable=False)
    invoice_id = db.Column(db.Integer, db.ForeignKey('invoices.id'), nullable=True)
    
    amount = db.Column(db.Numeric(10, 2), nullable=False)
    currency = db.Column(db.String(3), default='USD')
    payment_method = db.Column(db.String(50), nullable=True)  # credit_card, bank_transfer, cash, stripe
    status = db.Column(db.String(20), default='pending', index=True)  # pending, completed, failed, refunded
    
    # Stripe integration
    stripe_payment_intent_id = db.Column(db.String(100), nullable=True, index=True)
    stripe_charge_id = db.Column(db.String(100), nullable=True)
    
    # Refund information
    refunded = db.Column(db.Boolean, default=False)
    refund_amount = db.Column(db.Numeric(10, 2), default=0)
    refund_reason = db.Column(db.Text, nullable=True)
    
    notes = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def to_dict(self):
        """Convert payment to dictionary"""
        return {
            'id': self.id,
            'payment_number': self.payment_number,
            'customer_id': self.customer_id,
            'invoice_id': self.invoice_id,
            'amount': float(self.amount),
            'currency': self.currency,
            'payment_method': self.payment_method,
            'status': self.status,
            'stripe_payment_intent_id': self.stripe_payment_intent_id,
            'stripe_charge_id': self.stripe_charge_id,
            'refunded': self.refunded,
            'refund_amount': float(self.refund_amount),
            'refund_reason': self.refund_reason,
            'notes': self.notes,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
    
    def __repr__(self):
        return f'<Payment {self.payment_number}>'


class Subscription(db.Model):
    """Subscription model for recurring billing"""
    
    __tablename__ = 'subscriptions'
    
    id = db.Column(db.Integer, primary_key=True)
    subscription_number = db.Column(db.String(50), unique=True, nullable=False, index=True)
    customer_id = db.Column(db.Integer, db.ForeignKey('customers.id'), nullable=False)
    
    name = db.Column(db.String(200), nullable=False)  # e.g., "Premium Plan"
    status = db.Column(db.String(20), default='active', index=True)  # active, paused, cancelled, expired
    
    # Billing cycle
    billing_cycle = db.Column(db.String(20), nullable=False)  # monthly, quarterly, yearly
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date, nullable=True)
    next_billing_date = db.Column(db.Date, nullable=True, index=True)
    
    # Pricing
    currency = db.Column(db.String(3), default='USD')
    subtotal = db.Column(db.Numeric(10, 2), default=0)
    tax_total = db.Column(db.Numeric(10, 2), default=0)
    total = db.Column(db.Numeric(10, 2), default=0)
    
    # Stripe integration
    stripe_subscription_id = db.Column(db.String(100), nullable=True, index=True)
    stripe_customer_id = db.Column(db.String(100), nullable=True)
    
    # Auto-renewal
    auto_renew = db.Column(db.Boolean, default=True)
    notes = db.Column(db.Text, nullable=True)
    cancelled_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    items = db.relationship('SubscriptionItem', backref='subscription', lazy='dynamic', cascade='all, delete-orphan')
    
    def to_dict(self):
        """Convert subscription to dictionary"""
        return {
            'id': self.id,
            'subscription_number': self.subscription_number,
            'customer_id': self.customer_id,
            'name': self.name,
            'status': self.status,
            'billing_cycle': self.billing_cycle,
            'start_date': self.start_date.isoformat() if self.start_date else None,
            'end_date': self.end_date.isoformat() if self.end_date else None,
            'next_billing_date': self.next_billing_date.isoformat() if self.next_billing_date else None,
            'currency': self.currency,
            'subtotal': float(self.subtotal),
            'tax_total': float(self.tax_total),
            'total': float(self.total),
            'stripe_subscription_id': self.stripe_subscription_id,
            'auto_renew': self.auto_renew,
            'notes': self.notes,
            'cancelled_at': self.cancelled_at.isoformat() if self.cancelled_at else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'items': [item.to_dict() for item in self.items]
        }
    
    def __repr__(self):
        return f'<Subscription {self.subscription_number}>'


class SubscriptionItem(db.Model):
    """Items within a subscription"""
    
    __tablename__ = 'subscription_items'
    
    id = db.Column(db.Integer, primary_key=True)
    subscription_id = db.Column(db.Integer, db.ForeignKey('subscriptions.id'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=True)
    
    description = db.Column(db.String(500), nullable=False)
    quantity = db.Column(db.Integer, default=1)
    unit_price = db.Column(db.Numeric(10, 2), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        """Convert subscription item to dictionary"""
        return {
            'id': self.id,
            'subscription_id': self.subscription_id,
            'product_id': self.product_id,
            'description': self.description,
            'quantity': self.quantity,
            'unit_price': float(self.unit_price),
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
    
    def __repr__(self):
        return f'<SubscriptionItem {self.id}>'


class TaxRate(db.Model):
    """Tax rates for different regions"""
    
    __tablename__ = 'tax_rates'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    rate = db.Column(db.Numeric(5, 2), nullable=False)
    country_code = db.Column(db.String(2), nullable=True)  # e.g., 'US', 'CA'
    state_code = db.Column(db.String(10), nullable=True)  # e.g., 'CA', 'NY'
    description = db.Column(db.Text, nullable=True)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        """Convert tax rate to dictionary"""
        return {
            'id': self.id,
            'name': self.name,
            'rate': float(self.rate),
            'country_code': self.country_code,
            'state_code': self.state_code,
            'description': self.description,
            'is_active': self.is_active,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
    
    def __repr__(self):
        return f'<TaxRate {self.name}: {self.rate}%>'

