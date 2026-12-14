import logging
import numpy as np
import pandas as pd
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)

# Check if Prophet is available
PROPHET_AVAILABLE = False
try:
    from prophet import Prophet
    PROPHET_AVAILABLE = True
except (ImportError, Exception) as e:
    logger.info(f"Prophet not directly available or compiling ({e}). Using Enhanced Statistical ML Engine.")
    PROPHET_AVAILABLE = False


class OptiStockForecaster:
    """
    OptiStock Machine Learning & Predictive Analytics Engine.
    Handles Prophet time-series models with an adaptive statistical fallback engine.
    """
    
    @staticmethod
    def forecast_product(sales_df, horizon_days=14):
        """
        Takes a DataFrame with columns ['date', 'units_sold'] or ['ds', 'y']
        Returns a DataFrame with columns:
        ['date', 'yhat', 'yhat_lower', 'yhat_upper', 'model_used']
        """
        if sales_df.empty:
            return pd.DataFrame(columns=['date', 'yhat', 'yhat_lower', 'yhat_upper', 'model_used'])

        # Normalize column names
        df = sales_df.copy()
        if 'Date' in df.columns:
            df = df.rename(columns={'Date': 'ds'})
        elif 'date' in df.columns:
            df = df.rename(columns={'date': 'ds'})
            
        if 'Units Sold' in df.columns:
            df = df.rename(columns={'Units Sold': 'y'})
        elif 'units_sold' in df.columns:
            df = df.rename(columns={'units_sold': 'y'})
        elif 'sales' in df.columns:
            df = df.rename(columns={'sales': 'y'})

        # Clean types & fill missing dates
        df['ds'] = pd.to_datetime(df['ds'])
        df['y'] = pd.to_numeric(df['y'], errors='coerce').fillna(0.0)
        df['y'] = df['y'].clip(lower=0.0)
        
        # Aggregate duplicates by date
        df = df.groupby('ds', as_index=False)['y'].sum().sort_values('ds')
        
        # Resample daily to ensure regular time series
        df = df.set_index('ds').resample('D').sum().reset_index()
        
        # If very few points, use baseline extrapolation
        if len(df) < 5:
            return OptiStockForecaster._baseline_forecast(df, horizon_days)
            
        # Try Prophet First
        if PROPHET_AVAILABLE:
            try:
                return OptiStockForecaster._run_prophet(df, horizon_days)
            except Exception as pe:
                logger.warning(f"Prophet execution encountered error ({pe}), falling back to Statistical Time-Series ML.")
                return OptiStockForecaster._run_statistical_ml(df, horizon_days)
        else:
            return OptiStockForecaster._run_statistical_ml(df, horizon_days)

    @staticmethod
    def _run_prophet(df, horizon_days=14):
        """Run Facebook Prophet Model"""
        # Ensure weekly seasonality is captured if enough history
        has_enough_data = len(df) >= 14
        
        model = Prophet(
            daily_seasonality=False,
            weekly_seasonality=has_enough_data,
            yearly_seasonality=False,
            interval_width=0.80,
            growth='linear'
        )
        model.fit(df)
        
        future = model.make_future_dataframe(periods=horizon_days, freq='D', include_history=False)
        forecast = model.predict(future)
        
        result = pd.DataFrame({
            'date': pd.to_datetime(forecast['ds']).dt.date,
            'yhat': forecast['yhat'].clip(lower=0.0).round(1),
            'yhat_lower': forecast['yhat_lower'].clip(lower=0.0).round(1),
            'yhat_upper': forecast['yhat_upper'].clip(lower=0.0).round(1),
            'model_used': 'Prophet ML'
        })
        return result

    @staticmethod
    def _run_statistical_ml(df, horizon_days=14):
        """
        High-grade Time-Series Forecasting:
        - Multi-factor Day-of-Week Seasonality Decomposition
        - Linear Trend Projection
        - Exponential Weighted Moving Average (EWMA) recency bias
        - Confidence Interval based on historical standard error
        """
        df = df.copy()
        df['day_of_week'] = df['ds'].dt.dayofweek
        
        # Overall mean and standard deviation
        mean_y = df['y'].mean() if df['y'].mean() > 0 else 1.0
        std_y = df['y'].std() if not np.isnan(df['y'].std()) else mean_y * 0.25
        if std_y == 0:
            std_y = max(1.0, mean_y * 0.2)

        # Day of week seasonal multipliers
        dow_means = df.groupby('day_of_week')['y'].mean()
        dow_factors = {}
        for d in range(7):
            if d in dow_means and mean_y > 0:
                dow_factors[d] = max(0.4, dow_means[d] / mean_y)
            else:
                dow_factors[d] = 1.0

        # Linear trend calculation
        n = len(df)
        x = np.arange(n)
        y = df['y'].values
        if n > 1:
            slope, intercept = np.polyfit(x, y, 1)
        else:
            slope, intercept = 0.0, mean_y

        # EWMA for recent momentum
        ewma_recent = df['y'].ewm(span=min(7, n)).mean().iloc[-1]
        blend_base = (0.6 * ewma_recent) + (0.4 * mean_y)

        last_date = df['ds'].max()
        forecast_rows = []

        for i in range(1, horizon_days + 1):
            f_date = last_date + timedelta(days=i)
            dow = f_date.weekday()
            
            # Combine trend + EWMA base + day-of-week seasonality
            trend_val = intercept + slope * (n + i)
            base_pred = (0.7 * blend_base) + (0.3 * max(0.0, trend_val))
            yhat = max(0.0, base_pred * dow_factors.get(dow, 1.0))
            
            # Uncertainty expands slightly with horizon
            uncertainty = std_y * (1.0 + (i / horizon_days) * 0.4)
            yhat_lower = max(0.0, yhat - (1.28 * uncertainty))
            yhat_upper = max(0.0, yhat + (1.28 * uncertainty))

            forecast_rows.append({
                'date': f_date.date(),
                'yhat': round(float(yhat), 1),
                'yhat_lower': round(float(yhat_lower), 1),
                'yhat_upper': round(float(yhat_upper), 1),
                'model_used': 'OptiStock ML (Seasonality+Trend)'
            })

        return pd.DataFrame(forecast_rows)

    @staticmethod
    def _baseline_forecast(df, horizon_days=14):
        """Baseline forecast for minimal data points"""
        mean_val = float(df['y'].mean()) if not df.empty and df['y'].mean() > 0 else 5.0
        last_date = df['ds'].max() if not df.empty else datetime.utcnow()
        
        rows = []
        for i in range(1, horizon_days + 1):
            f_date = (last_date + timedelta(days=i)).date()
            rows.append({
                'date': f_date,
                'yhat': round(mean_val, 1),
                'yhat_lower': round(max(0.0, mean_val * 0.7), 1),
                'yhat_upper': round(mean_val * 1.3, 1),
                'model_used': 'Baseline Heuristic'
            })
        return pd.DataFrame(rows)


