"""
Billing System Backend - Flask Application
"""
import os
from datetime import datetime
from flask import Flask, request, jsonify
from flask_cors import CORS
from extensions import db
from models import TaxRate


def create_app(config_class=None):
    """Application factory pattern for Flask app"""
    app = Flask(__name__)
    
    # Load configuration
    if config_class is None:
        env = os.environ.get('FLASK_ENV', 'development')
        if env == 'production':
            app.config.from_object('config.ProductionConfig')
        elif env == 'testing':
            app.config.from_object('config.TestingConfig')
        else:
            app.config.from_object('config.DevelopmentConfig')
    else:
        app.config.from_object(config_class)
    
    # Initialize extensions with app
    db.init_app(app)
    cors = CORS(app)
    
    # Register blueprints
    from routes.customers import customers_bp
    from routes.products import products_bp
    from routes.invoices import invoices_bp
    from routes.payments import payments_bp
    from routes.subscriptions import subscriptions_bp
    from routes.dashboard import dashboard_bp
    from routes.tax_rates import tax_rates_bp
    
    app.register_blueprint(customers_bp, url_prefix='/api/customers')
    app.register_blueprint(products_bp, url_prefix='/api/products')
    app.register_blueprint(invoices_bp, url_prefix='/api/invoices')
    app.register_blueprint(payments_bp, url_prefix='/api/payments')
    app.register_blueprint(subscriptions_bp, url_prefix='/api/subscriptions')
    app.register_blueprint(dashboard_bp, url_prefix='/api/dashboard')
    app.register_blueprint(tax_rates_bp, url_prefix='/api/tax-rates')
    
    # Error handlers
    @app.errorhandler(400)
    def bad_request(error):
        return jsonify({'error': 'Bad Request', 'message': str(error)}), 400
    
    @app.errorhandler(404)
    def not_found(error):
        return jsonify({'error': 'Not Found', 'message': str(error)}), 404
    
    @app.errorhandler(500)
    def internal_error(error):
        db.session.rollback()
        return jsonify({'error': 'Internal Server Error', 'message': 'An unexpected error occurred'}), 500
    
    # Health check endpoint
    @app.route('/api/health', methods=['GET'])
    def health_check():
        return jsonify({
            'status': 'healthy',
            'timestamp': datetime.utcnow().isoformat(),
            'version': '1.0.0'
        })
    
    return app


def init_db(app):
    """Initialize database with tables and default data"""
    with app.app_context():
        db.create_all()
        
        # Create default tax rates if none exist (Kenya Tax Rates)
        if TaxRate.query.count() == 0:
            default_tax_rates = [
                TaxRate(name='Standard VAT', rate=16.00, country_code='KE', description='Standard Kenya VAT rate'),
                TaxRate(name='PAYE - Up to KES 24,000', rate=10.00, country_code='KE', description='PAYE 10% for income up to 24,000'),
                TaxRate(name='PAYE - KES 24,001 - 32,333', rate=15.00, country_code='KE', description='PAYE 15% for income 24,001 - 32,333'),
                TaxRate(name='PAYE - KES 32,334 - 38,000', rate=20.00, country_code='KE', description='PAYE 20% for income 32,334 - 38,000'),
                TaxRate(name='PAYE - KES 38,001 - 48,000', rate=25.00, country_code='KE', description='PAYE 25% for income 38,001 - 48,000'),
                TaxRate(name='PAYE - Above KES 48,000', rate=30.00, country_code='KE', description='PAYE 30% for income above 48,000'),
                TaxRate(name='Corporate Tax', rate=30.00, country_code='KE', description='Corporate income tax'),
                TaxRate(name='Turnover Tax', rate=3.00, country_code='KE', description='Turnover tax for small businesses'),
                TaxRate(name='Export VAT', rate=0.00, country_code='KE', description='Zero-rated export VAT'),
                TaxRate(name='Exempt', rate=0.00, country_code='KE', description='Exempt from VAT')
            ]
            db.session.add_all(default_tax_rates)
            db.session.commit()


if __name__ == '__main__':
    app = create_app()
    init_db(app)
    app.run(host='0.0.0.0', port=5000, debug=True)

