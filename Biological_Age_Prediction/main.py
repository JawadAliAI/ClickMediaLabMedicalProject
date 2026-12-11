from fastapi import FastAPI
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, computed_field
from typing import Literal, Annotated
import pickle
import pandas as pd
import joblib
import traceback
import os

from fastapi.middleware.cors import CORSMiddleware

# Path to your saved pickle file
model_path = "xgb_model_reg.pkl"  

# Load the model
model = joblib.load(model_path)

app=FastAPI()

app.add_middleware(
    CORSMiddleware,
    # ISS-008: local frontends only (override with CORS_ORIGINS)
    allow_origins=[o.strip() for o in os.getenv("CORS_ORIGINS", "http://localhost:9100,http://127.0.0.1:9100,http://localhost:5173,http://127.0.0.1:5173").split(",") if o.strip()],
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

#pydantic Model to validate data
class UserInput(BaseModel):
    age: Annotated[int, Field(gt=0, le=120,description='Age of the Patient')]
    albumin_gL: Annotated[float, Field(gt=0, le=70, description='Quantity of Albumin in gL')]
    creat_umol: Annotated[float, Field(gt=0, le=2000, description='Quantity of Creatnine in umol')]
    glucose_mmol: Annotated[float, Field(gt=0, le=40, description='Qunatity of Glucose in mmol')]
    lncrp: Annotated[float, Field(ge=-12, le=4, description='Natural log of CRP (mg/dL); may be negative')]
    lymph: Annotated[float, Field(gt=0, le=100, description='Lymphocytes %')]
    mcv: Annotated[float, Field(gt=0, le=150, description='MCV fL')]
    rdw: Annotated[float, Field(gt=0, le=40, description='RDW %')]
    alp: Annotated[float, Field(gt=0, le=2000, description='ALP U/L')]
    wbc: Annotated[float, Field(gt=0, le=100, description='WBC 10^9/L')]

@app.post('/predict')
def predict_premium(data: UserInput):
    try:
        input_df = pd.DataFrame(
            [
                {
                    'age': data.age,
                    'albumin_gL': data.albumin_gL,
                    'creat_umol': data.creat_umol,
                    'glucose_mmol': data.glucose_mmol,
                    'lncrp': data.lncrp,
                    'lymph': data.lymph,
                    'mcv': data.mcv,
                    'rdw': data.rdw,
                    'alp': data.alp,
                    'wbc': data.wbc
                }
            ]
        )

        prediction_value = float(model.predict(input_df)[0])  

        return JSONResponse(
            status_code=200,
            content={"Predicted Biological Age of Patient": prediction_value}
        )
    except Exception as e:
        print(f"Prediction error: {type(e).__name__}")
        return JSONResponse(status_code=500, content={"error": "Prediction failed."})

