"""
Invoice management routes
"""
from flask import Blueprint, request, jsonify
from datetime import datetime, date, timedelta
from decimal import Decimal
from models import db, Invoice, InvoiceItem, Product, Customer
from utils import generate_invoice_number


invoices_bp = Blueprint('invoices', __name__)


@invoices_bp.route('', methods=['POST'])
def create_invoice():
    """Create a new invoice"""
    data = request.get_json()
    
    if not data:
        return jsonify({'error': 'No data provided'}), 400
    
    # Required fields
    if not data.get('customer_id'):
        return jsonify({'error': 'Customer ID is required'}), 400
    
    # Verify customer exists
    customer = Customer.query.get(data['customer_id'])
    if not customer:
        return jsonify({'error': 'Customer not found'}), 404
    
    try:
        # Calculate dates
        issue_date = datetime.strptime(data['issue_date'], '%Y-%m-%d').date() if data.get('issue_date') else date.today()
        due_days = data.get('due_days', 30)
        due_date = issue_date + timedelta(days=due_days)
        
        invoice = Invoice(
            invoice_number=generate_invoice_number(),
            customer_id=data['customer_id'],
            issue_date=issue_date,
            due_date=due_date,
            currency=data.get('currency', 'USD'),
            notes=data.get('notes'),
            terms=data.get('terms'),
            status='draft'
        )
        
        db.session.add(invoice)
        db.session.flush()  # Get the invoice ID
        
        # Add invoice items
        items_data = data.get('items', [])
        for item_data in items_data:
            item = create_invoice_item(invoice.id, item_data)
            db.session.add(item)
        
        # Calculate totals
        calculate_invoice_totals(invoice)
        
        db.session.commit()
        
        return jsonify({
            'message': 'Invoice created successfully',
            'invoice': invoice.to_dict()
        }), 201
    
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


def create_invoice_item(invoice_id, item_data):
    """Create an invoice item"""
    if item_data.get('product_id'):
        product = Product.query.get(item_data['product_id'])
        if product:
            item = InvoiceItem(
                invoice_id=invoice_id,
                product_id=product.id,
                description=item_data.get('description', product.name),
                quantity=item_data.get('quantity', 1),
                unit_price=product.unit_price,
                tax_rate=product.tax_rate
            )
        else:
            item = InvoiceItem(
                invoice_id=invoice_id,
                product_id=None,
                description=item_data.get('description', 'Unknown product'),
                quantity=item_data.get('quantity', 1),
                unit_price=Decimal('0'),
                tax_rate=Decimal('0')
            )
    else:
        item = InvoiceItem(
            invoice_id=invoice_id,
            product_id=None,
            description=item_data.get('description', ''),
            quantity=item_data.get('quantity', 1),
            unit_price=Decimal(str(item_data.get('unit_price', 0))),
            tax_rate=Decimal(str(item_data.get('tax_rate', 0)))
        )
    
    item.calculate_totals()
    return item


def calculate_invoice_totals(invoice):
    """Calculate invoice totals from items"""
    items = invoice.items.all()
    subtotal = sum(item.subtotal for item in items)
    tax_total = sum(item.tax_amount for item in items)
    
    invoice.subtotal = subtotal
    invoice.tax_total = tax_total
    invoice.total = subtotal + tax_total - invoice.discount
    invoice.amount_due = invoice.total - invoice.amount_paid


