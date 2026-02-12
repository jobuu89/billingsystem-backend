"""
Subscription management routes
"""
from flask import Blueprint, request, jsonify
from datetime import datetime, date, timedelta
from decimal import Decimal
from dateutil.relativedelta import relativedelta
from models import db, Subscription, SubscriptionItem, Product, Customer
from utils import generate_subscription_number


subscriptions_bp = Blueprint('subscriptions', __name__)


def calculate_next_billing_date(start_date, billing_cycle):
    """Calculate the next billing date based on the cycle"""
    if billing_cycle == 'monthly':
        return start_date + relativedelta(months=1)
    elif billing_cycle == 'quarterly':
        return start_date + relativedelta(months=3)
    elif billing_cycle == 'yearly':
        return start_date + relativedelta(years=1)
    else:
        return start_date + relativedelta(months=1)


@subscriptions_bp.route('', methods=['POST'])
def create_subscription():
    """Create a new subscription"""
    data = request.get_json()
    
    if not data:
        return jsonify({'error': 'No data provided'}), 400
    
    # Required fields
    if not data.get('customer_id'):
        return jsonify({'error': 'Customer ID is required'}), 400
    if not data.get('name'):
        return jsonify({'error': 'Subscription name is required'}), 400
    if not data.get('billing_cycle'):
        return jsonify({'error': 'Billing cycle is required'}), 400
    
    # Verify customer exists
    customer = Customer.query.get(data['customer_id'])
    if not customer:
        return jsonify({'error': 'Customer not found'}), 404
    
    # Validate billing cycle
    valid_cycles = ['monthly', 'quarterly', 'yearly']
    billing_cycle = data['billing_cycle']
    if billing_cycle not in valid_cycles:
        return jsonify({'error': f'Invalid billing cycle. Must be one of: {valid_cycles}'}), 400
    
    try:
        # Calculate dates
        start_date = datetime.strptime(data['start_date'], '%Y-%m-%d').date() if data.get('start_date') else date.today()
        next_billing = calculate_next_billing_date(start_date, billing_cycle)
        
        subscription = Subscription(
            subscription_number=generate_subscription_number(),
            customer_id=data['customer_id'],
            name=data['name'],
            billing_cycle=billing_cycle,
            start_date=start_date,
            next_billing_date=next_billing,
            currency=data.get('currency', 'USD'),
            auto_renew=data.get('auto_renew', True),
            notes=data.get('notes'),
            status='active'
        )
        
        db.session.add(subscription)
        db.session.flush()
        
        # Add subscription items
        items_data = data.get('items', [])
        for item_data in items_data:
            item = create_subscription_item(subscription.id, item_data)
            db.session.add(item)
        
        # Calculate totals
        calculate_subscription_totals(subscription)
        
        db.session.commit()
        
        return jsonify({
            'message': 'Subscription created successfully',
            'subscription': subscription.to_dict()
        }), 201
    
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


def create_subscription_item(subscription_id, item_data):
    """Create a subscription item"""
    if item_data.get('product_id'):
        product = Product.query.get(item_data['product_id'])
        if product:
            item = SubscriptionItem(
                subscription_id=subscription_id,
                product_id=product.id,
                description=item_data.get('description', product.name),
                quantity=item_data.get('quantity', 1),
                unit_price=product.unit_price
            )
        else:
            item = SubscriptionItem(
                subscription_id=subscription_id,
                product_id=None,
                description=item_data.get('description', 'Unknown product'),
                quantity=item_data.get('quantity', 1),
                unit_price=Decimal('0')
            )
    else:
        item = SubscriptionItem(
            subscription_id=subscription_id,
            product_id=None,
            description=item_data.get('description', ''),
            quantity=item_data.get('quantity', 1),
            unit_price=Decimal(str(item_data.get('unit_price', 0)))
        )
    
    return item


