"""
Dashboard and analytics routes
"""
from flask import Blueprint, request, jsonify
from datetime import datetime, date, timedelta
from dateutil.relativedelta import relativedelta
from models import db, Customer, Product, Invoice, Payment, Subscription
from sqlalchemy import func


dashboard_bp = Blueprint('dashboard', __name__)


@dashboard_bp.route('/overview', methods=['GET'])
def get_overview():
    """Get dashboard overview statistics"""
    today = date.today()
    
    # Customer counts
    total_customers = Customer.query.filter_by(is_active=True).count()
    new_customers_this_month = Customer.query.filter(
        Customer.created_at >= today.replace(day=1)
    ).count()
    
    # Product counts
    total_products = Product.query.filter_by(is_active=True).count()
    
    # Invoice summary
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
        func.sum(Invoice.total)
    ).scalar() or 0
    
    outstanding = Invoice.query.filter(
        Invoice.status.in_(['sent', 'overdue'])
    ).with_entities(func.sum(Invoice.amount_due)).scalar() or 0
    
    overdue_amount = Invoice.query.filter(
        Invoice.status == 'sent',
        Invoice.due_date < today
    ).with_entities(func.sum(Invoice.amount_due)).scalar() or 0
    
    # Payment summary
    total_payments = Payment.query.filter_by(status='completed').count()
    total_collected = Payment.query.filter_by(status='completed').with_entities(
        func.sum(Payment.amount)
    ).scalar() or 0
    
    # Subscription summary
    active_subscriptions = Subscription.query.filter_by(status='active').count()
    
    # Calculate MRR
    monthly_subs = Subscription.query.filter_by(status='active', billing_cycle='monthly').all()
    quarterly_subs = Subscription.query.filter_by(status='active', billing_cycle='quarterly').all()
    yearly_subs = Subscription.query.filter_by(status='active', billing_cycle='yearly').all()
    
    mrr = sum(sub.total for sub in monthly_subs) + \
          sum(sub.total for sub in quarterly_subs) / 3 + \
          sum(sub.total for sub in yearly_subs) / 12
    
    return jsonify({
        'customers': {
            'total': total_customers,
            'new_this_month': new_customers_this_month
        },
        'products': {
            'total': total_products
        },
        'invoices': {
            'total': total_invoices,
            'draft': draft_invoices,
            'sent': sent_invoices,
            'paid': paid_invoices,
            'overdue': overdue_invoices
        },
        'revenue': {
            'total_revenue': float(total_revenue),
            'outstanding': float(outstanding),
            'overdue_amount': float(overdue_amount),
            'total_collected': float(total_collected),
            'mrr': float(mrr)
        },
        'payments': {
            'total': total_payments
        },
        'subscriptions': {
            'active': active_subscriptions
        }
    }), 200


@dashboard_bp.route('/revenue-chart', methods=['GET'])
def get_revenue_chart():
    """Get revenue data for charts"""
    months = request.args.get('months', 12, type=int)
    
    data = []
    for i in range(months - 1, -1, -1):
        month_start = (date.today() - relativedelta(months=i)).replace(day=1)
        month_end = month_start + relativedelta(months=1) - timedelta(days=1)
        
        revenue = Invoice.query.filter(
            Invoice.status == 'paid',
            Invoice.paid_at >= month_start,
            Invoice.paid_at <= month_end
        ).with_entities(func.sum(Invoice.total)).scalar() or 0
        
        data.append({
            'month': month_start.strftime('%Y-%m'),
            'month_name': month_start.strftime('%B %Y'),
            'revenue': float(revenue)
        })
    
    return jsonify({'data': data}), 200


@dashboard_bp.route('/invoices-chart', methods=['GET'])
def get_invoices_chart():
    """Get invoice status distribution for charts"""
    status_counts = db.session.query(
        Invoice.status,
        func.count(Invoice.id)
    ).group_by(Invoice.status).all()
    
    data = {status: count for status, count in status_counts}
    
    return jsonify({'data': data}), 200


@dashboard_bp.route('/top-customers', methods=['GET'])
def get_top_customers():
    """Get top customers by revenue"""
    limit = request.args.get('limit', 10, type=int)
    
    top_customers = db.session.query(
        Customer,
        func.sum(Invoice.total).label('total_revenue')
    ).join(Invoice).filter(
        Invoice.status == 'paid'
    ).group_by(Customer.id).order_by(
        func.sum(Invoice.total).desc()
    ).limit(limit).all()
    
    return jsonify({
        'customers': [
            {
                'customer': customer.to_dict(),
                'total_revenue': float(total_revenue)
            }
            for customer, total_revenue in top_customers
        ]
    }), 200


@dashboard_bp.route('/recent-activity', methods=['GET'])
def get_recent_activity():
    """Get recent activity across all entities"""
    limit = request.args.get('limit', 10, type=int)
    
    # Recent invoices
    recent_invoices = Invoice.query.order_by(
        Invoice.created_at.desc()
    ).limit(limit).all()
    
    # Recent payments
    recent_payments = Payment.query.filter_by(status='completed').order_by(
        Payment.created_at.desc()
    ).limit(limit).all()
    
    # Recent customers
    recent_customers = Customer.query.order_by(
        Customer.created_at.desc()
    ).limit(limit).all()
    
    return jsonify({
        'recent_invoices': [inv.to_dict() for inv in recent_invoices],
        'recent_payments': [pay.to_dict() for pay in recent_payments],
        'recent_customers': [cust.to_dict() for cust in recent_customers]
    }), 200


@dashboard_bp.route('/upcoming-billing', methods=['GET'])
def get_upcoming_billing():
    """Get upcoming subscription billings"""
    days = request.args.get('days', 7, type=int)
    
    upcoming_date = date.today() + timedelta(days=days)
    
    upcoming_subscriptions = Subscription.query.filter(
        Subscription.status == 'active',
        Subscription.next_billing_date <= upcoming_date,
        Subscription.next_billing_date >= date.today()
    ).all()
    
    total_amount = sum(sub.total for sub in upcoming_subscriptions)
    
    return jsonify({
        'subscriptions': [sub.to_dict() for sub in upcoming_subscriptions],
        'count': len(upcoming_subscriptions),
        'total_amount': float(total_amount)
    }), 200