@invoices_bp.route('', methods=['GET'])
def get_invoices():
    """Get all invoices with pagination"""
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    status = request.args.get('status')
    customer_id = request.args.get('customer_id')
    search = request.args.get('search', '')
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    
    query = Invoice.query
    
    # Apply filters
    if status:
        query = query.filter_by(status=status)
    
    if customer_id:
        query = query.filter_by(customer_id=customer_id)
    
    if search:
        query = query.filter(
            or_(
                Invoice.invoice_number.ilike(f'%{search}%'),
                Customer.name.ilike(f'%{search}%'),
                Customer.email.ilike(f'%{search}%')
            )
        ).join(Customer)
    
    if start_date:
        start = datetime.strptime(start_date, '%Y-%m-%d').date()
        query = query.filter(Invoice.issue_date >= start)
    
    if end_date:
        end = datetime.strptime(end_date, '%Y-%m-%d').date()
        query = query.filter(Invoice.issue_date <= end)
    
    # Pagination
    pagination = query.order_by(Invoice.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    return jsonify({
        'invoices': [inv.to_dict() for inv in pagination.items],
        'total': pagination.total,
        'page': pagination.page,
        'per_page': pagination.per_page,
        'pages': pagination.pages
    }), 200


@invoices_bp.route('/<int:invoice_id>', methods=['GET'])
def get_invoice(invoice_id):
    """Get a specific invoice"""
    invoice = Invoice.query.get_or_404(invoice_id)
    return jsonify({'invoice': invoice.to_dict()}), 200


@invoices_bp.route('/<int:invoice_id>', methods=['PUT'])
def update_invoice(invoice_id):
    """Update an invoice"""
    invoice = Invoice.query.get_or_404(invoice_id)
    data = request.get_json()
    
    if not data:
        return jsonify({'error': 'No data provided'}), 400
    
    # Only allow updates to draft invoices
    if invoice.status != 'draft':
        return jsonify({'error': 'Cannot edit non-draft invoices'}), 400
    
    try:
        updatable_fields = ['issue_date', 'due_date', 'currency', 'notes', 'terms', 'discount']
        
        for field in updatable_fields:
            if field in data:
                if field in ['issue_date', 'due_date']:
                    setattr(invoice, field, datetime.strptime(data[field], '%Y-%m-%d').date())
                else:
                    setattr(invoice, field, Decimal(str(data[field])) if field in ['discount'] else data[field])
        
        # Recalculate totals
        calculate_invoice_totals(invoice)
        
        db.session.commit()
        
        return jsonify({
            'message': 'Invoice updated successfully',
            'invoice': invoice.to_dict()
        }), 200
    
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@invoices_bp.route('/<int:invoice_id>', methods=['DELETE'])
def delete_invoice(invoice_id):
    """Delete an invoice (only draft invoices)"""
    invoice = Invoice.query.get_or_404(invoice_id)
    
    if invoice.status != 'draft':
        return jsonify({'error': 'Cannot delete non-draft invoices'}), 400
    
    try:
        # Delete associated items
        InvoiceItem.query.filter_by(invoice_id=invoice_id).delete()
        db.session.delete(invoice)
        db.session.commit()
        
        return jsonify({'message': 'Invoice deleted successfully'}), 200
    
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@invoices_bp.route('/<int:invoice_id>/send', methods=['POST'])
def send_invoice(invoice_id):
    """Send an invoice (change status to sent)"""
    invoice = Invoice.query.get_or_404(invoice_id)
    
    if invoice.status not in ['draft']:
        return jsonify({'error': 'Invoice cannot be sent'}), 400
    
    try:
        invoice.status = 'sent'
        invoice.sent_at = datetime.utcnow()
        db.session.commit()
        
        return jsonify({
            'message': 'Invoice sent successfully',
            'invoice': invoice.to_dict()
        }), 200
    
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@invoices_bp.route('/<int:invoice_id>/mark-paid', methods=['POST'])
def mark_invoice_paid(invoice_id):
    """Mark an invoice as paid"""
    invoice = Invoice.query.get_or_404(invoice_id)
    data = request.get_json() or {}
    
    if invoice.status in ['paid', 'cancelled']:
        return jsonify({'error': 'Invoice cannot be marked as paid'}), 400
    
    try:
        payment_amount = Decimal(str(data.get('amount', invoice.amount_due)))
        
        invoice.amount_paid = payment_amount
        invoice.amount_due = invoice.total - payment_amount
        
        if invoice.amount_due <= 0:
            invoice.status = 'paid'
            invoice.paid_at = datetime.utcnow()
        
        db.session.commit()
        
        return jsonify({
            'message': 'Invoice marked as paid',
            'invoice': invoice.to_dict()
        }), 200
    
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@invoices_bp.route('/<int:invoice_id>/items', methods=['POST'])
def add_invoice_item(invoice_id):
    """Add an item to an invoice"""
    invoice = Invoice.query.get_or_404(invoice_id)
    
    if invoice.status != 'draft':
        return jsonify({'error': 'Cannot add items to non-draft invoices'}), 400
    
    data = request.get_json()
    if not data:
        return jsonify({'error': 'No data provided'}), 400
    
    try:
        item = create_invoice_item(invoice_id, data)
        db.session.add(item)
        
        # Recalculate totals
        calculate_invoice_totals(invoice)
        
        db.session.commit()
        
        return jsonify({
            'message': 'Item added successfully',
            'item': item.to_dict(),
            'invoice': invoice.to_dict()
        }), 201
    
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@invoices_bp.route('/<int:invoice_id>/items/<int:item_id>', methods=['DELETE'])
def delete_invoice_item(invoice_id, item_id):
    """Delete an item from an invoice"""
    invoice = Invoice.query.get_or_404(invoice_id)
    
    if invoice.status != 'draft':
        return jsonify({'error': 'Cannot delete items from non-draft invoices'}), 400
    
    item = InvoiceItem.query.get_or_404(item_id)
    if item.invoice_id != invoice_id:
        return jsonify({'error': 'Item not found in this invoice'}), 404
    
    try:
        db.session.delete(item)
        
        # Recalculate totals
        calculate_invoice_totals(invoice)
        
        db.session.commit()
        
        return jsonify({
            'message': 'Item deleted successfully',
            'invoice': invoice.to_dict()
        }), 200
    
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@invoices_bp.route('/overdue', methods=['GET'])
def get_overdue_invoices():
    """Get all overdue invoices"""
    today = date.today()
    overdue_invoices = Invoice.query.filter(
        Invoice.status == 'sent',
        Invoice.due_date < today,
        Invoice.amount_due > 0
    ).all()
    
    return jsonify({
        'invoices': [inv.to_dict() for inv in overdue_invoices],
        'total': len(overdue_invoices),
        'total_amount_due': sum(inv.amount_due for inv in overdue_invoices)
    }), 200


@invoices_bp.route('/summary', methods=['GET'])
def get_invoice_summary():
    """Get invoice summary statistics"""
    today = date.today()
    
    # Total counts
    total_invoices = Invoice.query.count()
    draft_invoices = Invoice.query.filter_by(status='draft').count()
    sent_invoices = Invoice.query.filter_by(status='sent').count()
    paid_invoices = Invoice.query.filter_by(status='paid').count()
    overdue_invoices = Invoice.query.filter(
        Invoice.status == 'sent',
        Invoice.due_date < today
    ).count()
    
    # Financial summary
    total_revenue = Invoice.query.filter_by(status='paid').with_entities(
        db.func.sum(Invoice.total)
    ).scalar() or 0
    
    outstanding = Invoice.query.filter(
        Invoice.status.in_(['sent', 'overdue'])
    ).with_entities(db.func.sum(Invoice.amount_due)).scalar() or 0
    
    overdue_amount = Invoice.query.filter(
        Invoice.status == 'sent',
        Invoice.due_date < today
    ).with_entities(db.func.sum(Invoice.amount_due)).scalar() or 0
    
    return jsonify({
        'total_invoices': total_invoices,
        'draft_invoices': draft_invoices,
        'sent_invoices': sent_invoices,
        'paid_invoices': paid_invoices,
        'overdue_invoices': overdue_invoices,
        'total_revenue': float(total_revenue),
        'outstanding': float(outstanding),
        'overdue_amount': float(overdue_amount)
    }), 200

