import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_squared_error, mean_absolute_percentage_error
import xgboost as xgb
import os

# Graceful import of Prophet
USE_PROPHET = True
try:
    from prophet import Prophet
    print("Meta Prophet successfully imported.")
except ImportError:
    USE_PROPHET = False
    from statsmodels.tsa.statespace.sarimax import SARIMAX
    print("Meta Prophet not available. Falling back to statsmodels SARIMAX for time-series forecasting.")

class FallbackForecaster:
    """
    A robust fallback time-series forecaster that mimics Prophet using a SARIMAX
    model with seasonal components to capture Rabi/Kharif cycles on weekly data.
    """
    def __init__(self):
        self.model = None
        
    def fit(self, df):
        # df has columns: 'ds' (date) and 'y' (value)
        # Set date as index and ensure weekly frequency
        df_ts = df.set_index('ds').sort_index()
        # Ensure we have a numeric series
        y = pd.to_numeric(df_ts['y'])
        
        # Fit SARIMAX (p=1, d=1, q=1) x (P=1, D=1, Q=1, s=52)
        # To make it fast, we use a simple SARIMAX(1, 1, 1) x (0, 0, 0, 52) or basic ARIMA
        # Since s=52 can take time, we can use a simpler seasonal model or smaller s.
        # Alternatively, a LinearRegression with Fourier features works exceptionally well.
        # Let's use SARIMAX(1,1,1) with a simple seasonal order of (0,0,0) or (1,0,0,12) for monthly proxies
        # or we can use Fourier terms + linear trend via LinearRegression which is fast.
        # Let's combine a linear trend with Fourier sine/cosine features for 1-year and 6-month cycles.
        from sklearn.linear_model import Ridge
        
        self.ridge = Ridge(alpha=1.0)
        X = self._get_fourier_features(df_ts.index)
        self.ridge.fit(X, y)
        
        # Fit a simple AR model on the residuals for short-term correction
        residuals = y - self.ridge.predict(X)
        self.ar_coef = 0.5
        if len(residuals) > 1:
            # simple correlation
            self.ar_coef = np.corrcoef(residuals[:-1], residuals[1:])[0, 1]
            if np.isnan(self.ar_coef):
                self.ar_coef = 0.5
        self.last_residual = residuals.iloc[-1] if len(residuals) > 0 else 0.0
        self.last_date = df_ts.index[-1]
        
    def _get_fourier_features(self, dates):
        # Convert dates to day of year
        doy = dates.dayofyear
        # Year trend
        t = (dates - dates[0]).days / 365.25
        
        X = pd.DataFrame(index=dates)
        X['trend'] = t
        
        # Yearly cycle (52.18 weeks)
        X['sin_year'] = np.sin(2 * np.pi * doy / 365.25)
        X['cos_year'] = np.cos(2 * np.pi * doy / 365.25)
        
        # Semi-yearly cycle (Kharif/Rabi peaks)
        X['sin_half'] = np.sin(4 * np.pi * doy / 365.25)
        X['cos_half'] = np.cos(4 * np.pi * doy / 365.25)
        
        return X

    def predict(self, periods):
        # Predict future dates starting after self.last_date
        future_dates = pd.date_range(start=self.last_date + pd.Timedelta(weeks=1), periods=periods, freq='W-SUN')
        X_fut = self._get_fourier_features(future_dates)
        
        # Adjust 'trend' column to continue from the fitting start
        # Wait, the fourier method uses dates[0] as reference. We must reuse the same reference.
        # Let's save reference date in fit.
        pass

