import os
import pandas as pd
import numpy as np
from datetime import datetime
from models import db, Product, DailySales, ForecastResult, Alert, UploadHistory
from ml_engine import OptiStockForecaster, evaluate_stock_alerts

def find_column(df, possible_names):
    """Finds a column name in a dataframe matching any of the possible names (case-insensitive)."""
    cols_map = {col.lower().replace('_', ' ').replace('-', ' ').strip(): col for col in df.columns}
    for name in possible_names:
        clean_name = name.lower().replace('_', ' ').replace('-', ' ').strip()
        if clean_name in cols_map:
            return cols_map[clean_name]
    return None

def process_uploaded_csv(filepath, user_id, filename="uploaded_data.csv"):
    """
    Parses, cleans, and saves uploaded sales & inventory CSV into PostgreSQL/SQLite database.
    Immediately generates 14-day forecasts and restock alerts.
    """
    try:
        # Read CSV with pandas
        try:
            df = pd.read_csv(filepath)
        except Exception:
            df = pd.read_csv(filepath, encoding='latin1')
            
        if df.empty:
            return {'success': False, 'error': 'The uploaded CSV file is empty.'}

        # Map required columns
        date_col = find_column(df, ['Date', 'Sale Date', 'Timestamp', 'Day'])
        product_col = find_column(df, ['Product', 'Product Name', 'Item', 'SKU', 'Product_Name'])
        units_col = find_column(df, ['Units Sold', 'UnitsSold', 'Sales', 'Quantity', 'Quantity Sold', 'Units_Sold'])
        inventory_col = find_column(df, ['Inventory', 'Stock', 'Stock Level', 'Current Stock', 'Stock_Level', 'Quantity in Stock'])

        if not date_col or not product_col or not units_col:
            missing = []
            if not date_col: missing.append("Date")
            if not product_col: missing.append("Product")
            if not units_col: missing.append("Units Sold")
            return {
                'success': False,
                'error': f"CSV is missing required column(s): {', '.join(missing)}. Expected columns: Date, Product, Units Sold, Inventory."
            }

        # Parse & clean data
        df['parsed_date'] = pd.to_datetime(df[date_col], errors='coerce')
        df = df.dropna(subset=['parsed_date'])
        
        df['clean_product'] = df[product_col].astype(str).str.strip()
        df = df[df['clean_product'] != '']
        
        df['clean_units'] = pd.to_numeric(df[units_col], errors='coerce').fillna(0.0).clip(lower=0.0)
        
        if inventory_col:
            df['clean_inventory'] = pd.to_numeric(df[inventory_col], errors='coerce').ffill().fillna(50.0)
        else:
            df['clean_inventory'] = 50.0

        if len(df) == 0:
            return {'success': False, 'error': 'No valid date and product rows could be parsed from the file.'}

        # Clear existing data for this user to keep dashboard fresh and consistent
        existing_products = Product.query.filter_by(user_id=user_id).all()
        for ep in existing_products:
            db.session.delete(ep)
        db.session.commit()

        # Group by product
        distinct_products = df['clean_product'].unique()
        total_records_inserted = 0

        for prod_name in distinct_products:
            prod_df = df[df['clean_product'] == prod_name].sort_values('parsed_date')
            
            latest_inventory = float(prod_df['clean_inventory'].iloc[-1])
            category = "General Retail"
            if any(w in prod_name.lower() for w in ['milk', 'bread', 'butter', 'egg', 'cheese', 'yogurt']):
                category = "Dairy & Bakery"
            elif any(w in prod_name.lower() for w in ['rice', 'oil', 'flour', 'sugar', 'salt', 'spice']):
                category = "Grocery & Staples"
            elif any(w in prod_name.lower() for w in ['apple', 'banana', 'orange', 'tomato', 'potato', 'onion']):
                category = "Fresh Produce"
            elif any(w in prod_name.lower() for w in ['soap', 'shampoo', 'paste', 'detergent', 'cleaner']):
                category = "Personal & Home Care"
            elif any(w in prod_name.lower() for w in ['coke', 'pepsi', 'juice', 'water', 'tea', 'coffee']):
                category = "Beverages"

            product = Product(
                user_id=user_id,
                name=prod_name,
                category=category,
                current_inventory=latest_inventory,
                unit_price=round(np.random.uniform(2.5, 45.0), 2)
            )
            db.session.add(product)
            db.session.flush()

            # Insert Daily Sales
            sales_rows = []
            for _, row in prod_df.iterrows():
                sale = DailySales(
                    product_id=product.id,
                    sale_date=row['parsed_date'].date(),
                    units_sold=float(row['clean_units']),
                    stock_level=float(row['clean_inventory'])
                )
                db.session.add(sale)
                sales_rows.append({'ds': row['parsed_date'], 'y': float(row['clean_units'])})
                total_records_inserted += 1

            # Run ML Forecast
            sales_for_ml = pd.DataFrame(sales_rows)
            forecast_df = OptiStockForecaster.forecast_product(sales_for_ml, horizon_days=14)

            for _, f_row in forecast_df.iterrows():
                f_res = ForecastResult(
                    product_id=product.id,
                    forecast_date=f_row['date'],
                    predicted_demand=float(f_row['yhat']),
                    lower_bound=float(f_row['yhat_lower']),
                    upper_bound=float(f_row['yhat_upper']),
                    model_used=f_row['model_used']
                )
                db.session.add(f_res)

            # Generate Smart Alert
            alert_info = evaluate_stock_alerts(latest_inventory, forecast_df)
            alert = Alert(
                user_id=user_id,
                product_id=product.id,
                alert_type=alert_info['alert_type'],
                severity=alert_info['severity'],
                message=alert_info['message'],
                current_stock=latest_inventory,
                predicted_demand_14d=alert_info['predicted_demand_14d'],
                recommended_order=alert_info['recommended_order'],
                days_of_supply=alert_info['days_of_supply']
            )
            db.session.add(alert)

        # Record upload history
        upload_record = UploadHistory(
            user_id=user_id,
            filename=filename,
            records_count=total_records_inserted,
            products_count=len(distinct_products),
            status="Processed & Forecasted"
        )
        db.session.add(upload_record)
        db.session.commit()

        return {
            'success': True,
            'records': total_records_inserted,
            'products': len(distinct_products),
            'filename': filename
        }

    except Exception as e:
        db.session.rollback()
        return {'success': False, 'error': f"Error processing file: {str(e)}"}
