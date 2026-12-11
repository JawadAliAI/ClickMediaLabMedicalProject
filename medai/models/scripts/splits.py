import warnings; warnings.filterwarnings("ignore")
import joblib, pandas as pd
m=joblib.load("C:/Users/Dell/Downloads/Medical project/Biological_Age_Prediction/xgb_model_reg.pkl")
df=m.get_booster().trees_to_dataframe(); s=df[df.Feature!='Leaf']
print(s.groupby('Feature').Split.describe(percentiles=[.05,.5,.95]).round(2).to_string())
print("leaf range",df[df.Feature=='Leaf'].Gain.min(),df[df.Feature=='Leaf'].Gain.max())