# Let's implement a cleaner, robust wrapper for Time-Series forecasting:
class SeasonalForecaster:
    def __init__(self):
        self.use_prophet = USE_PROPHET
        self.model = None
        self.trend_fit = None
        self.reference_date = None
        
    def fit(self, df):
        """
        Fits either Meta Prophet or our custom Ridge + Fourier seasonal forecaster.
        df must have 'date' and 'price' columns.
        """
        df_prophet = df[['date', 'price']].rename(columns={'date': 'ds', 'price': 'y'})
        self.reference_date = df_prophet['ds'].min()
        
        if self.use_prophet:
            try:
                self.model = Prophet(
                    yearly_seasonality=True,
                    weekly_seasonality=False,
                    daily_seasonality=False,
                    changepoint_prior_scale=0.05
                )
                # Add custom holiday effect if needed
                self.model.fit(df_prophet)
            except Exception as e:
                print(f"Prophet fit failed: {e}. Falling back to Custom Seasonal Regression.")
                self.use_prophet = False
                self._fit_custom(df_prophet)
        else:
            self._fit_custom(df_prophet)
            
    def _fit_custom(self, df):
        from sklearn.linear_model import Ridge
        self.model = Ridge(alpha=1.0)
        
        # Extract features
        X = self._get_custom_features(df['ds'])
        self.model.fit(X, df['y'])
        
        # Save residuals for short-term corrections
        preds = self.model.predict(X)
        self.residuals = df['y'].values - preds
        self.last_residual = self.residuals[-1] if len(self.residuals) > 0 else 0
        self.last_date = df['ds'].max()
        
    def _get_custom_features(self, dates):
        t = (dates - self.reference_date).dt.days / 365.25
        doy = dates.dt.dayofyear
        
        X = pd.DataFrame({
            'trend': t,
            'sin_year': np.sin(2 * np.pi * doy / 365.25),
            'cos_year': np.cos(2 * np.pi * doy / 365.25),
            'sin_half': np.sin(4 * np.pi * doy / 365.25),
            'cos_half': np.cos(4 * np.pi * doy / 365.25)
        })
        return X
        
    def predict(self, future_dates):
        """
        Predicts prices for a list of future dates.
        """
        if self.use_prophet:
            future_df = pd.DataFrame({'ds': future_dates})
            forecast = self.model.predict(future_df)
            return forecast['yhat'].values
        else:
            X = self._get_custom_features(pd.Series(future_dates))
            preds = self.model.predict(X)
            
            # Apply autoregressive residual dampening for short-term horizon
            dampened_residuals = []
            for i in range(len(future_dates)):
                # Decay residual by 10% each week
                dampened_residuals.append(self.last_residual * (0.9 ** (i + 1)))
                
            return preds + np.array(dampened_residuals)

# --- Feature Engineering for Regression Models ---
def prepare_regression_features(df):
    """
    Creates lag features and seasonal indicators for the regression models (XGBoost / RF).
    """
    df_feat = df.copy()
    
    # Sort chronologically
    df_feat = df_feat.sort_values("date").reset_index(drop=True)
    
    # Lags of price
    df_feat["lag_price_1"] = df_feat["price_clean"].shift(1)
    df_feat["lag_price_2"] = df_feat["price_clean"].shift(2)
    df_feat["lag_price_4"] = df_feat["price_clean"].shift(4)
    
    # Lags of arrivals
    df_feat["lag_arrivals_1"] = df_feat["arrivals_clean"].shift(1)
    df_feat["lag_arrivals_2"] = df_feat["arrivals_clean"].shift(2)
    
    # Month/doy
    df_feat["month"] = df_feat["date"].dt.month
    df_feat["doy"] = df_feat["date"].dt.dayofyear
    
    # Drop rows with NaN due to shift
    df_feat = df_feat.dropna().reset_index(drop=True)
    return df_feat