def evaluate_stock_alerts(current_stock, forecast_df, lead_time_days=3, safety_buffer=0.20):
    """
    Analyzes current inventory against future predicted demand.
    Generates smart alerts:
      - 'RESTOCK_SOON' (with danger/warning severity)
      - 'OVERSTOCK_RISK'
      - 'OPTIMAL'
    Calculates Days of Supply & Recommended Order Quantity.
    """
    if forecast_df.empty:
        return {
            'alert_type': 'OPTIMAL',
            'severity': 'success',
            'message': 'Inventory is sufficient for current sales pace.',
            'predicted_demand_14d': 0.0,
            'recommended_order': 0.0,
            'days_of_supply': 99.0
        }

    total_14d_demand = float(forecast_df['yhat'].sum())
    daily_avg_demand = total_14d_demand / max(1, len(forecast_df))
    
    if daily_avg_demand <= 0:
        daily_avg_demand = 0.1
        
    days_of_supply = current_stock / daily_avg_demand
    required_buffer_stock = total_14d_demand * (1.0 + safety_buffer)

    if days_of_supply <= 4:
        # Critical Stockout Risk
        recommended = max(10.0, round(required_buffer_stock - current_stock))
        return {
            'alert_type': 'RESTOCK_SOON',
            'severity': 'danger',
            'message': f'CRITICAL: Only {days_of_supply:.1f} days of stock remaining! High stockout risk.',
            'predicted_demand_14d': round(total_14d_demand, 1),
            'recommended_order': recommended,
            'days_of_supply': round(days_of_supply, 1)
        }
    elif days_of_supply <= 10 or current_stock < required_buffer_stock:
        # Moderate Restock Risk
        recommended = max(5.0, round(required_buffer_stock - current_stock))
        return {
            'alert_type': 'RESTOCK_SOON',
            'severity': 'warning',
            'message': f'Stock running low ({days_of_supply:.1f} days left). Reorder recommended before lead time.',
            'predicted_demand_14d': round(total_14d_demand, 1),
            'recommended_order': recommended,
            'days_of_supply': round(days_of_supply, 1)
        }
    elif days_of_supply >= 45:
        # Overstock Risk
        return {
            'alert_type': 'OVERSTOCK_RISK',
            'severity': 'warning',
            'message': f'High overstock risk! {days_of_supply:.1f} days of supply on hand. Consider promotions.',
            'predicted_demand_14d': round(total_14d_demand, 1),
            'recommended_order': 0.0,
            'days_of_supply': round(days_of_supply, 1)
        }
    else:
        # Optimal Inventory
        return {
            'alert_type': 'OPTIMAL',
            'severity': 'success',
            'message': f'Stock level is healthy ({days_of_supply:.1f} days of supply).',
            'predicted_demand_14d': round(total_14d_demand, 1),
            'recommended_order': 0.0,
            'days_of_supply': round(days_of_supply, 1)
        }
