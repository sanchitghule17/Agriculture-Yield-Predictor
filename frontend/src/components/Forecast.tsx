import React, { useState } from 'react';
import { Sparkles, Calendar, TrendingUp, TrendingDown, HelpCircle, Thermometer, Droplets } from 'lucide-react';
import { 
  ResponsiveContainer, 
  ComposedChart, 
  Line, 
  Area,
  XAxis, 
  YAxis, 
  Tooltip, 
  Legend, 
  CartesianGrid 
} from 'recharts';

interface ForecastProps {
  historicalData: any[];
  forecastData: any;
  cropMetadata: any;
  loading: boolean;
  onRefresh: (weeks: number) => void;
}

export const Forecast: React.FC<ForecastProps> = ({ 
  historicalData, 
  forecastData, 
  cropMetadata, 
  loading, 
  onRefresh 
}) => {
  const [horizon, setHorizon] = useState(24);

  const handleHorizonChange = (e: React.ChangeEvent<HTMLSelectElement>) => {
    const val = parseInt(e.target.value);
    setHorizon(val);
    onRefresh(val);
  };

  if (loading || !forecastData || !forecastData.forecast) {
    return (
      <div className="shimmer glass-card flex-center" style={{ height: '400px' }}>
        <div className="spinner"></div>
        <span style={{ marginLeft: '12px', fontWeight: 600 }}>Running ML Ensembles...</span>
      </div>
    );
  }

  const { forecast, metrics } = forecastData;

  // Prepare chart data by joining last 50 historical points and the future forecast points
  const histSlice = historicalData.slice(-50).map(d => ({
    date: d.date,
    historical: d.price,
    yield_historical: d.yield_index,
    isFuture: false
  }));

  const foreSlice = forecast.map((d: any) => ({
    date: d.date,
    forecast: d.price_pred,
    yield_forecast: d.yield_pred,
    isFuture: true
  }));

  const chartData = [...histSlice, ...foreSlice];

  const formatCurrency = (val: number) => {
    return new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR', maximumFractionDigits: 0 }).format(val);
  };

  // Find price direction
  const startPrice = forecast[0]?.price_pred || 0;
  const endPrice = forecast[forecast.length - 1]?.price_pred || 0;
  const priceTrendDiff = endPrice - startPrice;
  const priceTrendPercent = ((endPrice - startPrice) / startPrice) * 100;

  // Average predicted yield index
  const avgYieldPred = forecast.reduce((sum: number, d: any) => sum + d.yield_pred, 0) / forecast.length;

  return (
    <div>
      {/* Settings Row */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '24px', flexWrap: 'wrap', gap: '16px' }}>
        <div>
          <h3>Prediction Modeling Parameters</h3>
          <p style={{ fontSize: '13px', color: 'var(--text-secondary)' }}>Adjust forecast horizons & explore ensembled projections.</p>
        </div>
        <div className="controls-group">
          <label style={{ fontSize: '14px', fontWeight: 600, color: 'var(--text-secondary)' }}>Forecast Horizon:</label>
          <select className="custom-select" value={horizon} onChange={handleHorizonChange}>
            <option value={12}>12 Weeks (~3 Months)</option>
            <option value={24}>24 Weeks (~6 Months)</option>
            <option value={48}>48 Weeks (~12 Months)</option>
          </select>
        </div>
      </div>

      {/* Stats Summary Cards */}
      <div className="stats-grid" style={{ marginBottom: '24px' }}>
        <div className="glass-card stat-card">
          <div className="stat-label">
            <TrendingUp size={18} color="var(--color-primary)" />
            Terminal Price Forecast
          </div>
          <div className="stat-value">{formatCurrency(endPrice)}</div>
          <div className={`stat-trend ${priceTrendDiff >= 0 ? 'trend-up' : 'trend-down'}`}>
            {priceTrendDiff >= 0 ? <TrendingUp size={16} /> : <TrendingDown size={16} />}
            {priceTrendDiff >= 0 ? 'Surge' : 'Decline'} of {Math.abs(priceTrendPercent).toFixed(1)}% over horizon
          </div>
        </div>

        <div className="glass-card stat-card">
          <div className="stat-label">
            <Sparkles size={18} color="var(--color-secondary)" />
            Forecasted Yield Index
          </div>
          <div className="stat-value">{avgYieldPred.toFixed(1)}%</div>
          <div className={`stat-trend ${avgYieldPred >= 95 ? 'trend-up' : 'trend-down'}`}>
            {avgYieldPred >= 95 ? 'Normal/Optimal Yield' : 'Drought/Heatwave Stress Risk'}
          </div>
        </div>

        <div className="glass-card stat-card" style={{ gridColumn: 'span 2' }}>
          <div className="stat-label">
            <HelpCircle size={18} color="var(--info)" />
            Ensemble Blending Mechanism
          </div>
          <p style={{ fontSize: '13px', color: 'var(--text-secondary)', marginTop: '4px', lineHeight: '1.5' }}>
            <strong>Prophet Baseline Model:</strong> Learns overall market cycles, inflation, and seasonal peaks (e.g., Rabi/Kharif sowing vs harvest price slumps) from historical data.<br />
            <strong>XGBoost Model:</strong> Maps recent meteorological anomalies (soil moisture drops, unseasonal harvest rains) and export demands directly to price/yield residuals. Blended 50/50.
          </p>
        </div>
      </div>

      {/* Main Forecast Chart */}
      <div className="charts-container">
        <div className="glass-card">
          <h3 style={{ marginBottom: '20px' }}>Ensembled Price Projection (Historical + Forecast)</h3>
          <div style={{ width: '100%', height: '380px' }}>
            <ResponsiveContainer>
              <ComposedChart data={chartData}>
                <CartesianGrid strokeDasharray="3 3" stroke="var(--card-border)" />
                <XAxis dataKey="date" tick={{fill: 'var(--text-secondary)'}} />
                <YAxis tick={{fill: 'var(--text-secondary)'}} />
                <Tooltip 
                  contentStyle={{ backgroundColor: 'var(--bg-secondary)', borderColor: 'var(--card-border)', color: 'var(--text-primary)' }}
                  formatter={(value: any, name: string) => [
                    name.includes('Price') || name === 'historical' || name === 'forecast' ? formatCurrency(Number(value)) : `${Number(value).toFixed(1)}%`, 
                    name === 'historical' ? 'Historical Price' : name === 'forecast' ? 'Forecast Price (Blended)' : name
                  ]}
                />
                <Legend />
                <Line type="monotone" dataKey="historical" name="Historical Price" stroke="var(--text-tertiary)" strokeWidth={2} dot={false} />
                <Line type="monotone" dataKey="forecast" name="Forecast Price (Blended)" stroke="var(--color-primary)" strokeWidth={3} strokeDasharray="3 3" dot={false} />
              </ComposedChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Future Weather and Yield Table */}
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '24px' }}>
          {/* Yield index forecast area chart */}
          <div className="glass-card">
            <h3 style={{ marginBottom: '20px' }}>Forecasted Yield Index (Crop Health Indicator)</h3>
            <div style={{ width: '100%', height: '250px' }}>
              <ResponsiveContainer>
                <ComposedChart data={chartData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="var(--card-border)" />
                  <XAxis dataKey="date" tick={{fill: 'var(--text-secondary)'}} />
                  <YAxis domain={[30, 120]} tick={{fill: 'var(--text-secondary)'}} />
                  <Tooltip contentStyle={{ backgroundColor: 'var(--bg-secondary)', borderColor: 'var(--card-border)', color: 'var(--text-primary)' }} />
                  <Area type="monotone" dataKey="yield_historical" name="Hist Yield Index %" fill="var(--color-secondary-light)" stroke="var(--text-tertiary)" strokeWidth={1} dot={false} />
                  <Line type="monotone" dataKey="yield_forecast" name="Forecast Yield Index %" stroke="var(--success)" strokeWidth={3} dot={false} />
                </ComposedChart>
              </ResponsiveContainer>
            </div>
          </div>

          {/* Details Table */}
          <div className="glass-card">
            <h3>Forecast Schedule Details</h3>
            <div className="table-container" style={{ maxHeight: '250px', overflowY: 'auto' }}>
              <table className="custom-table">
                <thead>
                  <tr>
                    <th>Date</th>
                    <th>Price Forecast</th>
                    <th>Yield Index</th>
                    <th>Est. Max Temp</th>
                  </tr>
                </thead>
                <tbody>
                  {forecast.map((row: any, idx: number) => (
                    <tr key={idx}>
                      <td>{row.date}</td>
                      <td style={{ fontWeight: 600, color: 'var(--color-primary)' }}>{formatCurrency(row.price_pred)}</td>
                      <td>
                        <span className={`badge ${row.yield_pred >= 95 ? 'badge-success' : row.yield_pred >= 80 ? 'badge-warning' : 'badge-danger'}`}>
                          {row.yield_pred.toFixed(1)}%
                        </span>
                      </td>
                      <td>
                        <div style={{ display: 'flex', alignItems: 'center', gap: '4px' }}>
                          <Thermometer size={14} color="var(--danger)" />
                          {row.temp_max.toFixed(1)}°C
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