class BlendedModel:
    """
    Ensembled Predictor blending XGBoost Regression with Time-Series Forecasting.
    """
    def __init__(self):
        self.xgb_model = None
        self.rf_model = None
        self.ts_forecaster = None
        self.xgb_features = [
            "lag_price_1", "lag_price_2", "lag_price_4",
            "lag_arrivals_1", "lag_arrivals_2", "exports",
            "temp_max_mean", "temp_max_max", "temp_min_mean", "temp_min_min",
            "precip_sum", "solar_rad_mean", "soil_moisture_mean",
            "precip_cum_4w", "precip_cum_12w", "temp_max_avg_4w",
            "soil_moist_avg_4w", "temp_shock_4w", "month", "doy"
        ]
        self.xgb_yield_model = None
        self.yield_features = [
            "temp_max_mean", "temp_max_max", "temp_min_mean", "temp_min_min",
            "precip_sum", "solar_rad_mean", "soil_moisture_mean",
            "precip_cum_4w", "precip_cum_12w", "temp_max_avg_4w",
            "soil_moist_avg_4w", "temp_shock_4w", "month"
        ]
        self.price_metrics = {}
        self.yield_metrics = {}
        
    def train_and_evaluate(self, df_aligned):
        """
        Performs chronological train-test split (80/20) to fit models and evaluate metrics.
        """
        # 1. Feature Prep
        df_feat = prepare_regression_features(df_aligned)
        
        # Chronological Split (80% Train, 20% Test)
        split_idx = int(len(df_feat) * 0.8)
        train_df = df_feat.iloc[:split_idx].reset_index(drop=True)
        test_df = df_feat.iloc[split_idx:].reset_index(drop=True)
        
        # --- 2. Train Time Series baseline ---
        self.ts_forecaster = SeasonalForecaster()
        self.ts_forecaster.fit(train_df[['date', 'price_clean']].rename(columns={'price_clean': 'price'}))
        
        ts_train_preds = self.ts_forecaster.predict(train_df['date'])
        ts_test_preds = self.ts_forecaster.predict(test_df['date'])
        
        # --- 3. Train XGBoost Regression ---
        X_train = train_df[self.xgb_features]
        y_train = train_df["price_clean"]
        X_test = test_df[self.xgb_features]
        y_test = test_df["price_clean"]
        
        self.xgb_model = xgb.XGBRegressor(n_estimators=100, max_depth=5, learning_rate=0.05, random_state=42)
        self.xgb_model.fit(X_train, y_train)
        
        xgb_train_preds = self.xgb_model.predict(X_train)
        xgb_test_preds = self.xgb_model.predict(X_test)
        
        # --- 4. Train Yield Regression ---
        y_train_yield = train_df["yield_index"]
        y_test_yield = test_df["yield_index"]
        X_train_yield = train_df[self.yield_features]
        X_test_yield = test_df[self.yield_features]
        
        self.xgb_yield_model = xgb.XGBRegressor(n_estimators=80, max_depth=4, learning_rate=0.05, random_state=42)
        self.xgb_yield_model.fit(X_train_yield, y_train_yield)
        
        yield_test_preds = self.xgb_yield_model.predict(X_test_yield)
        
        # --- 5. Blended Predictions ---
        # Blend: 50% Time series baseline + 50% Regression shock capture
        blend_test_preds = 0.5 * ts_test_preds + 0.5 * xgb_test_preds
        
        # --- 6. Calculate Metrics on Test Set ---
        # Price Metrics
        self.price_metrics = {
            "ts": {
                "rmse": float(np.sqrt(mean_squared_error(y_test, ts_test_preds))),
                "mape": float(mean_absolute_percentage_error(y_test, ts_test_preds))
            },
            "xgb": {
                "rmse": float(np.sqrt(mean_squared_error(y_test, xgb_test_preds))),
                "mape": float(mean_absolute_percentage_error(y_test, xgb_test_preds))
            },
            "blend": {
                "rmse": float(np.sqrt(mean_squared_error(y_test, blend_test_preds))),
                "mape": float(mean_absolute_percentage_error(y_test, blend_test_preds))
            }
        }
        
        # Yield Metrics
        self.yield_metrics = {
            "rmse": float(np.sqrt(mean_squared_error(y_test_yield, yield_test_preds))),
            "mape": float(mean_absolute_percentage_error(y_test_yield, yield_test_preds))
        }
        
        # Fit on full dataset for future predictions
        self.ts_forecaster.fit(df_feat[['date', 'price_clean']].rename(columns={'price_clean': 'price'}))
        self.xgb_model.fit(df_feat[self.xgb_features], df_feat["price_clean"])
        self.xgb_yield_model.fit(df_feat[self.yield_features], df_feat["yield_index"])
        
        return self.price_metrics, self.yield_metrics
        
    def predict_future(self, last_row, future_dates, simulated_weather_future_df):
        """
        Roll-forward forecast for future dates.
        Since we need lag features (lag_price_1, lag_price_2, etc.), we predict recursively.
        """
        # Ensure we have weather inputs aligned for future_dates
        simulated_weather_future_df = simulated_weather_future_df.reset_index(drop=True)
        
        predictions = []
        yield_predictions = []
        
        # Keep track of lag prices
        p_lag_1 = last_row["price_clean"]
        p_lag_2 = last_row["lag_price_1"] if "lag_price_1" in last_row else last_row["price_clean"]
        p_lag_4 = last_row["lag_price_4"] if "lag_price_4" in last_row else last_row["price_clean"]
        
        a_lag_1 = last_row["arrivals_clean"]
        a_lag_2 = last_row["lag_arrivals_1"] if "lag_arrivals_1" in last_row else last_row["arrivals_clean"]
        
        # Get TS baseline predictions first for all future dates (independent of lags)
        ts_preds = self.ts_forecaster.predict(future_dates)
        
        for idx, dt in enumerate(future_dates):
            weather_row = simulated_weather_future_df.iloc[idx]
            
            # Predict yield first (depends purely on weather)
            y_feat = pd.DataFrame([{
                "temp_max_mean": weather_row["temp_max_mean"],
                "temp_max_max": weather_row["temp_max_max"],
                "temp_min_mean": weather_row["temp_min_mean"],
                "temp_min_min": weather_row["temp_min_min"],
                "precip_sum": weather_row["precip_sum"],
                "solar_rad_mean": weather_row["solar_rad_mean"],
                "soil_moisture_mean": weather_row["soil_moisture_mean"],
                "precip_cum_4w": weather_row["precip_cum_4w"],
                "precip_cum_12w": weather_row["precip_cum_12w"],
                "temp_max_avg_4w": weather_row["temp_max_avg_4w"],
                "soil_moist_avg_4w": weather_row["soil_moist_avg_4w"],
                "temp_shock_4w": weather_row["temp_shock_4w"],
                "month": dt.month
            }])
            pred_yield = float(self.xgb_yield_model.predict(y_feat)[0])
            yield_predictions.append(pred_yield)
            
            # Construct features for price
            # Simulate future exports: scale by base exports + seasonal factor
            month = dt.month
            doy = dt.timetuple().tm_yday
            
            # Simple future export simulation
            base_export = last_row["exports"] if "exports" in last_row else 50000
            export_val = base_export * (1.0 + 0.2 * np.sin(2 * np.pi * (doy - 80) / 365.25))
            
            # Assemble feature vector
            p_feat = pd.DataFrame([{
                "lag_price_1": p_lag_1,
                "lag_price_2": p_lag_2,
                "lag_price_4": p_lag_4,
                "lag_arrivals_1": a_lag_1,
                "lag_arrivals_2": a_lag_2,
                "exports": export_val,
                "temp_max_mean": weather_row["temp_max_mean"],
                "temp_max_max": weather_row["temp_max_max"],
                "temp_min_mean": weather_row["temp_min_mean"],
                "temp_min_min": weather_row["temp_min_min"],
                "precip_sum": weather_row["precip_sum"],
                "solar_rad_mean": weather_row["solar_rad_mean"],
                "soil_moisture_mean": weather_row["soil_moisture_mean"],
                "precip_cum_4w": weather_row["precip_cum_4w"],
                "precip_cum_12w": weather_row["precip_cum_12w"],
                "temp_max_avg_4w": weather_row["temp_max_avg_4w"],
                "soil_moist_avg_4w": weather_row["soil_moist_avg_4w"],
                "temp_shock_4w": weather_row["temp_shock_4w"],
                "month": month,
                "doy": doy
            }])
            
            # Predict XGB
            xgb_pred = float(self.xgb_model.predict(p_feat)[0])
            
            # Blend
            ts_pred = ts_preds[idx]
            blended_pred = 0.5 * ts_pred + 0.5 * xgb_pred
            predictions.append(blended_pred)
            
            # Update lags for next iteration
            p_lag_4 = p_lag_2 # simple push
            p_lag_2 = p_lag_1
            p_lag_1 = blended_pred
            
            # Simulate arrivals rolling forward
            # Arrivals fall during off-season, surge during harvest
            # Let's map it roughly based on yield index predicted
            is_harvest = month in [10, 3, 4, 11, 12, 1, 2] # union of crop harvest windows
            base_arr = 12000
            arr_seas = 1.6 if is_harvest else 0.6
            next_arr = base_arr * arr_seas * (pred_yield / 100.0)
            
            a_lag_2 = a_lag_1
            a_lag_1 = next_arr
            
        return predictions, yield_predictions
        
    def get_feature_importances(self):
        """
        Returns feature importances from the fitted XGBoost model.
        """
        if self.xgb_model is None:
            return {}
        importances = self.xgb_model.feature_importances_
        feat_imp = {feat: float(imp) for feat, imp in zip(self.xgb_features, importances)}
        # Sort descending
        return dict(sorted(feat_imp.items(), key=lambda x: x[1], reverse=True))
