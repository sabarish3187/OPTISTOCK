import os
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, send_file
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from config import Config
from models import db, User, Product, DailySales, ForecastResult, Alert, UploadHistory
from utils import process_uploaded_csv
from sample_data_generator import generate_sample_dataset

app = Flask(__name__)
app.config.from_object(Config)

# Initialize extensions
db.init_app(app)
login_manager = LoginManager()
login_manager.login_view = 'login'
login_manager.login_message_category = 'info'
login_manager.init_app(app)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# Ensure upload directory exists
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Create database tables and ensure sample csv exists
with app.app_context():
    db.create_all()
    sample_csv_path = os.path.join(Config.BASE_DIR, 'sample_inventory.csv')
    if not os.path.exists(sample_csv_path):
        try:
            generate_sample_dataset(sample_csv_path)
        except Exception as e:
            print(f"Sample generation notice: {e}")

# ----------------- PUBLIC ROUTES ----------------- #

@app.route('/')
def index():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    return render_template('index.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip().lower()
        shop_name = request.form.get('shop_name', '').strip() or "My Retail Store"
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')
        load_demo = request.form.get('load_demo_data') == 'on'

        if not username or not email or not password:
            flash('All fields are required.', 'danger')
            return render_template('register.html')

        if password != confirm_password:
            flash('Passwords do not match.', 'danger')
            return render_template('register.html')

        if User.query.filter((User.username == username) | (User.email == email)).first():
            flash('Username or Email is already registered.', 'danger')
            return render_template('register.html')

        new_user = User(username=username, email=email, shop_name=shop_name)
        new_user.set_password(password)
        db.session.add(new_user)
        db.session.commit()

        login_user(new_user)

        # Automatically load demo data if checked for instant wow factor
        if load_demo:
            sample_path = os.path.join(Config.BASE_DIR, 'sample_inventory.csv')
            if os.path.exists(sample_path):
                process_uploaded_csv(sample_path, new_user.id, "demo_supermarket_data.csv")
                flash('Welcome to OptiStock! Demo store dataset has been loaded.', 'success')
                return redirect(url_for('dashboard'))

        flash('Account created successfully! Upload your sales CSV to start forecasting.', 'success')
        return redirect(url_for('dashboard'))

    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))

    if request.method == 'POST':
        login_id = request.form.get('login_id', '').strip()
        password = request.form.get('password', '')

        user = User.query.filter((User.username == login_id) | (User.email == login_id.lower())).first()

        if user and user.check_password(password):
            login_user(user, remember=True)
            flash(f'Welcome back, {user.username}!', 'success')
            next_page = request.args.get('next')
            return redirect(next_page or url_for('dashboard'))
        else:
            flash('Invalid username/email or password.', 'danger')

    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have been logged out safely.', 'info')
    return redirect(url_for('index'))

@app.route('/about')
def about():
    return render_template('about.html')

# ----------------- SAAS DASHBOARD & CORE ----------------- #

@app.route('/dashboard')
@login_required
def dashboard():
    products = Product.query.filter_by(user_id=current_user.id).all()
    alerts = Alert.query.filter_by(user_id=current_user.id, is_resolved=False).order_by(Alert.severity.asc()).all()
    
    # Calculate key metrics
    total_skus = len(products)
    stockout_risks = sum(1 for a in alerts if a.alert_type == 'RESTOCK_SOON')
    overstock_risks = sum(1 for a in alerts if a.alert_type == 'OVERSTOCK_RISK')
    
    total_predicted_demand = sum(a.predicted_demand_14d for a in alerts)
    total_current_inventory = sum(p.current_inventory for p in products)
    
    # Inventory Health Score (0 to 100%)
    if total_skus > 0:
        optimal_count = sum(1 for a in alerts if a.alert_type == 'OPTIMAL')
        health_score = int(round((optimal_count / total_skus) * 100))
    else:
        health_score = 100

    recent_uploads = UploadHistory.query.filter_by(user_id=current_user.id).order_by(UploadHistory.uploaded_at.desc()).limit(5).all()

    bar_chart_data = {
        'labels': [p.name for p in products],
        'current_stock': [p.current_inventory for p in products],
        'predicted_demand': [p.alerts[0].predicted_demand_14d if p.alerts else 0 for p in products]
    }

    return render_template(
        'dashboard.html',
        products=products,
        alerts=alerts,
        total_skus=total_skus,
        stockout_risks=stockout_risks,
        overstock_risks=overstock_risks,
        total_predicted_demand=round(total_predicted_demand, 0),
        total_current_inventory=round(total_current_inventory, 0),
        health_score=health_score,
        recent_uploads=recent_uploads,
        bar_chart_data=bar_chart_data
    )

