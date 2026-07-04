import os
import json
import requests
import pandas as pd
import numpy as np
from datetime import datetime, timedelta

# Crop geographical mapping in Maharashtra and references
CROP_METADATA = {
    "onion": {
        "name": "Onion",
        "state": "Maharashtra",
        "district": "Nashik",
        "lat": 19.9975,
        "lon": 73.7898,
        "type": "Kharif/Rabi/Late-Kharif",
        "sowing_months": [6, 10, 11],
        "harvest_months": [10, 3, 4],
        "weather_sensitivity": "unseasonal_rain_harvest",  # Heavy rain in Oct/Nov rots crop
        "base_price": 1800,  # Rs per Quintal
        "elasticity": -0.4,
    },
    "garlic": {
        "name": "Garlic",
        "state": "Maharashtra",
        "district": "Pune",
        "lat": 18.5204,
        "lon": 73.8567,
        "type": "Rabi",
        "sowing_months": [10, 11],
        "harvest_months": [2, 3],
        "weather_sensitivity": "frost_cold_wave",  # Extreme temperature anomalies
        "base_price": 8000,
        "elasticity": -0.3,
    },
    "sugarcane": {
        "name": "Sugarcane",
        "state": "Maharashtra",
        "district": "Kolhapur",
        "lat": 16.7050,
        "lon": 74.2433,
        "type": "Perennial (12-18 months)",
        "sowing_months": [1, 2, 10],
        "harvest_months": [11, 12, 1, 2, 3],
        "weather_sensitivity": "drought_annual",  # Cumulative rainfall deficit reduces yield
        "base_price": 3100,  # MSP / Fair remunerative price
        "elasticity": -0.15,
    },
    "soyabean": {
        "name": "Soyabean",
        "state": "Maharashtra",
        "district": "Latur",
        "lat": 18.4088,
        "lon": 76.5604,
        "type": "Kharif",
        "sowing_months": [6, 7],
        "harvest_months": [9, 10],
        "weather_sensitivity": "drought_monsoon",  # Low moisture in Jul/Aug kills crop
        "base_price": 4300,
        "elasticity": -0.35,
    },
    "muter": {
        "name": "Muter (Green Peas)",
        "state": "Maharashtra",
        "district": "Pune",
        "lat": 18.5204,
        "lon": 73.8567,
        "type": "Rabi",
        "sowing_months": [10, 11],
        "harvest_months": [1, 2],
        "weather_sensitivity": "heat_wave_early",  # Heat spike in Jan/Feb reduces yield
        "base_price": 3500,
        "elasticity": -0.5,
    },
    "wheat": {
        "name": "Wheat",
        "state": "Punjab",
        "district": "Ludhiana",
        "lat": 30.9010,
        "lon": 75.8573,
        "type": "Rabi",
        "sowing_months": [11, 12],
        "harvest_months": [4, 5],
        "weather_sensitivity": "heat_wave_harvest",  # March temperature spike cuts grain yield
        "base_price": 2275,
        "elasticity": -0.25,
    },
    "paddy": {
        "name": "Paddy (Rice)",
        "state": "West Bengal",
        "district": "Bardhaman",
        "lat": 23.2324,
        "lon": 87.8630,
        "type": "Kharif",
        "sowing_months": [6, 7],
        "harvest_months": [11, 12],
        "weather_sensitivity": "monsoon_deficit",  # Insufficient water in planting phase
        "base_price": 2183,
        "elasticity": -0.2,
    }
}

NASA_POWER_URL = "https://power.larc.nasa.gov/api/temporal/daily/point"

