"""
Product/Service management routes
"""
from flask import Blueprint, request, jsonify
from models import db, Product
from decimal import Decimal


products_bp = Blueprint('products', __name__)


@products_bp.route('', methods=['POST'])
def create_product():
    """Create a new product/service"""
    data = request.get_json()
    
    if not data:
        return jsonify({'error': 'No data provided'}), 400
    
    # Required fields
    if not data.get('name'):
        return jsonify({'error': 'Name is required'}), 400
    if not data.get('sku'):
        return jsonify({'error': 'SKU is required'}), 400
    if not data.get('unit_price'):
        return jsonify({'error': 'Unit price is required'}), 400
    
    # Check if SKU already exists
    existing = Product.query.filter_by(sku=data['sku']).first()
    if existing:
        return jsonify({'error': 'SKU already exists'}), 400
    
    try:
        product = Product(
            name=data['name'],
            description=data.get('description'),
            sku=data['sku'],
            unit_price=Decimal(str(data['unit_price'])),
            currency=data.get('currency', 'USD'),
            quantity=data.get('quantity', 0),
            category=data.get('category'),
            tax_rate=Decimal(str(data.get('tax_rate', 0))),
            image_url=data.get('image_url')
        )
        
        db.session.add(product)
        db.session.commit()
        
        return jsonify({
            'message': 'Product created successfully',
            'product': product.to_dict()
        }), 201
    
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@products_bp.route('', methods=['GET'])
def get_products():
    """Get all products with pagination"""
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    search = request.args.get('search', '')
    category = request.args.get('category')
    is_active = request.args.get('is_active')
    
    query = Product.query
    
    # Apply filters
    if search:
        query = query.filter(
            or_(
                Product.name.ilike(f'%{search}%'),
                Product.sku.ilike(f'%{search}%'),
                Product.description.ilike(f'%{search}%')
            )
        )
    
    if category:
        query = query.filter_by(category=category)
    
    if is_active is not None:
        is_active_bool = is_active.lower() in ('true', '1', 'yes')
        query = query.filter_by(is_active=is_active_bool)
    
    # Pagination
    pagination = query.order_by(Product.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    return jsonify({
        'products': [p.to_dict() for p in pagination.items],
        'total': pagination.total,
        'page': pagination.page,
        'per_page': pagination.per_page,
        'pages': pagination.pages
    }), 200


@products_bp.route('/<int:product_id>', methods=['GET'])
def get_product(product_id):
    """Get a specific product"""
    product = Product.query.get_or_404(product_id)
    return jsonify({'product': product.to_dict()}), 200


@products_bp.route('/<int:product_id>', methods=['PUT'])
def update_product(product_id):
    """Update a product"""
    product = Product.query.get_or_404(product_id)
    data = request.get_json()
    
    if not data:
        return jsonify({'error': 'No data provided'}), 400
    
    # Check SKU uniqueness if changed
    if 'sku' in data and data['sku'] != product.sku:
        existing = Product.query.filter_by(sku=data['sku']).first()
        if existing:
            return jsonify({'error': 'SKU already exists'}), 400
        product.sku = data['sku']
    
    # Update fields
    updatable_fields = ['name', 'description', 'unit_price', 'currency',
                        'quantity', 'category', 'tax_rate', 'image_url', 'is_active']
    
    for field in updatable_fields:
        if field in data:
            if field in ['unit_price', 'tax_rate']:
                setattr(product, field, Decimal(str(data[field])))
            else:
                setattr(product, field, data[field])
    
    try:
        db.session.commit()
        return jsonify({
            'message': 'Product updated successfully',
            'product': product.to_dict()
        }), 200
    
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@products_bp.route('/<int:product_id>', methods=['DELETE'])
def delete_product(product_id):
    """Delete a product (soft delete by setting is_active=False)"""
    product = Product.query.get_or_404(product_id)
    
    try:
        product.is_active = False
        db.session.commit()
        return jsonify({'message': 'Product deleted successfully'}), 200
    
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@products_bp.route('/categories', methods=['GET'])
def get_categories():
    """Get all unique product categories"""
    categories = Product.query.with_entities(Product.category).distinct().all()
    category_list = [c[0] for c in categories if c[0] is not None]
    return jsonify({'categories': category_list}), 200


@products_bp.route('/batch', methods=['POST'])
def batch_create_products():
    """Create multiple products at once"""
    data = request.get_json()
    
    if not data or 'products' not in data:
        return jsonify({'error': 'No products data provided'}), 400
    
    products_data = data['products']
    created_products = []
    errors = []
    
    for i, product_data in enumerate(products_data):
        try:
            # Validate required fields
            if not product_data.get('name') or not product_data.get('sku'):
                errors.append({'index': i, 'error': 'Name and SKU are required'})
                continue
            
            # Check SKU uniqueness
            existing = Product.query.filter_by(sku=product_data['sku']).first()
            if existing:
                errors.append({'index': i, 'error': f"SKU {product_data['sku']} already exists"})
                continue
            
            product = Product(
                name=product_data['name'],
                description=product_data.get('description'),
                sku=product_data['sku'],
                unit_price=Decimal(str(product_data.get('unit_price', 0))),
                currency=product_data.get('currency', 'USD'),
                quantity=product_data.get('quantity', 0),
                category=product_data.get('category'),
                tax_rate=Decimal(str(product_data.get('tax_rate', 0)))
            )
            
            db.session.add(product)
            created_products.append(product)
        
        except Exception as e:
            errors.append({'index': i, 'error': str(e)})
    
    try:
        db.session.commit()
        return jsonify({
            'message': f'Created {len(created_products)} products',
            'products': [p.to_dict() for p in created_products],
            'errors': errors
        }), 201 if created_products else 400
    
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