@app.route('/upload', methods=['GET', 'POST'])
@login_required
def upload():
    if request.method == 'POST':
        if 'file' not in request.files:
            flash('No file selected.', 'danger')
            return redirect(request.url)

        file = request.files['file']
        if file.filename == '':
            flash('No file selected.', 'danger')
            return redirect(request.url)

        if not (file.filename.endswith('.csv') or file.filename.endswith('.txt')):
            flash('Please upload a valid CSV file (.csv).', 'danger')
            return redirect(request.url)

        save_path = os.path.join(app.config['UPLOAD_FOLDER'], f"user_{current_user.id}_{file.filename}")
        file.save(save_path)

        result = process_uploaded_csv(save_path, current_user.id, file.filename)
        
        if result['success']:
            flash(f"Successfully processed {result['records']} sales records across {result['products']} products! Demand forecasts and restock alerts are ready.", 'success')
            return redirect(url_for('dashboard'))
        else:
            flash(result.get('error', 'Error parsing file.'), 'danger')
            return redirect(request.url)

    upload_history = UploadHistory.query.filter_by(user_id=current_user.id).order_by(UploadHistory.uploaded_at.desc()).all()
    return render_template('upload.html', upload_history=upload_history)

@app.route('/alerts')
@login_required
def alerts():
    all_alerts = Alert.query.filter_by(user_id=current_user.id).order_by(Alert.is_resolved.asc(), Alert.severity.asc()).all()
    return render_template('alerts.html', alerts=all_alerts)

@app.route('/iot-sensors')
@login_required
def iot_sensors():
    products = Product.query.filter_by(user_id=current_user.id).all()
    return render_template('iot_sensors.html', products=products)

@app.route('/download-sample')
def download_sample():
    sample_path = os.path.join(Config.BASE_DIR, 'sample_inventory.csv')
    if not os.path.exists(sample_path):
        generate_sample_dataset(sample_path)
    return send_file(sample_path, as_attachment=True, download_name="optistock_sample_inventory.csv", mimetype='text/csv')

# ----------------- REST API ENDPOINTS ----------------- #

@app.route('/api/load-demo-data', methods=['POST'])
@login_required
def api_load_demo_data():
    sample_path = os.path.join(Config.BASE_DIR, 'sample_inventory.csv')
    if not os.path.exists(sample_path):
        generate_sample_dataset(sample_path)
    
    result = process_uploaded_csv(sample_path, current_user.id, "sample_supermarket_inventory.csv")
    if result['success']:
        return jsonify({'status': 'success', 'message': 'Demo data loaded successfully!', 'data': result})
    return jsonify({'status': 'error', 'message': result.get('error', 'Failed to load demo data')}), 400

@app.route('/api/forecast-data/<int:product_id>')
@login_required
def api_forecast_data(product_id):
    product = Product.query.filter_by(id=product_id, user_id=current_user.id).first()
    if not product:
        return jsonify({'error': 'Product not found'}), 404

    # Fetch last 30 historical sales days
    history = DailySales.query.filter_by(product_id=product.id).order_by(DailySales.sale_date.asc()).all()
    forecasts = ForecastResult.query.filter_by(product_id=product.id).order_by(ForecastResult.forecast_date.asc()).all()
    alert = Alert.query.filter_by(product_id=product.id).first()

    hist_labels = [s.sale_date.strftime('%b %d') for s in history]
    hist_values = [s.units_sold for s in history]
    
    forecast_labels = [f.forecast_date.strftime('%b %d') for f in forecasts]
    forecast_values = [f.predicted_demand for f in forecasts]
    lower_bounds = [f.lower_bound for f in forecasts]
    upper_bounds = [f.upper_bound for f in forecasts]

    model_used = forecasts[0].model_used if forecasts else "Prophet ML"

    return jsonify({
        'product_name': product.name,
        'category': product.category,
        'current_stock': product.current_inventory,
        'model_used': model_used,
        'historical': {
            'labels': hist_labels,
            'values': hist_values
        },
        'forecast': {
            'labels': forecast_labels,
            'values': forecast_values,
            'lower_bounds': lower_bounds,
            'upper_bounds': upper_bounds
        },
        'alert': alert.to_dict() if alert else None
    })

@app.route('/api/resolve-alert/<int:alert_id>', methods=['POST'])
@login_required
def api_resolve_alert(alert_id):
    alert = Alert.query.filter_by(id=alert_id, user_id=current_user.id).first()
    if not alert:
        return jsonify({'error': 'Alert not found'}), 404

    alert.is_resolved = True
    db.session.commit()
    return jsonify({'status': 'success', 'message': f'Restock task for {alert.product.name} marked as complete!'})

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=True)