def fetch_nasa_weather(crop_key, start_date, end_date):
    """
    Fetches daily meteorological data from NASA POWER API.
    Parameters fetched:
    - T2M_MAX: Max Temp at 2m
    - T2M_MIN: Min Temp at 2m
    - PRECTOTCORR: Precipitation
    - ALLSKY_SFC_SW_DWN: Shortwave Solar Radiation
    - GWETROOT: Root Zone Soil Wetness (Moisture index, 0-1)
    """
    if crop_key not in CROP_METADATA:
        raise ValueError(f"Crop '{crop_key}' not supported.")
    
    metadata = CROP_METADATA[crop_key]
    
    # Check cache first
    cache_dir = os.path.join(os.path.dirname(__file__), "data")
    os.makedirs(cache_dir, exist_ok=True)
    cache_file = os.path.join(cache_dir, f"weather_{crop_key}.json")
    
    # If cached file exists, load it
    if os.path.exists(cache_file):
        try:
            with open(cache_file, "r") as f:
                data = json.load(f)
                # Verify start and end cover the requested range
                dates = sorted(list(data["properties"]["parameter"]["T2M_MAX"].keys()))
                if dates[0] <= start_date.replace("-", "") and dates[-1] >= end_date.replace("-", ""):
                    print(f"Loaded weather data for {crop_key} from cache.")
                    return data
        except Exception as e:
            print(f"Error reading cache for {crop_key}: {e}. Fetching fresh data.")
            
    # Fetch from API
    params = {
        "parameters": "T2M_MAX,T2M_MIN,PRECTOTCORR,ALLSKY_SFC_SW_DWN,GWETROOT",
        "community": "AG",
        "longitude": metadata["lon"],
        "latitude": metadata["lat"],
        "start": start_date.replace("-", ""),
        "end": end_date.replace("-", ""),
        "format": "JSON"
    }
    
    print(f"Requesting NASA POWER API for {crop_key} ({metadata['state']})...")
    try:
        response = requests.get(NASA_POWER_URL, params=params, timeout=15)
        response.raise_for_status()
        data = response.json()
        
        # Save to cache
        with open(cache_file, "w") as f:
            json.dump(data, f)
            
        return data
    except Exception as e:
        print(f"NASA POWER API Error for {crop_key}: {e}. Generating simulated weather fallback.")
        return generate_simulated_weather(crop_key, start_date, end_date)

