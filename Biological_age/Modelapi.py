from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, field_validator
import os
import pickle
import numpy as np

# ---------------------------------------------------
# Load trained model
# ---------------------------------------------------
with open("model.pkl", "rb") as f:
    model = pickle.load(f)

# ---------------------------------------------------
# Load the scaler. The model was trained on scaled features, so predictions
# without it are meaningless -> fail closed (503) instead of silently skipping.
# ---------------------------------------------------
try:
    with open("scaler.pkl", "rb") as f:
        scaler = pickle.load(f)
    print("Scaler loaded successfully!")
except Exception as e:
    print(f"Error loading scaler: {type(e).__name__}")
    scaler = None

app = FastAPI(
    title="Biological Age Prediction API",
    description="This API predicts the Biological Age of a Patient using clinical input values.",
    version="1.1.0"
)

# ISS-008: local frontends only (override with CORS_ORIGINS)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in os.getenv("CORS_ORIGINS", "http://localhost:9100,http://127.0.0.1:9100,http://localhost:5173,http://127.0.0.1:5173").split(",") if o.strip()],
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

# ---------------------------------------------------
# Input schema with physiological plausibility bounds (ISS-015).
# Bounds are deliberately wide (reject obvious unit/entry errors, not
# abnormal-but-real values):
#   albumin_gl          10 - 70    g/L
#   creatinine_umoll    10 - 2000  umol/L
#   glucose_mmoll       1 - 40     mmol/L
#   crp_mgdl            0 - 50     mg/dL
#   lymphocyte_percent  0 - 100    %
#   mcv_fl              50 - 150   fL
#   rdw_percent         8 - 40     %
#   alkp_ul             5 - 2000   U/L
#   wbc_10_9l           0.5 - 100  10^9/L
#   chronic_age         18 - 90    years (model's validated adult range)
# ---------------------------------------------------
class InputData(BaseModel):
    albumin_gl: float = Field(ge=10, le=70)
    creatinine_umoll: float = Field(ge=10, le=2000)
    glucose_mmoll: float = Field(ge=1, le=40)
    crp_mgdl: float = Field(ge=0, le=50)
    lymphocyte_percent: float = Field(gt=0, le=100)
    mcv_fl: float = Field(ge=50, le=150)
    rdw_percent: float = Field(ge=8, le=40)
    alkp_ul: float = Field(ge=5, le=2000)
    wbc_10_9l: float = Field(ge=0.5, le=100)
    chronic_age: float

    @field_validator("chronic_age")
    @classmethod
    def _age_range(cls, v):
        if not (18 <= v <= 90):
            raise ValueError("chronic_age must be between 18 and 90 years; this model is only validated for adults aged 18-90.")
        return v


@app.get("/")
def root():
    return {"status": "API is running", "scaler_loaded": scaler is not None}


@app.post("/predict")
def predict(data: InputData):
    if scaler is None:
        raise HTTPException(status_code=503, detail="Model scaler unavailable; prediction disabled.")
    try:
        # Feature order must match training
        features = np.array([[
            data.albumin_gl, data.creatinine_umoll, data.glucose_mmoll, data.crp_mgdl,
            data.lymphocyte_percent, data.mcv_fl, data.rdw_percent, data.alkp_ul,
            data.wbc_10_9l, data.chronic_age,
        ]])
        features = scaler.transform(features)
        prediction = model.predict(features)[0]
        return {"predicted_biological_age": float(prediction), "status": "Success"}
    except Exception as e:
        print(f"Prediction error: {type(e).__name__}")
        raise HTTPException(status_code=500, detail="Prediction failed.")