def calculate_subscription_totals(subscription):
    """Calculate subscription totals from items"""
    items = subscription.items.all()
    subtotal = sum(item.quantity * item.unit_price for item in items)
    tax_total = subtotal * Decimal('0')  # Add tax calculation if needed
    
    subscription.subtotal = subtotal
    subscription.tax_total = tax_total
    subscription.total = subtotal + tax_total


@subscriptions_bp.route('', methods=['GET'])
def get_subscriptions():
    """Get all subscriptions with pagination"""
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    customer_id = request.args.get('customer_id')
    status = request.args.get('status')
    billing_cycle = request.args.get('billing_cycle')
    
    query = Subscription.query
    
    # Apply filters
    if customer_id:
        query = query.filter_by(customer_id=customer_id)
    
    if status:
        query = query.filter_by(status=status)
    
    if billing_cycle:
        query = query.filter_by(billing_cycle=billing_cycle)
    
    # Pagination
    pagination = query.order_by(Subscription.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    return jsonify({
        'subscriptions': [s.to_dict() for s in pagination.items],
        'total': pagination.total,
        'page': pagination.page,
        'per_page': pagination.per_page,
        'pages': pagination.pages
    }), 200


@subscriptions_bp.route('/<int:subscription_id>', methods=['GET'])
def get_subscription(subscription_id):
    """Get a specific subscription"""
    subscription = Subscription.query.get_or_404(subscription_id)
    return jsonify({'subscription': subscription.to_dict()}), 200


@subscriptions_bp.route('/<int:subscription_id>', methods=['PUT'])
def update_subscription(subscription_id):
    """Update a subscription"""
    subscription = Subscription.query.get_or_404(subscription_id)
    data = request.get_json()
    
    if not data:
        return jsonify({'error': 'No data provided'}), 400
    
    try:
        updatable_fields = ['name', 'billing_cycle', 'auto_renew', 'notes']
        
        for field in updatable_fields:
            if field in data:
                setattr(subscription, field, data[field])
        
        # Recalculate next billing date if billing cycle changed
        if 'billing_cycle' in data:
            subscription.next_billing_date = calculate_next_billing_date(
                subscription.start_date or date.today(),
                data['billing_cycle']
            )
        
        # Recalculate totals
        calculate_subscription_totals(subscription)
        
        db.session.commit()
        
        return jsonify({
            'message': 'Subscription updated successfully',
            'subscription': subscription.to_dict()
        }), 200
    
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@subscriptions_bp.route('/<int:subscription_id>', methods=['DELETE'])
def cancel_subscription(subscription_id):
    """Cancel a subscription"""
    subscription = Subscription.query.get_or_404(subscription_id)
    
    if subscription.status == 'cancelled':
        return jsonify({'error': 'Subscription is already cancelled'}), 400
    
    try:
        subscription.status = 'cancelled'
        subscription.cancelled_at = datetime.utcnow()
        subscription.auto_renew = False
        db.session.commit()
        
        return jsonify({
            'message': 'Subscription cancelled successfully',
            'subscription': subscription.to_dict()
        }), 200
    
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@subscriptions_bp.route('/<int:subscription_id>/pause', methods=['POST'])
def pause_subscription(subscription_id):
    """Pause a subscription"""
    subscription = Subscription.query.get_or_404(subscription_id)
    
    if subscription.status != 'active':
        return jsonify({'error': 'Only active subscriptions can be paused'}), 400
    
    try:
        subscription.status = 'paused'
        db.session.commit()
        
        return jsonify({
            'message': 'Subscription paused successfully',
            'subscription': subscription.to_dict()
        }), 200
    
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@subscriptions_bp.route('/<int:subscription_id>/resume', methods=['POST'])
def resume_subscription(subscription_id):
    """Resume a paused subscription"""
    subscription = Subscription.query.get_or_404(subscription_id)
    
    if subscription.status != 'paused':
        return jsonify({'error': 'Only paused subscriptions can be resumed'}), 400
    
    try:
        subscription.status = 'active'
        
        # Recalculate next billing date
        subscription.next_billing_date = calculate_next_billing_date(
            date.today(),
            subscription.billing_cycle
        )
        
        db.session.commit()
        
        return jsonify({
            'message': 'Subscription resumed successfully',
            'subscription': subscription.to_dict()
        }), 200
    
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@subscriptions_bp.route('/<int:subscription_id>/items', methods=['POST'])
def add_subscription_item(subscription_id):
    """Add an item to a subscription"""
    subscription = Subscription.query.get_or_404(subscription_id)
    
    if subscription.status != 'active':
        return jsonify({'error': 'Cannot add items to inactive subscriptions'}), 400
    
    data = request.get_json()
    if not data:
        return jsonify({'error': 'No data provided'}), 400
    
    try:
        item = create_subscription_item(subscription_id, data)
        db.session.add(item)
        
        # Recalculate totals
        calculate_subscription_totals(subscription)
        
        db.session.commit()
        
        return jsonify({
            'message': 'Item added successfully',
            'item': item.to_dict(),
            'subscription': subscription.to_dict()
        }), 201
    
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@subscriptions_bp.route('/<int:subscription_id>/items/<int:item_id>', methods=['DELETE'])
def delete_subscription_item(subscription_id, item_id):
    """Delete an item from a subscription"""
    subscription = Subscription.query.get_or_404(subscription_id)
    
    if subscription.status != 'active':
        return jsonify({'error': 'Cannot delete items from inactive subscriptions'}), 400
    
    item = SubscriptionItem.query.get_or_404(item_id)
    if item.subscription_id != subscription_id:
        return jsonify({'error': 'Item not found in this subscription'}), 404
    
    try:
        db.session.delete(item)
        
        # Recalculate totals
        calculate_subscription_totals(subscription)
        
        db.session.commit()
        
        return jsonify({
            'message': 'Item deleted successfully',
            'subscription': subscription.to_dict()
        }), 200
    
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@subscriptions_bp.route('/due-today', methods=['GET'])
def get_subscriptions_due_today():
    """Get subscriptions due for billing today"""
    today = date.today()
    due_subscriptions = Subscription.query.filter(
        Subscription.status == 'active',
        Subscription.next_billing_date <= today
    ).all()
    
    total_amount = sum(sub.total for sub in due_subscriptions)
    
    return jsonify({
        'subscriptions': [s.to_dict() for s in due_subscriptions],
        'count': len(due_subscriptions),
        'total_amount': float(total_amount)
    }), 200


@subscriptions_bp.route('/summary', methods=['GET'])
def get_subscription_summary():
    """Get subscription summary statistics"""
    # Total counts
    total_subscriptions = Subscription.query.count()
    active_subscriptions = Subscription.query.filter_by(status='active').count()
    paused_subscriptions = Subscription.query.filter_by(status='paused').count()
    cancelled_subscriptions = Subscription.query.filter_by(status='cancelled').count()
    
    # Financial summary
    mrr = Subscription.query.filter_by(status='active').with_entities(
        db.func.sum(Subscription.total)
    ).scalar() or 0
    
    # Calculate MRR by billing cycle
    monthly_subs = Subscription.query.filter_by(status='active', billing_cycle='monthly').all()
    quarterly_subs = Subscription.query.filter_by(status='active', billing_cycle='quarterly').all()
    yearly_subs = Subscription.query.filter_by(status='active', billing_cycle='yearly').all()
    
    monthly_revenue = sum(sub.total for sub in monthly_subs)
    quarterly_revenue = sum(sub.total for sub in quarterly_subs) / 3
    yearly_revenue = sum(sub.total for sub in yearly_subs) / 12
    
    mrr = monthly_revenue + quarterly_revenue + yearly_revenue
    
    return jsonify({
        'total_subscriptions': total_subscriptions,
        'active_subscriptions': active_subscriptions,
        'paused_subscriptions': paused_subscriptions,
        'cancelled_subscriptions': cancelled_subscriptions,
        'monthly_revenue': float(monthly_revenue),
        'quarterly_revenue': float(quarterly_revenue),
        'yearly_revenue': float(yearly_revenue),
        'mrr': float(mrr)
    }), 200

