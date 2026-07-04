import pandas as pd
import numpy as np

def clean_market_outliers(df_market, price_col="price", arrivals_col="arrivals", window=12):
    """
    Cleans market outliers using rolling median and Interquartile Range (IQR).
    Extreme price or arrival jumps beyond [median - 3*IQR, median + 3*IQR] are clipped.
    """
    df = df_market.copy()
    
    # Sort by date to ensure proper rolling calculation
    df = df.sort_values("date").reset_index(drop=True)
    
    for col in [price_col, arrivals_col]:
        if col in df.columns:
            rolling_median = df[col].rolling(window=window, min_periods=1, center=True).median()
            # Rolling IQR
            rolling_q25 = df[col].rolling(window=window, min_periods=1, center=True).quantile(0.25)
            rolling_q75 = df[col].rolling(window=window, min_periods=1, center=True).quantile(0.75)
            rolling_iqr = rolling_q75 - rolling_q25
            
            lower_bound = rolling_median - 3.0 * rolling_iqr
            upper_bound = rolling_median + 3.0 * rolling_iqr
            
            # Clip outliers
            df[f"{col}_clean"] = np.where(df[col] < lower_bound, lower_bound, df[col])
            df[f"{col}_clean"] = np.where(df[f"{col}_clean"] > upper_bound, upper_bound, df[f"{col}_clean"])
            
            # Interpolate if anything is null (boundary cases)
            df[f"{col}_clean"] = df[f"{col}_clean"].ffill().bfill()
        else:
            df[f"{col}_clean"] = df[col]
            
    return df

def aggregate_and_engineer_weather(df_weather):
    """
    Aggregates daily weather data to weekly intervals (ending on Sundays) and
    engineers features such as cumulative rainfall, moving temperature averages, etc.
    """
    df = df_weather.copy()
    df = df.sort_values("date").reset_index(drop=True)
    
    # Set date as index for resampling
    df.set_index("date", inplace=True)
    
    # Resample to weekly ending Sunday
    weekly = df.resample("W-SUN").agg({
        "tmax": ["mean", "max"],
        "tmin": ["mean", "min"],
        "precipitation": "sum",
        "solar_radiation": "mean",
        "soil_moisture": "mean"
    })
    
    # Flatten columns
    weekly.columns = [
        "temp_max_mean", "temp_max_max",
        "temp_min_mean", "temp_min_min",
        "precip_sum",
        "solar_rad_mean",
        "soil_moisture_mean"
    ]
    weekly = weekly.reset_index()
    
    # 3. Feature Engineering: Moving Averages & Cumulative sums
    # 4-week cumulative rainfall (approx 30 days)
    weekly["precip_cum_4w"] = weekly["precip_sum"].rolling(window=4, min_periods=1).sum()
    
    # 12-week cumulative rainfall (approx 90 days, crucial for sugarcane and monsoon reservoirs)
    weekly["precip_cum_12w"] = weekly["precip_sum"].rolling(window=12, min_periods=1).sum()
    
    # 4-week average temperature & soil moisture
    weekly["temp_max_avg_4w"] = weekly["temp_max_mean"].rolling(window=4, min_periods=1).mean()
    weekly["soil_moist_avg_4w"] = weekly["soil_moisture_mean"].rolling(window=4, min_periods=1).mean()
    
    # Temperature shocks (diff from recent history)
    weekly["temp_shock_4w"] = weekly["temp_max_mean"] - weekly["temp_max_avg_4w"]
    
    # Fill any NaNs created by rolling windows (should be none or minimal with min_periods=1)
    weekly = weekly.ffill().bfill()
    
    return weekly

def align_weather_and_market(df_market, df_weather_weekly):
    """
    Aligns the weekly market records with the weekly engineered weather features.
    """
    # Clean market records
    df_market_clean = clean_market_outliers(df_market)
    
    # Merge on date
    # Ensure both date columns are datetimes
    df_market_clean["date"] = pd.to_datetime(df_market_clean["date"])
    df_weather_weekly["date"] = pd.to_datetime(df_weather_weekly["date"])
    
    merged = pd.merge(df_market_clean, df_weather_weekly, on="date", how="inner")
    
    # Sort chronologically
    merged = merged.sort_values("date").reset_index(drop=True)
    return merged

if __name__ == "__main__":
    # Test Preprocessing
    from data_acquisition import fetch_weather_dataframe, generate_market_data
    start = "2016-01-01"
    end = "2026-06-30"
    print("Testing Preprocessing Pipeline...")
    w_df = fetch_weather_dataframe("onion", start, end)
    m_df = generate_market_data("onion", start, end, w_df)
    
    w_weekly = aggregate_and_engineer_weather(w_df)
    print("Weekly weather shape:", w_weekly.shape)
    
    aligned = align_weather_and_market(m_df, w_weekly)
    print("Aligned dataset shape:", aligned.shape)
    print("Columns in aligned:", list(aligned.columns))
