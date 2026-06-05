import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestRegressor
from sklearn.preprocessing import LabelEncoder
import joblib

# Synthetic training data
np.random.seed(42)
n = 1000

soil_types = ['Black', 'Red', 'Alluvial', 'Laterite', 'Sandy']
le_soil = LabelEncoder()
le_crop = LabelEncoder()

data = {
    'temperature': np.random.uniform(20, 40, n),
    'rainfall': np.random.uniform(50, 300, n),
    'humidity': np.random.uniform(40, 90, n),
    'soil_type': np.random.choice(soil_types, n),
    'crop_type': ['Sugarcane'] * n,
    'growth_period_days': np.random.randint(270, 540, n),
}

df = pd.DataFrame(data)
df['soil_encoded'] = le_soil.fit_transform(df['soil_type'])
df['crop_encoded'] = le_crop.fit_transform(df['crop_type'])

# Yield formula with some noise
df['yield'] = (
    0.3 * df['rainfall'] +
    1.5 * df['humidity'] -
    2.0 * df['temperature'] +
    0.05 * df['growth_period_days'] +
    np.random.normal(0, 10, n) + 50
)

X = df[['temperature', 'rainfall', 'humidity', 'soil_encoded', 'crop_encoded', 'growth_period_days']]
y = df['yield']

model = RandomForestRegressor(n_estimators=200, max_depth=15, random_state=42)
model.fit(X, y)

joblib.dump(model, '/Users/musashi/Desktop/greenwatch/greenwatch-backend/ml_models/yield_model.pkl')
print("yield_model.pkl saved!")