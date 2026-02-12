"""
Customer management routes
"""
from flask import Blueprint, request, jsonify
from models import db, Customer


customers_bp = Blueprint('customers', __name__)


@customers_bp.route('', methods=['POST'])
def create_customer():
    """Create a new customer"""
    data = request.get_json()
    
    if not data:
        return jsonify({'error': 'No data provided'}), 400
    
    # Required fields
    if not data.get('email'):
        return jsonify({'error': 'Email is required'}), 400
    if not data.get('name'):
        return jsonify({'error': 'Name is required'}), 400
    
    # Check if email already exists
    existing = Customer.query.filter_by(email=data['email']).first()
    if existing:
        return jsonify({'error': 'Email already registered'}), 400
    
    try:
        customer = Customer(
            email=data['email'],
            name=data['name'],
            phone=data.get('phone'),
            company=data.get('company'),
            address=data.get('address'),
            city=data.get('city'),
            state=data.get('state'),
            country=data.get('country'),
            postal_code=data.get('postal_code'),
            tax_id=data.get('tax_id'),
            notes=data.get('notes')
        )
        
        db.session.add(customer)
        db.session.commit()
        
        return jsonify({
            'message': 'Customer created successfully',
            'customer': customer.to_dict()
        }), 201
    
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@customers_bp.route('', methods=['GET'])
def get_customers():
    """Get all customers with pagination"""
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    search = request.args.get('search', '')
    is_active = request.args.get('is_active')
    
    query = Customer.query
    
    # Apply filters
    if search:
        query = query.filter(
            or_(
                Customer.name.ilike(f'%{search}%'),
                Customer.email.ilike(f'%{search}%'),
                Customer.company.ilike(f'%{search}%')
            )
        )
    
    if is_active is not None:
        is_active_bool = is_active.lower() in ('true', '1', 'yes')
        query = query.filter_by(is_active=is_active_bool)
    
    # Pagination
    pagination = query.order_by(Customer.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    return jsonify({
        'customers': [c.to_dict() for c in pagination.items],
        'total': pagination.total,
        'page': pagination.page,
        'per_page': pagination.per_page,
        'pages': pagination.pages
    }), 200


@customers_bp.route('/<int:customer_id>', methods=['GET'])
def get_customer(customer_id):
    """Get a specific customer"""
    customer = Customer.query.get_or_404(customer_id)
    return jsonify({'customer': customer.to_dict()}), 200


@customers_bp.route('/<int:customer_id>', methods=['PUT'])
def update_customer(customer_id):
    """Update a customer"""
    customer = Customer.query.get_or_404(customer_id)
    data = request.get_json()
    
    if not data:
        return jsonify({'error': 'No data provided'}), 400
    
    # Check email uniqueness if changed
    if 'email' in data and data['email'] != customer.email:
        existing = Customer.query.filter_by(email=data['email']).first()
        if existing:
            return jsonify({'error': 'Email already registered'}), 400
        customer.email = data['email']
    
    # Update fields
    updatable_fields = ['name', 'phone', 'company', 'address', 'city', 'state',
                        'country', 'postal_code', 'tax_id', 'notes', 'is_active']
    
    for field in updatable_fields:
        if field in data:
            setattr(customer, field, data[field])
    
    try:
        db.session.commit()
        return jsonify({
            'message': 'Customer updated successfully',
            'customer': customer.to_dict()
        }), 200
    
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@customers_bp.route('/<int:customer_id>', methods=['DELETE'])
def delete_customer(customer_id):
    """Delete a customer (soft delete by setting is_active=False)"""
    customer = Customer.query.get_or_404(customer_id)
    
    try:
        customer.is_active = False
        db.session.commit()
        return jsonify({'message': 'Customer deleted successfully'}), 200
    
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@customers_bp.route('/<int:customer_id>/invoices', methods=['GET'])
def get_customer_invoices(customer_id):
    """Get all invoices for a customer"""
    customer = Customer.query.get_or_404(customer_id)
    
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    status = request.args.get('status')
    
    query = customer.invoices
    
    if status:
        query = query.filter_by(status=status)
    
    pagination = query.order_by(db.desc('created_at')).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    return jsonify({
        'invoices': [inv.to_dict() for inv in pagination.items],
        'total': pagination.total,
        'page': pagination.page,
        'per_page': pagination.per_page,
        'pages': pagination.pages
    }), 200


@customers_bp.route('/<int:customer_id>/subscriptions', methods=['GET'])
def get_customer_subscriptions(customer_id):
    """Get all subscriptions for a customer"""
    customer = Customer.query.get_or_404(customer_id)
    
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    status = request.args.get('status')
    
    query = customer.subscriptions
    
    if status:
        query = query.filter_by(status=status)
    
    pagination = query.order_by(db.desc('created_at')).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    return jsonify({
        'subscriptions': [sub.to_dict() for sub in pagination.items],
        'total': pagination.total,
        'page': pagination.page,
        'per_page': pagination.per_page,
        'pages': pagination.pages
    }), 200


@customers_bp.route('/<int:customer_id>/payments', methods=['GET'])
def get_customer_payments(customer_id):
    """Get all payments for a customer"""
    customer = Customer.query.get_or_404(customer_id)
    
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    status = request.args.get('status')
    
    query = customer.payments
    
    if status:
        query = query.filter_by(status=status)
    
    pagination = query.order_by(db.desc('created_at')).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    return jsonify({
        'payments': [pay.to_dict() for pay in pagination.items],
        'total': pagination.total,
        'page': pagination.page,
        'per_page': pagination.per_page,
        'pages': pagination.pages
    }), 200

