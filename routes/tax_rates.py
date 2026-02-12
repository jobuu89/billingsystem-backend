"""
Tax rate management routes
"""
from flask import Blueprint, request, jsonify
from decimal import Decimal
from models import db, TaxRate


tax_rates_bp = Blueprint('tax_rates', __name__)


@tax_rates_bp.route('', methods=['POST'])
def create_tax_rate():
    """Create a new tax rate"""
    data = request.get_json()
    
    if not data:
        return jsonify({'error': 'No data provided'}), 400
    
    # Required fields
    if not data.get('name'):
        return jsonify({'error': 'Name is required'}), 400
    if not data.get('rate'):
        return jsonify({'error': 'Rate is required'}), 400
    
    try:
        tax_rate = TaxRate(
            name=data['name'],
            rate=Decimal(str(data['rate'])),
            country_code=data.get('country_code'),
            state_code=data.get('state_code'),
            description=data.get('description')
        )
        
        db.session.add(tax_rate)
        db.session.commit()
        
        return jsonify({
            'message': 'Tax rate created successfully',
            'tax_rate': tax_rate.to_dict()
        }), 201
    
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@tax_rates_bp.route('', methods=['GET'])
def get_tax_rates():
    """Get all tax rates"""
    country_code = request.args.get('country_code')
    is_active = request.args.get('is_active')
    
    query = TaxRate.query
    
    if country_code:
        query = query.filter_by(country_code=country_code)
    
    if is_active is not None:
        is_active_bool = is_active.lower() in ('true', '1', 'yes')
        query = query.filter_by(is_active=is_active_bool)
    
    tax_rates = query.order_by(TaxRate.created_at.desc()).all()
    
    return jsonify({
        'tax_rates': [tr.to_dict() for tr in tax_rates],
        'total': len(tax_rates)
    }), 200


@tax_rates_bp.route('/<int:tax_rate_id>', methods=['GET'])
def get_tax_rate(tax_rate_id):
    """Get a specific tax rate"""
    tax_rate = TaxRate.query.get_or_404(tax_rate_id)
    return jsonify({'tax_rate': tax_rate.to_dict()}), 200


@tax_rates_bp.route('/<int:tax_rate_id>', methods=['PUT'])
def update_tax_rate(tax_rate_id):
    """Update a tax rate"""
    tax_rate = TaxRate.query.get_or_404(tax_rate_id)
    data = request.get_json()
    
    if not data:
        return jsonify({'error': 'No data provided'}), 400
    
    try:
        updatable_fields = ['name', 'rate', 'country_code', 'state_code', 'description', 'is_active']
        
        for field in updatable_fields:
            if field in data:
                if field == 'rate':
                    tax_rate.rate = Decimal(str(data[field]))
                else:
                    setattr(tax_rate, field, data[field])
        
        db.session.commit()
        
        return jsonify({
            'message': 'Tax rate updated successfully',
            'tax_rate': tax_rate.to_dict()
        }), 200
    
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@tax_rates_bp.route('/<int:tax_rate_id>', methods=['DELETE'])
def delete_tax_rate(tax_rate_id):
    """Delete a tax rate (soft delete)"""
    tax_rate = TaxRate.query.get_or_404(tax_rate_id)
    
    try:
        tax_rate.is_active = False
        db.session.commit()
        
        return jsonify({'message': 'Tax rate deleted successfully'}), 200
    
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@tax_rates_bp.route('/countries', methods=['GET'])
def get_country_codes():
    """Get all unique country codes"""
    countries = TaxRate.query.with_entities(TaxRate.country_code).distinct().all()
    country_list = [c[0] for c in countries if c[0] is not None]
    return jsonify({'countries': country_list}), 200


@tax_rates_bp.route('/by-region', methods=['GET'])
def get_tax_rates_by_region():
    """Get tax rates grouped by country"""
    country_code = request.args.get('country_code')
    
    query = TaxRate.query
    
    if country_code:
        query = query.filter_by(country_code=country_code)
    
    query = query.filter_by(is_active=True)
    tax_rates = query.order_by(TaxRate.country_code, TaxRate.state_code).all()
    
    # Group by country
    grouped = {}
    for tr in tax_rates:
        country = tr.country_code or 'Unknown'
        if country not in grouped:
            grouped[country] = []
        grouped[country].append(tr.to_dict())
    
    return jsonify({'tax_rates_by_country': grouped}), 200


@tax_rates_bp.route('/calculate', methods=['POST'])
def calculate_tax():
    """Calculate tax for a given amount and tax rate"""
    data = request.get_json()
    
    if not data:
        return jsonify({'error': 'No data provided'}), 400
    
    if not data.get('amount'):
        return jsonify({'error': 'Amount is required'}), 400
    
    if not data.get('tax_rate_id') and data.get('rate') is None:
        return jsonify({'error': 'Tax rate ID or rate value is required'}), 400
    
    try:
        amount = Decimal(str(data['amount']))
        
        if data.get('tax_rate_id'):
            tax_rate = TaxRate.query.get(data['tax_rate_id'])
            if not tax_rate:
                return jsonify({'error': 'Tax rate not found'}), 404
            rate = tax_rate.rate
        else:
            rate = Decimal(str(data['rate']))
        
        tax_amount = amount * (rate / 100)
        total = amount + tax_amount
        
        return jsonify({
            'amount': float(amount),
            'tax_rate': float(rate),
            'tax_amount': float(tax_amount),
            'total': float(total)
        }), 200
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

