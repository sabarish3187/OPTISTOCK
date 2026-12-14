import pandas as pd
import numpy as np
from datetime import datetime, timedelta

def generate_sample_dataset(output_path="sample_inventory.csv", days=60):
    """
    Generates a realistic supermarket/shop sales and inventory dataset
    with columns: Date, Product, Units Sold, Inventory
    """
    end_date = datetime.now()
    start_date = end_date - timedelta(days=days)
    date_range = pd.date_range(start=start_date, end=end_date, freq='D')
    
    products_config = [
        {
            'name': 'Whole Milk 1L',
            'base_demand': 45,
            'weekend_boost': 1.4,
            'volatility': 6,
            'current_inventory': 35,  # Only ~0.7 days supply -> Critical Restock Soon!
            'initial_inventory': 600
        },
        {
            'name': 'Artisan Sourdough Bread',
            'base_demand': 28,
            'weekend_boost': 1.6,
            'volatility': 4,
            'current_inventory': 40,  # ~1.2 days supply -> Warning Restock Soon!
            'initial_inventory': 400
        },
        {
            'name': 'Basmati Rice 5kg',
            'base_demand': 14,
            'weekend_boost': 1.1,
            'volatility': 2,
            'current_inventory': 210,  # ~15 days supply -> Optimal Stock
            'initial_inventory': 350
        },
        {
            'name': 'Organic Olive Oil 750ml',
            'base_demand': 6,
            'weekend_boost': 1.2,
            'volatility': 1.5,
            'current_inventory': 340,  # ~56 days supply -> Overstock Risk!
            'initial_inventory': 400
        },
        {
            'name': 'Fresh Gala Apples 1kg',
            'base_demand': 32,
            'weekend_boost': 1.3,
            'volatility': 5,
            'current_inventory': 480,  # ~14 days supply -> Optimal Stock
            'initial_inventory': 700
        },
        {
            'name': 'Greek Yogurt 500g',
            'base_demand': 22,
            'weekend_boost': 1.25,
            'volatility': 3,
            'current_inventory': 18,  # Under 1 day supply -> Critical Restock Soon!
            'initial_inventory': 350
        },
        {
            'name': 'Premium Dish Soap 750ml',
            'base_demand': 8,
            'weekend_boost': 1.05,
            'volatility': 2,
            'current_inventory': 450,  # ~56 days supply -> Overstock Risk!
            'initial_inventory': 500
        },
        {
            'name': 'Cold Brew Coffee 250ml',
            'base_demand': 20,
            'weekend_boost': 1.35,
            'volatility': 4,
            'current_inventory': 290,  # ~14 days supply -> Optimal Stock
            'initial_inventory': 420
        }
    ]
    
    rows = []
    
    for prod in products_config:
        stock = prod['initial_inventory']
        total_days = len(date_range)
        
        for idx, date in enumerate(date_range):
            # Day of week boost (0=Mon, 5=Sat, 6=Sun)
            is_weekend = date.weekday() in [5, 6]
            multiplier = prod['weekend_boost'] if is_weekend else 1.0
            
            # Small upward trend over time
            trend = 1.0 + (idx / total_days) * 0.15
            
            # Calculate daily sales
            noise = np.random.normal(0, prod['volatility'])
            units_sold = max(1, int(round((prod['base_demand'] * multiplier * trend) + noise)))
            
            # Smooth stock depletion towards the configured current_inventory on the last day
            fraction = idx / (total_days - 1) if total_days > 1 else 1.0
            curr_stock_sim = int(round(prod['initial_inventory'] * (1 - fraction) + prod['current_inventory'] * fraction))
            
            rows.append({
                'Date': date.strftime('%Y-%m-%d'),
                'Product': prod['name'],
                'Units Sold': units_sold,
                'Inventory': max(0, curr_stock_sim)
            })
            
    df = pd.DataFrame(rows)
    df.to_csv(output_path, index=False)
    print(f"Generated sample dataset with {len(df)} rows at '{output_path}'")
    return output_path

if __name__ == '__main__':
    generate_sample_dataset()