def generate_simulated_weather(crop_key, start_date_str, end_date_str):
    """
    Fallback weather simulator that generates realistic climate variables matching
    the geographical region's seasonality.
    """
    start_dt = datetime.strptime(start_date_str, "%Y-%m-%d")
    end_dt = datetime.strptime(end_date_str, "%Y-%m-%d")
    delta = (end_dt - start_dt).days + 1
    
    dates = [start_dt + timedelta(days=i) for i in range(delta)]
    dates_str = [d.strftime("%Y%m%d") for d in dates]
    
    metadata = CROP_METADATA[crop_key]
    lat = metadata["lat"]
    
    # Initialize dictionaries
    tmax_dict = {}
    tmin_dict = {}
    precip_dict = {}
    sol_dict = {}
    soil_dict = {}
    
    np.random.seed(42 + hash(crop_key) % 1000)
    
    for i, date in enumerate(dates):
        d_str = dates_str[i]
        doy = date.timetuple().tm_yday
        year = date.year
        
        # Base annual temperature cycles (Indian Subcontinent)
        # Hottest: May-June (doy 120-170)
        # Coolest: December-January (doy 340-365, 1-30)
        t_base = 27 + 10 * np.sin(2 * np.pi * (doy - 105) / 365.0)
        t_amp = 6 + 2 * np.cos(2 * np.pi * (doy - 105) / 365.0)
        
        # Introduce regional variability
        if lat > 25: # Punjab (North India)
            # More extreme winter and summer
            t_base = 25 + 13 * np.sin(2 * np.pi * (doy - 105) / 365.0)
            t_amp = 8
            
        tmax = t_base + t_amp / 2 + np.random.normal(0, 1.5)
        tmin = t_base - t_amp / 2 + np.random.normal(0, 1.5)
        
        # Monsoon precipitation model (mainly June to September: doy 152 to 273)
        # Southwest monsoon peak in July-August
        in_monsoon = 152 <= doy <= 273
        
        # Calculate daily rain probability
        if in_monsoon:
            rain_prob = 0.55 if lat < 25 else 0.4  # West Bengal/Maharashtra have higher rain than Punjab
            rain_amt_mean = 15.0 if lat < 25 else 10.0
        else:
            rain_prob = 0.05
            rain_amt_mean = 2.0
            
            # Rabi unseasonal rain check (Western Disturbances in Jan-Feb or cyclone impacts in Oct-Nov)
            if doy < 60 or 280 <= doy <= 330:
                rain_prob = 0.12
                rain_amt_mean = 5.0
                
        # Simulate unseasonal weather shocks
        # Example: Extreme unseasonal rain in Maharashtra during onion harvest (Oct-Nov 2019, 2021)
        is_shock_year = year in [2019, 2021, 2024]
        if is_shock_year and crop_key in ["onion", "garlic"] and (280 <= doy <= 320):
            # Boost rain probability significantly
            rain_prob = 0.45
            rain_amt_mean = 20.0
            
        # Wheat heatwave shock in March (doy 60-90) in 2022
        if year == 2022 and crop_key == "wheat" and (60 <= doy <= 90):
            tmax += 5.0  # Intense heatwave
            tmin += 3.0
            
        is_raining = np.random.rand() < rain_prob
        precip = np.random.exponential(rain_amt_mean) if is_raining else 0.0
        
        # Solar radiation: lower during monsoon and winter
        sol_base = 22 if not in_monsoon else 14
        sol = sol_base - (precip * 0.1) + np.random.normal(0, 2)
        sol = max(3.0, min(32.0, sol))
        
        # Soil moisture (GWETROOT): cumulative function of rainfall and temperature
        # Simple autoregressive model for soil wetness
        if i == 0:
            soil = 0.3
        else:
            prev_soil = list(soil_dict.values())[-1]
            temp_factor = max(10, tmax) / 40.0 # higher temp = higher evapotranspiration
            moisture_loss = 0.05 * temp_factor * prev_soil
            moisture_gain = 0.01 * precip
            soil = prev_soil - moisture_loss + moisture_gain
            soil = max(0.05, min(0.95, soil))
            
        tmax_dict[d_str] = round(tmax, 2)
        tmin_dict[d_str] = round(tmin, 2)
        precip_dict[d_str] = round(precip, 2)
        sol_dict[d_str] = round(sol, 2)
        soil_dict[d_str] = round(soil, 2)
        
    mock_response = {
        "properties": {
            "parameter": {
                "T2M_MAX": tmax_dict,
                "T2M_MIN": tmin_dict,
                "PRECTOTCORR": precip_dict,
                "ALLSKY_SFC_SW_DWN": sol_dict,
                "GWETROOT": soil_dict
            }
        }
    }
    return mock_response

def fetch_weather_dataframe(crop_key, start_date, end_date):
    """
    Converts JSON weather response into a clean pandas DataFrame.
    """
    raw_data = fetch_nasa_weather(crop_key, start_date, end_date)
    params_data = raw_data["properties"]["parameter"]
    
    records = []
    dates_list = list(params_data["T2M_MAX"].keys())
    
    for d_str in dates_list:
        dt = datetime.strptime(d_str, "%Y%m%d")
        records.append({
            "date": dt,
            "tmax": params_data["T2M_MAX"][d_str],
            "tmin": params_data["T2M_MIN"][d_str],
            "precipitation": params_data["PRECTOTCORR"][d_str],
            "solar_radiation": params_data["ALLSKY_SFC_SW_DWN"][d_str],
            "soil_moisture": params_data["GWETROOT"][d_str]
        })
        
    df = pd.DataFrame(records)
    # Ensure correct sorting
    df = df.sort_values("date").reset_index(drop=True)
    return df

