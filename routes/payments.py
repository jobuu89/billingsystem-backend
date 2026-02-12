"""
Payment management routes
"""
from flask import Blueprint, request, jsonify
from datetime import datetime
from decimal import Decimal
from models import db, Payment, Invoice, Customer
from utils import generate_payment_number


payments_bp = Blueprint('payments', __name__)


@payments_bp.route('', methods=['POST'])
def create_payment():
    """Create a new payment"""
    data = request.get_json()
    
    if not data:
        return jsonify({'error': 'No data provided'}), 400
    
    # Required fields
    if not data.get('customer_id'):
        return jsonify({'error': 'Customer ID is required'}), 400
    if not data.get('amount'):
        return jsonify({'error': 'Amount is required'}), 400
    
    # Verify customer exists
    customer = Customer.query.get(data['customer_id'])
    if not customer:
        return jsonify({'error': 'Customer not found'}), 404
    
    try:
        payment = Payment(
            payment_number=generate_payment_number(),
            customer_id=data['customer_id'],
            invoice_id=data.get('invoice_id'),
            amount=Decimal(str(data['amount'])),
            currency=data.get('currency', 'USD'),
            payment_method=data.get('payment_method'),
            notes=data.get('notes'),
            status='completed'
        )
        
        db.session.add(payment)
        db.session.flush()
        
        # Update invoice if provided
        if payment.invoice_id:
            invoice = Invoice.query.get(payment.invoice_id)
            if invoice:
                invoice.amount_paid += payment.amount
                invoice.amount_due = invoice.total - invoice.amount_paid
                
                if invoice.amount_due <= 0:
                    invoice.status = 'paid'
                    invoice.paid_at = datetime.utcnow()
                elif invoice.status == 'draft':
                    invoice.status = 'sent'
        
        db.session.commit()
        
        return jsonify({
            'message': 'Payment recorded successfully',
            'payment': payment.to_dict()
        }), 201
    
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@payments_bp.route('', methods=['GET'])
def get_payments():
    """Get all payments with pagination"""
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    customer_id = request.args.get('customer_id')
    invoice_id = request.args.get('invoice_id')
    status = request.args.get('status')
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    
    query = Payment.query
    
    # Apply filters
    if customer_id:
        query = query.filter_by(customer_id=customer_id)
    
    if invoice_id:
        query = query.filter_by(invoice_id=invoice_id)
    
    if status:
        query = query.filter_by(status=status)
    
    if start_date:
        start = datetime.strptime(start_date, '%Y-%m-%d')
        query = query.filter(Payment.created_at >= start)
    
    if end_date:
        end = datetime.strptime(end_date, '%Y-%m-%d')
        query = query.filter(Payment.created_at <= end)
    
    # Pagination
    pagination = query.order_by(Payment.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    return jsonify({
        'payments': [p.to_dict() for p in pagination.items],
        'total': pagination.total,
        'page': pagination.page,
        'per_page': pagination.per_page,
        'pages': pagination.pages
    }), 200


@payments_bp.route('/<int:payment_id>', methods=['GET'])
def get_payment(payment_id):
    """Get a specific payment"""
    payment = Payment.query.get_or_404(payment_id)
    return jsonify({'payment': payment.to_dict()}), 200


@payments_bp.route('/<int:payment_id>/refund', methods=['POST'])
def refund_payment(payment_id):
    """Refund a payment"""
    payment = Payment.query.get_or_404(payment_id)
    data = request.get_json() or {}
    
    if payment.status != 'completed':
        return jsonify({'error': 'Payment cannot be refunded'}), 400
    
    if payment.refunded:
        return jsonify({'error': 'Payment already refunded'}), 400
    
    try:
        refund_amount = Decimal(str(data.get('amount', payment.amount)))
        
        # Validate refund amount
        if refund_amount > payment.amount:
            return jsonify({'error': 'Refund amount exceeds payment amount'}), 400
        
        payment.refunded = True
        payment.refund_amount = refund_amount
        payment.refund_reason = data.get('reason')
        payment.status = 'refunded'
        
        # Update associated invoice
        if payment.invoice_id:
            invoice = Invoice.query.get(payment.invoice_id)
            if invoice:
                invoice.amount_paid -= refund_amount
                invoice.amount_due = invoice.total - invoice.amount_paid
                invoice.status = 'sent' if invoice.amount_due > 0 else 'paid'
                invoice.paid_at = None
        
        db.session.commit()
        
        return jsonify({
            'message': 'Payment refunded successfully',
            'payment': payment.to_dict()
        }), 200
    
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@payments_bp.route('/summary', methods=['GET'])
def get_payment_summary():
    """Get payment summary statistics"""
    today = datetime.now()
    
    # Total counts
    total_payments = Payment.query.filter_by(status='completed').count()
    refunded_payments = Payment.query.filter_by(refunded=True).count()
    
    # Financial summary
    total_collected = Payment.query.filter_by(status='completed').with_entities(
        db.func.sum(Payment.amount)
    ).scalar() or 0
    
    total_refunded = Payment.query.filter_by(refunded=True).with_entities(
        db.func.sum(Payment.refund_amount)
    ).scalar() or 0
    
    net_revenue = total_collected - total_refunded
    
    # Recent payments
    recent_payments = Payment.query.filter_by(status='completed').order_by(
        Payment.created_at.desc()
    ).limit(10).all()
    
    return jsonify({
        'total_payments': total_payments,
        'refunded_payments': refunded_payments,
        'total_collected': float(total_collected),
        'total_refunded': float(total_refunded),
        'net_revenue': float(net_revenue),
        'recent_payments': [p.to_dict() for p in recent_payments]
    }), 200


@payments_bp.route('/by-customer/<int:customer_id>', methods=['GET'])
def get_customer_payments(customer_id):
    """Get all payments for a specific customer"""
    customer = Customer.query.get_or_404(customer_id)
    
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    
    pagination = customer.payments.order_by(Payment.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    total_amount = customer.payments.filter_by(status='completed').with_entities(
        db.func.sum(Payment.amount)
    ).scalar() or 0
    
    total_refunded = customer.payments.filter_by(refunded=True).with_entities(
        db.func.sum(Payment.refund_amount)
    ).scalar() or 0
    
    return jsonify({
        'payments': [p.to_dict() for p in pagination.items],
        'total': pagination.total,
        'page': pagination.page,
        'per_page': pagination.per_page,
        'pages': pagination.pages,
        'total_amount': float(total_amount),
        'total_refunded': float(total_refunded)
    }), 200


@payments_bp.route('/by-invoice/<int:invoice_id>', methods=['GET'])
def get_invoice_payments(invoice_id):
    """Get all payments for a specific invoice"""
    invoice = Invoice.query.get_or_404(invoice_id)
    
    payments = invoice.payments.order_by(Payment.created_at.desc()).all()
    total_paid = sum(p.amount for p in payments if p.status == 'completed')
    
    return jsonify({
        'payments': [p.to_dict() for p in payments],
        'total_paid': float(total_paid),
        'amount_due': float(invoice.amount_due)
    }), 200

