from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

db = SQLAlchemy()

class User(UserMixin, db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    shop_name = db.Column(db.String(150), nullable=False, default="My Retail Store")
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    uploads = db.relationship('UploadHistory', backref='owner', lazy=True, cascade="all, delete-orphan")
    products = db.relationship('Product', backref='owner', lazy=True, cascade="all, delete-orphan")
    alerts = db.relationship('Alert', backref='owner', lazy=True, cascade="all, delete-orphan")

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def __repr__(self):
        return f'<User {self.username} - {self.shop_name}>'


class UploadHistory(db.Model):
    __tablename__ = 'upload_history'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    filename = db.Column(db.String(255), nullable=False)
    records_count = db.Column(db.Integer, default=0)
    products_count = db.Column(db.Integer, default=0)
    uploaded_at = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.String(50), default="Processed")


class Product(db.Model):
    __tablename__ = 'products'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    name = db.Column(db.String(150), nullable=False)
    category = db.Column(db.String(100), default="General")
    current_inventory = db.Column(db.Float, default=0.0)
    unit_price = db.Column(db.Float, default=10.0)
    reorder_threshold = db.Column(db.Float, default=20.0)
    last_updated = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    sales_history = db.relationship('DailySales', backref='product', lazy=True, cascade="all, delete-orphan")
    forecasts = db.relationship('ForecastResult', backref='product', lazy=True, cascade="all, delete-orphan")
    alerts = db.relationship('Alert', backref='product', lazy=True, cascade="all, delete-orphan")

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'category': self.category,
            'current_inventory': self.current_inventory,
            'unit_price': self.unit_price,
            'last_updated': self.last_updated.strftime('%Y-%m-%d %H:%M') if self.last_updated else ''
        }


class DailySales(db.Model):
    __tablename__ = 'daily_sales'
    
    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)
    sale_date = db.Column(db.Date, nullable=False)
    units_sold = db.Column(db.Float, nullable=False, default=0.0)
    stock_level = db.Column(db.Float, nullable=True)


class ForecastResult(db.Model):
    __tablename__ = 'forecast_results'
    
    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)
    forecast_date = db.Column(db.Date, nullable=False)
    predicted_demand = db.Column(db.Float, nullable=False)
    lower_bound = db.Column(db.Float, nullable=False)
    upper_bound = db.Column(db.Float, nullable=False)
    model_used = db.Column(db.String(50), default="Prophet")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class Alert(db.Model):
    __tablename__ = 'alerts'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)
    alert_type = db.Column(db.String(50), nullable=False)  # 'RESTOCK_SOON', 'OVERSTOCK_RISK', 'OPTIMAL'
    severity = db.Column(db.String(20), default='warning')  # 'danger', 'warning', 'success', 'info'
    message = db.Column(db.String(255), nullable=False)
    current_stock = db.Column(db.Float, nullable=False)
    predicted_demand_14d = db.Column(db.Float, nullable=False)
    recommended_order = db.Column(db.Float, default=0.0)
    days_of_supply = db.Column(db.Float, default=0.0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_resolved = db.Column(db.Boolean, default=False)

    def to_dict(self):
        return {
            'id': self.id,
            'product_name': self.product.name if self.product else 'Unknown',
            'product_id': self.product_id,
            'alert_type': self.alert_type,
            'severity': self.severity,
            'message': self.message,
            'current_stock': round(self.current_stock, 1),
            'predicted_demand_14d': round(self.predicted_demand_14d, 1),
            'recommended_order': round(self.recommended_order, 1),
            'days_of_supply': round(self.days_of_supply, 1),
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M'),
            'is_resolved': self.is_resolved
        }
