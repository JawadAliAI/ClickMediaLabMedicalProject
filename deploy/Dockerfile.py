FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg curl && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir fastapi uvicorn[standard] httpx python-dotenv openai pydantic python-multipart \
    pandas numpy scipy scikit-learn xgboost joblib pymupdf pdfplumber pillow gTTS pydub markdown firebase-admin google-generativeai
WORKDIR /app
COPY medai ./medai
COPY combined ./combined
COPY ProWellChatDoc ./ProWellChatDoc
COPY LLMSMedicalnsightAPIWithJSONRefRanges ./LLMSMedicalnsightAPIWithJSONRefRanges
COPY Biological_Age_Prediction ./Biological_Age_Prediction
COPY Biological_age ./Biological_age
ENV PYTHONUNBUFFERED=1 PYTHONIOENCODING=utf-8