def generate_market_data(crop_key, start_date_str, end_date_str, weather_df):
    """
    Generates a highly-realistic weekly market dataset for the crop.
    Captures:
    - Sowing and harvest calendar (arrivals surge during harvest, causing prices to fall)
    - Weekly/monthly cycles and general price inflation (6% YoY)
    - Export demand triggers
    - Weather-related anomalies linked to the weather_df:
      * Excessive rain in harvest/storage -> low arrivals, high price spikes (Garlic/Onion)
      * Drought in growing period -> lower yields -> higher prices (Soyabean/Paddy/Sugarcane)
      * Heatwaves in grain filling phase -> lower yields -> higher prices (Wheat/Muter)
    """
    start_dt = datetime.strptime(start_date_str, "%Y-%m-%d")
    end_dt = datetime.strptime(end_date_str, "%Y-%m-%d")
    
    # Generate weekly dates
    dates = pd.date_range(start=start_dt, end=end_dt, freq="W-SUN")
    
    crop_meta = CROP_METADATA[crop_key]
    base_price = crop_meta["base_price"]
    
    records = []
    
    np.random.seed(42 + hash(crop_key) % 1000)
    
    # We will map dates to weather records to calculate weather factors
    weather_df.set_index("date", inplace=False)
    
    for dt in dates:
        year = dt.year
        month = dt.month
        doy = dt.timetuple().tm_yday
        
        # 1. Base Inflationary Trend (6% per year since 2016)
        years_since_start = (dt - start_dt).days / 365.25
        inflation_multiplier = (1.06) ** years_since_start
        inflated_base = base_price * inflation_multiplier
        
        # 2. Seasonality (Harvest vs. Sowing)
        # Harvesting period has high arrivals -> price drops
        # Off-season has low arrivals -> price increases
        is_harvest = False
        for hm in crop_meta["harvest_months"]:
            if month == hm:
                is_harvest = True
                break
                
        # Normal arrival volume seasonality
        if is_harvest:
            # Arrivals surge
            arrival_seasonality = 1.8 + 0.3 * np.sin(2 * np.pi * doy / 365.25)
            price_seasonality = 0.82 + 0.05 * np.cos(2 * np.pi * doy / 365.25)
        else:
            # Lean period
            arrival_seasonality = 0.5 + 0.2 * np.cos(2 * np.pi * doy / 365.25)
            price_seasonality = 1.15 + 0.1 * np.sin(2 * np.pi * doy / 365.25)
            
        # 3. Export Volume (with periodic external demand shocks)
        base_export = 50000 * inflation_multiplier # Tons per month (simulated as weekly portions)
        export_seasonality = 1.0 + 0.3 * np.sin(2 * np.pi * (doy - 80) / 365.25)
        
        # Export shocks (e.g. global shortage in 2020, 2023, 2025)
        export_shock = 1.0
        if year in [2020, 2023, 2025] and month in [8, 9, 10, 11]:
            export_shock = 1.6 + 0.2 * np.random.randn()
            
        export_volume = base_export * export_seasonality * export_shock * np.random.uniform(0.9, 1.1)
        
        # 4. Weather Shocks Factor
        # Look back 30 days to get weather metrics
        lookback_start = dt - timedelta(days=30)
        recent_weather = weather_df[(weather_df["date"] >= lookback_start) & (weather_df["date"] <= dt)]
        
        weather_factor_yield = 1.0 # 1.0 = normal, < 1.0 = poor yield
        weather_factor_price = 1.0 # 1.0 = normal, > 1.0 = price spike
        
        if not recent_weather.empty:
            avg_temp = recent_weather["tmax"].mean()
            total_rain = recent_weather["precipitation"].sum()
            avg_moisture = recent_weather["soil_moisture"].mean()
            
            # Rules based on sensitivity
            sensitivity = crop_meta["weather_sensitivity"]
            
            if sensitivity == "unseasonal_rain_harvest" and month in crop_meta["harvest_months"]:
                # High rain during harvest damage onion/garlic
                if total_rain > 120.0:
                    damage_ratio = min(0.5, (total_rain - 120.0) / 300.0)
                    weather_factor_yield -= damage_ratio
                    weather_factor_price += damage_ratio * 1.8 # prices jump significantly
                    
            elif sensitivity == "frost_cold_wave" and month in [12, 1, 2]:
                # Cold wave / extreme temperatures
                min_temp = recent_weather["tmin"].min()
                if min_temp < 8.0:
                    frost_factor = min(0.3, (8.0 - min_temp) / 10.0)
                    weather_factor_yield -= frost_factor
                    weather_factor_price += frost_factor * 1.2
                    
            elif sensitivity == "drought_monsoon" and month in [7, 8, 9]:
                # Low soil moisture or low rain during soyabean/paddy planting
                if avg_moisture < 0.25:
                    drought_severity = min(0.4, (0.25 - avg_moisture) / 0.2)
                    weather_factor_yield -= drought_severity
                    weather_factor_price += drought_severity * 1.5
                    
            elif sensitivity == "drought_annual":
                # Sugarcane is long term, look at 90 days
                long_lookback = dt - timedelta(days=90)
                long_weather = weather_df[(weather_df["date"] >= long_lookback) & (weather_df["date"] <= dt)]
                if not long_weather.empty:
                    long_rain = long_weather["precipitation"].sum()
                    # normal 90-day rain should be > 300mm in Kolhapur
                    if long_rain < 200:
                        deficit_ratio = min(0.3, (200 - long_rain) / 500.0)
                        weather_factor_yield -= deficit_ratio
                        weather_factor_price += deficit_ratio * 0.8
                        
            elif sensitivity == "heat_wave_harvest" and month in [3, 4]:
                # March heatwave in wheat
                if avg_temp > 33.0:
                    heat_severity = min(0.25, (avg_temp - 33.0) / 10.0)
                    weather_factor_yield -= heat_severity
                    weather_factor_price += heat_severity * 1.3
                    
            elif sensitivity == "heat_wave_early" and month in [12, 1]:
                # Early heatwave in green peas (muter)
                if avg_temp > 30.0:
                    heat_severity = min(0.3, (avg_temp - 30.0) / 8.0)
                    weather_factor_yield -= heat_severity
                    weather_factor_price += heat_severity * 1.4

        # 5. Arrivals volume calculation
        # Arrivals are driven by seasonal trends, weather shocks (low yield = low arrivals), and randomness
        arrival_volume = 12000 * arrival_seasonality * weather_factor_yield * np.random.uniform(0.85, 1.15)
        # Cap arrivals at positive value
        arrival_volume = max(500, arrival_volume)
        
        # 6. Price calculation
        # Price is determined by inflated base, seasonal cycles, arrivals shock (supply/demand),
        # weather impacts, export demands, and holiday spikes
        
        # Supply shock (elasticity check)
        expected_arrivals = 12000 * arrival_seasonality
        arrival_shock = arrival_volume / expected_arrivals
        price_supply_factor = (arrival_shock) ** crop_meta["elasticity"]
        
        # Export demand factor
        expected_export = base_export * export_seasonality
        export_shock_ratio = export_volume / expected_export
        price_export_factor = 1.0 + 0.15 * (export_shock_ratio - 1.0)
        
        # Holiday/Festival Demand Surge (September - November)
        festival_surge = 1.0
        if month in [9, 10, 11]:
            festival_surge = 1.12 + 0.05 * np.cos(2 * np.pi * doy / 365.25)
            
        final_price = inflated_base * price_seasonality * price_supply_factor * price_export_factor * weather_factor_price * festival_surge
        final_price *= np.random.uniform(0.95, 1.05) # normal daily market noise
        
        # Yield index (representing crop health / final yield multiplier)
        yield_index = 100.0 * weather_factor_yield * np.random.uniform(0.95, 1.05)
        yield_index = max(30.0, min(120.0, yield_index))
        
        records.append({
            "date": dt,
            "crop": crop_key,
            "state": crop_meta["state"],
            "district": crop_meta["district"],
            "price": round(final_price, 2),
            "arrivals": round(arrival_volume, 2),
            "exports": round(export_volume, 2),
            "yield_index": round(yield_index, 2)
        })
        
    df_market = pd.DataFrame(records)
    return df_market

if __name__ == "__main__":
    # Test generation
    start = "2016-01-01"
    end = "2026-06-30"
    print("Testing data acquisition...")
    w_df = fetch_weather_dataframe("onion", start, end)
    print("Weather data count:", len(w_df))
    m_df = generate_market_data("onion", start, end, w_df)
    print("Market data count:", len(m_df))
    print(m_df.head())
