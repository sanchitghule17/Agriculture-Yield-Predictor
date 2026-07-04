from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import List, Dict, Any

from data_acquisition import CROP_METADATA, fetch_weather_dataframe, generate_market_data, generate_simulated_weather
from preprocessing import aggregate_and_engineer_weather, align_weather_and_market
from models import BlendedModel, prepare_regression_features

app = FastAPI(title="Agriculture Yield & Price Predictor API")

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # In development, allow all. Vite config can proxy it too.
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory storage for models and datasets to avoid reloading
MODELS_CACHE: Dict[str, BlendedModel] = {}
DATASETS_CACHE: Dict[str, pd.DataFrame] = {}

class TrainResponse(BaseModel):
    crop: str
    price_metrics: Dict[str, Dict[str, float]]
    yield_metrics: Dict[str, float]
    feature_importances: Dict[str, float]

def get_or_create_dataset(crop_key: str) -> pd.DataFrame:
    """
    Retrieves the aligned dataset for a crop. Utilizes in-memory cache.
    """
    if crop_key in DATASETS_CACHE:
        return DATASETS_CACHE[crop_key]
        
    if crop_key not in CROP_METADATA:
        raise HTTPException(status_code=404, detail=f"Crop '{crop_key}' not found.")
        
    start_date = "2016-01-01"
    # End date set to current date
    end_date = datetime.now().strftime("%Y-%m-%d")
    
    try:
        # Fetch weather data
        df_weather = fetch_weather_dataframe(crop_key, start_date, end_date)
        # Generate market data
        df_market = generate_market_data(crop_key, start_date, end_date, df_weather)
        # Aggregate weather to weekly
        df_weather_weekly = aggregate_and_engineer_weather(df_weather)
        # Merge and align
        df_aligned = align_weather_and_market(df_market, df_weather_weekly)
        
        # Cache it
        DATASETS_CACHE[crop_key] = df_aligned
        return df_aligned
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to ingest data for {crop_key}: {str(e)}")

@app.get("/api/crops")
def get_crops():
    """
    Returns metadata of all supported crops.
    """
    return CROP_METADATA

@app.get("/api/data/historical")
def get_historical_data(crop: str):
    """
    Returns historical combined weather and market data for the frontend dashboard.
    """
    df = get_or_create_dataset(crop)
    # Convert dates to string format for JSON serialization
    df_out = df.copy()
    df_out["date"] = df_out["date"].dt.strftime("%Y-%m-%d")
    return df_out.to_dict(orient="records")

@app.post("/api/train", response_model=TrainResponse)
def train_crop_model(crop: str):
    """
    Trains the XGBoost & Seasonal models on historical data for a crop.
    """
    df = get_or_create_dataset(crop)
    
    # Initialize and train model
    model = BlendedModel()
    price_metrics, yield_metrics = model.train_and_evaluate(df)
    
    # Cache model
    MODELS_CACHE[crop] = model
    
    feature_importances = model.get_feature_importances()
    
    return {
        "crop": crop,
        "price_metrics": price_metrics,
        "yield_metrics": yield_metrics,
        "feature_importances": feature_importances
    }

@app.get("/api/forecast")
def get_forecast(crop: str, horizon_weeks: int = 24):
    """
    Generates a forward forecast for price and yield index.
    """
    # 1. Get dataset
    df = get_or_create_dataset(crop)
    
    # 2. Get or train model
    if crop not in MODELS_CACHE:
        # Auto train if not trained
        model = BlendedModel()
        model.train_and_evaluate(df)
        MODELS_CACHE[crop] = model
    else:
        model = MODELS_CACHE[crop]
        
    last_row = prepare_regression_features(df).iloc[-1].to_dict()
    last_date = df["date"].max()
    
    # Generate future dates
    future_dates = pd.date_range(start=last_date + pd.Timedelta(weeks=1), periods=horizon_weeks, freq='W-SUN')
    
    # 3. Predict future weather (simulate)
    start_fut_str = future_dates[0].strftime("%Y-%m-%d")
    end_fut_str = future_dates[-1].strftime("%Y-%m-%d")
    
    raw_fut_weather = generate_simulated_weather(crop, start_fut_str, end_fut_str)
    
    # Process future weather
    records = []
    params_data = raw_fut_weather["properties"]["parameter"]
    for d_str in params_data["T2M_MAX"].keys():
        dt = datetime.strptime(d_str, "%Y%m%d")
        records.append({
            "date": dt,
            "tmax": params_data["T2M_MAX"][d_str],
            "tmin": params_data["T2M_MIN"][d_str],
            "precipitation": params_data["PRECTOTCORR"][d_str],
            "solar_radiation": params_data["ALLSKY_SFC_SW_DWN"][d_str],
            "soil_moisture": params_data["GWETROOT"][d_str]
        })
    df_fut_w = pd.DataFrame(records).sort_values("date").reset_index(drop=True)
    df_fut_w_weekly = aggregate_and_engineer_weather(df_fut_w)
    
    # 4. Generate Predictions
    price_preds, yield_preds = model.predict_future(last_row, future_dates, df_fut_w_weekly)
    
    # 5. Format Output
    output_records = []
    for idx, dt in enumerate(future_dates):
        w_row = df_fut_w_weekly.iloc[idx]
        output_records.append({
            "date": dt.strftime("%Y-%m-%d"),
            "price_pred": round(price_preds[idx], 2),
            "yield_pred": round(yield_preds[idx], 2),
            "temp_max": w_row["temp_max_mean"],
            "precip": w_row["precip_sum"],
            "soil_moisture": w_row["soil_moisture_mean"]
        })
        
    return {
        "crop": crop,
        "forecast": output_records,
        "metrics": {
            "price": model.price_metrics,
            "yield": model.yield_metrics
        }
    }

@app.get("/api/weather/insights")
def get_weather_insights(crop: str):
    """
    Returns summary statistics and identification of weather anomalies in history.
    """
    df = get_or_create_dataset(crop)
    
    # 1. Drought identification: weeks where soil_moisture_mean < 0.25 (specifically in cropping season)
    drought_weeks = df[df["soil_moisture_mean"] < 0.22]
    
    # 2. Extreme rainfall: weeks where precip_sum > 100mm
    heavy_rain_weeks = df[df["precip_sum"] > 90.0]
    
    # 3. Heatwave weeks: temp_max_max > 38.0
    heatwave_weeks = df[df["temp_max_max"] > 37.0]
    
    # Convert dates to strings
    def format_subset(sub_df):
        return sub_df[["date", "temp_max_max", "precip_sum", "soil_moisture_mean", "price", "yield_index"]].copy().assign(
            date=lambda x: x["date"].dt.strftime("%Y-%m-%d")
        ).to_dict(orient="records")
        
    return {
        "crop": crop,
        "crop_metadata": CROP_METADATA[crop],
        "stats": {
            "avg_temp_max": float(df["temp_max_mean"].mean()),
            "total_precip": float(df["precip_sum"].sum() / (len(df) / 52.18)), # annual estimate
            "avg_soil_moisture": float(df["soil_moisture_mean"].mean()),
        },
        "anomalies": {
            "drought_weeks_count": len(drought_weeks),
            "heavy_rain_weeks_count": len(heavy_rain_weeks),
            "heatwave_weeks_count": len(heatwave_weeks),
            "drought_samples": format_subset(drought_weeks.tail(5)),
            "heavy_rain_samples": format_subset(heavy_rain_weeks.tail(5)),
            "heatwave_samples": format_subset(heatwave_weeks.tail(5)),
        }
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)
