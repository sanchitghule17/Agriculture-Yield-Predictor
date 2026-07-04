import sys
import os
import pandas as pd

# Add backend directory to path
sys.path.append(os.path.dirname(__file__))

from data_acquisition import fetch_weather_dataframe, generate_market_data, CROP_METADATA
from preprocessing import aggregate_and_engineer_weather, align_weather_and_market
from models import BlendedModel, prepare_regression_features
from datetime import datetime, timedelta

def run_tests():
    print("=" * 60)
    print("STARTING BACKEND PIPELINE VERIFICATION")
    print("=" * 60)
    
    # 1. Verify Crops Metadata
    print("\n[STEP 1] Verifying Crops Metadata...")
    print(f"Supported Crops: {list(CROP_METADATA.keys())}")
    assert len(CROP_METADATA) > 0, "No crops metadata found."
    print("[SUCCESS] Crops metadata OK.")
    
    # 2. Verify Weather Data Ingestion (Using Onion as test crop)
    print("\n[STEP 2] Verifying Weather Data Ingestion & Fallback...")
    start_date = "2020-01-01"
    end_date = "2021-12-31"
    df_weather = fetch_weather_dataframe("onion", start_date, end_date)
    print(f"Weather Data shape: {df_weather.shape}")
    assert len(df_weather) > 0, "Weather data is empty."
    assert "tmax" in df_weather.columns, "tmax missing from weather data."
    print("[SUCCESS] Weather data ingestion OK.")
    
    # 3. Verify Market Data Generation
    print("\n[STEP 3] Verifying Market Data Simulation...")
    df_market = generate_market_data("onion", start_date, end_date, df_weather)
    print(f"Market Data shape: {df_market.shape}")
    assert len(df_market) > 0, "Market data is empty."
    assert "price" in df_market.columns, "price missing from market data."
    print("[SUCCESS] Market data simulation OK.")
    
    # 4. Verify Alignment & Preprocessing
    print("\n[STEP 4] Verifying Preprocessing & Alignment...")
    df_weather_weekly = aggregate_and_engineer_weather(df_weather)
    print(f"Weekly Weather shape: {df_weather_weekly.shape}")
    assert "precip_cum_4w" in df_weather_weekly.columns, "precip_cum_4w feature missing."
    
    df_aligned = align_weather_and_market(df_market, df_weather_weekly)
    print(f"Aligned Data shape: {df_aligned.shape}")
    assert len(df_aligned) > 0, "Aligned dataset is empty."
    assert "price_clean" in df_aligned.columns, "price_clean missing after alignment."
    print("[SUCCESS] Preprocessing and alignment OK.")
    
    # 5. Verify Modeling, Training and Evaluation
    print("\n[STEP 5] Verifying Model Training & Blended Forecasting...")
    model = BlendedModel()
    price_metrics, yield_metrics = model.train_and_evaluate(df_aligned)
    
    print("Price Metrics (Ensemble):")
    print(f"  Prophet (or SARIMAX fallback) MAPE: {price_metrics['ts']['mape']:.4f}")
    print(f"  XGBoost Regressor MAPE:            {price_metrics['xgb']['mape']:.4f}")
    print(f"  Blended Ensemble MAPE:             {price_metrics['blend']['mape']:.4f}")
    print("Yield Metrics:")
    print(f"  XGBoost Yield Regressor MAPE:      {yield_metrics['mape']:.4f}")
    
    assert "blend" in price_metrics, "Blended metrics missing."
    assert price_metrics["blend"]["rmse"] > 0, "RMSE should be positive."
    print("[SUCCESS] Model training & evaluation OK.")
    
    # 6. Verify Future Forecasting
    print("\n[STEP 6] Verifying Future Forecasting (12 Weeks)...")
    # Simulate a future weather dataframe
    df_feat = prepare_regression_features(df_aligned)
    last_row = df_feat.iloc[-1].to_dict()
    last_date = df_aligned["date"].max()
    
    future_dates = [last_date + timedelta(weeks=i) for i in range(1, 13)]
    
    # Simulate future weather
    from data_acquisition import generate_simulated_weather
    future_start_str = future_dates[0].strftime("%Y-%m-%d")
    future_end_str = future_dates[-1].strftime("%Y-%m-%d")
    raw_fut_weather = generate_simulated_weather("onion", future_start_str, future_end_str)
    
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
    
    price_preds, yield_preds = model.predict_future(last_row, future_dates, df_fut_w_weekly)
    print(f"Price predictions count: {len(price_preds)}")
    print(f"Yield predictions count: {len(yield_preds)}")
    assert len(price_preds) == 12, "Incorrect forecast length."
    print("[SUCCESS] Future forecasting OK.")
    
    print("\n" + "=" * 60)
    print("ALL TESTS COMPLETED SUCCESSFULLY!")
    print("=" * 60)

if __name__ == "__main__":
    try:
        run_tests()
        sys.exit(0)
    except Exception as e:
        print(f"\n[ERROR] TEST RUN FAILED: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        sys.exit(1)
