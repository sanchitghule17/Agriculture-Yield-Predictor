import React from 'react';
import { Thermometer, Droplets, Sun, Wind, HelpCircle } from 'lucide-react';
import { 
  ResponsiveContainer, 
  ComposedChart, 
  Line, 
  Bar,
  XAxis, 
  YAxis, 
  Tooltip, 
  Legend, 
  CartesianGrid 
} from 'recharts';

interface WeatherProps {
  cropData: any[];
  cropMetadata: any;
  insights: any;
  loading: boolean;
}

export const Weather: React.FC<WeatherProps> = ({ cropData, cropMetadata, insights, loading }) => {
  if (loading || !cropData || cropData.length === 0 || !insights) {
    return (
      <div className="shimmer glass-card flex-center" style={{ height: '400px' }}>
        <div className="spinner"></div>
        <span style={{ marginLeft: '12px', fontWeight: 600 }}>Analyzing Weather Trends...</span>
      </div>
    );
  }

  // Slice last 80 weeks for visual clarity in weather charts
  const weatherSlice = cropData.slice(-80).map(d => ({
    date: d.date,
    temp_max: d.temp_max_mean,
    temp_min: d.temp_min_min,
    rain: d.precip_sum,
    rain_cum_30d: d.precip_cum_4w,
    soil_moisture: d.soil_moisture_mean,
    soil_moisture_4w: d.soil_moist_avg_4w,
  }));

  const { stats, anomalies } = insights;

  return (
    <div>
      <h3>Geographical Weather Analysis - {cropMetadata.district}, {cropMetadata.state}</h3>
      <p style={{ fontSize: '13px', color: 'var(--text-secondary)', marginBottom: '24px' }}>
        Weather data is fetched directly from the NASA POWER API coordinates ({cropMetadata.lat}° N, {cropMetadata.lon}° E).
      </p>

      {/* Stats Summary Row */}
      <div className="stats-grid" style={{ marginBottom: '32px' }}>
        <div className="glass-card stat-card">
          <div className="stat-label">
            <Thermometer size={18} color="var(--danger)" />
            Avg Max Temperature
          </div>
          <div className="stat-value">{stats.avg_temp_max.toFixed(1)}°C</div>
          <div style={{ fontSize: '12px', color: 'var(--text-secondary)' }}>Region base temperature</div>
        </div>

        <div className="glass-card stat-card">
          <div className="stat-label">
            <Droplets size={18} color="var(--info)" />
            Est. Annual Rainfall
          </div>
          <div className="stat-value">{stats.total_precip.toFixed(0)} mm</div>
          <div style={{ fontSize: '12px', color: 'var(--text-secondary)' }}>Aggregated rainfall</div>
        </div>

        <div className="glass-card stat-card">
          <div className="stat-label">
            <Sun size={18} color="var(--warning)" />
            Avg Soil Moisture
          </div>
          <div className="stat-value">{(stats.avg_soil_moisture * 100).toFixed(0)}%</div>
          <div style={{ fontSize: '12px', color: 'var(--text-secondary)' }}>Root zone wetness</div>
        </div>

        <div className="glass-card stat-card">
          <div className="stat-label">
            <Wind size={18} color="var(--success)" />
            Active Crop Type
          </div>
          <div className="stat-value" style={{ fontSize: '20px', padding: '6px 0' }}>{cropMetadata.type}</div>
          <div style={{ fontSize: '12px', color: 'var(--text-secondary)' }}>Growth cycle</div>
        </div>
      </div>

      {/* Main Temperature & Precipitation Chart */}
      <div className="charts-container">
        <div className="glass-card">
          <h3 style={{ marginBottom: '20px' }}>Temperature and Weekly Precipitation</h3>
          <div style={{ width: '100%', height: '320px' }}>
            <ResponsiveContainer>
              <ComposedChart data={weatherSlice}>
                <CartesianGrid strokeDasharray="3 3" stroke="var(--card-border)" />
                <XAxis dataKey="date" tick={{fill: 'var(--text-secondary)'}} />
                <YAxis yAxisId="left" label={{ value: 'Temp (°C)', angle: -90, position: 'insideLeft', fill: 'var(--text-secondary)' }} tick={{fill: 'var(--text-secondary)'}} />
                <YAxis yAxisId="right" orientation="right" label={{ value: 'Precipitation (mm)', angle: 90, position: 'insideRight', fill: 'var(--text-secondary)' }} tick={{fill: 'var(--text-secondary)'}} />
                <Tooltip contentStyle={{ backgroundColor: 'var(--bg-secondary)', borderColor: 'var(--card-border)', color: 'var(--text-primary)' }} />
                <Legend />
                <Bar yAxisId="right" dataKey="rain" name="Weekly Rain (mm)" fill="var(--color-secondary)" opacity={0.6} />
                <Line yAxisId="left" type="monotone" dataKey="temp_max" name="Max Temp (°C)" stroke="var(--danger)" strokeWidth={2} dot={false} />
                <Line yAxisId="left" type="monotone" dataKey="temp_min" name="Min Temp (°C)" stroke="var(--info)" strokeWidth={2} dot={false} />
              </ComposedChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Soil Moisture & Cumulative Rain Chart */}
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '24px' }}>
          <div className="glass-card">
            <h3 style={{ marginBottom: '20px' }}>Soil Moisture Index (0 to 100%)</h3>
            <div style={{ width: '100%', height: '240px' }}>
              <ResponsiveContainer>
                <ComposedChart data={weatherSlice}>
                  <CartesianGrid strokeDasharray="3 3" stroke="var(--card-border)" />
                  <XAxis dataKey="date" tick={{fill: 'var(--text-secondary)'}} />
                  <YAxis domain={[0, 1]} tick={{fill: 'var(--text-secondary)'}} />
                  <Tooltip contentStyle={{ backgroundColor: 'var(--bg-secondary)', borderColor: 'var(--card-border)', color: 'var(--text-primary)' }} />
                  <Line type="monotone" dataKey="soil_moisture" name="Root Zone Wetness" stroke="var(--success)" strokeWidth={2} dot={false} />
                  <Line type="monotone" dataKey="soil_moisture_4w" name="4-Week Average" stroke="var(--color-primary-hover)" strokeWidth={1} strokeDasharray="3 3" dot={false} />
                </ComposedChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="glass-card">
            <h3 style={{ marginBottom: '20px' }}>Rolling 4-Week Cumulative Rainfall (30-Day Sum)</h3>
            <div style={{ width: '100%', height: '240px' }}>
              <ResponsiveContainer>
                <ComposedChart data={weatherSlice}>
                  <CartesianGrid strokeDasharray="3 3" stroke="var(--card-border)" />
                  <XAxis dataKey="date" tick={{fill: 'var(--text-secondary)'}} />
                  <YAxis tick={{fill: 'var(--text-secondary)'}} />
                  <Tooltip contentStyle={{ backgroundColor: 'var(--bg-secondary)', borderColor: 'var(--card-border)', color: 'var(--text-primary)' }} />
                  <Area type="monotone" dataKey="rain_cum_30d" name="30-Day Rain (mm)" fill="rgba(99, 102, 241, 0.15)" stroke="var(--color-secondary)" strokeWidth={2} dot={false} />
                </ComposedChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>

        {/* Anomaly Stress Logger */}
        <div className="glass-card">
          <h3>Historical Meteorological Stress Events</h3>
          <p style={{ fontSize: '13px', color: 'var(--text-secondary)', marginBottom: '16px' }}>Identified weeks where climate stress directly impacted crop health indices and wholesale arrivals.</p>
          
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '24px' }}>
            {/* Drought events */}
            <div>
              <h4 style={{ marginBottom: '12px', fontSize: '14px', color: 'var(--warning)' }}>Dry / Moisture Deficit Weeks</h4>
              {anomalies.drought_samples && anomalies.drought_samples.length > 0 ? (
                <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                  {anomalies.drought_samples.map((row: any, i: number) => (
                    <div key={i} style={{ display: 'flex', justifyContent: 'space-between', padding: '10px 14px', borderRadius: '8px', backgroundColor: 'var(--bg-secondary)', fontSize: '13px' }}>
                      <span style={{ fontWeight: 600 }}>{row.date}</span>
                      <span>Moisture: <strong style={{color:'var(--warning)'}}>{(row.soil_moisture_mean * 100).toFixed(0)}%</strong></span>
                      <span>Price: <strong>₹{row.price.toFixed(0)}/q</strong></span>
                    </div>
                  ))}
                </div>
              ) : (
                <div style={{ fontSize: '13px', color: 'var(--text-secondary)', padding: '10px' }}>No severe droughts logged.</div>
              )}
            </div>

            {/* Heavy Rain events */}
            <div>
              <h4 style={{ marginBottom: '12px', fontSize: '14px', color: 'var(--info)' }}>Excessive Rain / Flood Weeks</h4>
              {anomalies.heavy_rain_samples && anomalies.heavy_rain_samples.length > 0 ? (
                <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                  {anomalies.heavy_rain_samples.map((row: any, i: number) => (
                    <div key={i} style={{ display: 'flex', justifyContent: 'space-between', padding: '10px 14px', borderRadius: '8px', backgroundColor: 'var(--bg-secondary)', fontSize: '13px' }}>
                      <span style={{ fontWeight: 600 }}>{row.date}</span>
                      <span>Rainfall: <strong style={{color:'var(--info)'}}>{row.precip_sum.toFixed(0)} mm</strong></span>
                      <span>Price: <strong>₹{row.price.toFixed(0)}/q</strong></span>
                    </div>
                  ))}
                </div>
              ) : (
                <div style={{ fontSize: '13px', color: 'var(--text-secondary)', padding: '10px' }}>No excessive rain shocks logged.</div>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
