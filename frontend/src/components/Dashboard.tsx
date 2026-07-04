import React from 'react';
import { 
  TrendingUp, 
  TrendingDown, 
  ShoppingBag, 
  CloudSun, 
  Anchor, 
  Activity, 
  Calendar, 
  AlertTriangle 
} from 'lucide-react';
import { 
  ResponsiveContainer, 
  AreaChart, 
  Area, 
  XAxis, 
  YAxis, 
  Tooltip, 
  CartesianGrid 
} from 'recharts';

interface DashboardProps {
  cropData: any[];
  cropMetadata: any;
  insights: any;
  loading: boolean;
}

export const Dashboard: React.FC<DashboardProps> = ({ cropData, cropMetadata, insights, loading }) => {
  if (loading || !cropData || cropData.length === 0) {
    return (
      <div className="shimmer glass-card flex-center" style={{ height: '400px' }}>
        <div className="spinner"></div>
        <span style={{ marginLeft: '12px', fontWeight: 600 }}>Loading Crop Dashboard...</span>
      </div>
    );
  }

  const latest = cropData[cropData.length - 1];
  const previous = cropData[cropData.length - 2] || latest;
  
  const priceChange = ((latest.price - previous.price) / previous.price) * 100;
  const arrivalChange = ((latest.arrivals - previous.arrivals) / previous.arrivals) * 100;
  const exportChange = ((latest.exports - previous.exports) / previous.exports) * 100;
  const yieldChange = ((latest.yield_index - previous.yield_index) / previous.yield_index) * 100;

  // Format currency
  const formatCurrency = (val: number) => {
    return new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR', maximumFractionDigits: 0 }).format(val);
  };

  // Get month names
  const getMonthNames = (months: number[]) => {
    const monthNames = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
    return months.map(m => monthNames[m - 1]).join(', ');
  };

  return (
    <div>
      {/* 4 Stats Cards */}
      <div className="stats-grid">
        {/* Price Card */}
        <div className="glass-card stat-card accent-glow">
          <div className="stat-label">
            <ShoppingBag size={18} color="var(--color-primary)" />
            Wholesale Price
          </div>
          <div className="stat-value">{formatCurrency(latest.price)}</div>
          <div style={{ fontSize: '12px', color: 'var(--text-secondary)' }}>per Quintal (100kg)</div>
          <div className={`stat-trend ${priceChange >= 0 ? 'trend-up' : 'trend-down'}`}>
            {priceChange >= 0 ? <TrendingUp size={16} /> : <TrendingDown size={16} />}
            {Math.abs(priceChange).toFixed(1)}% vs last week
          </div>
        </div>

        {/* Arrivals Card */}
        <div className="glass-card stat-card">
          <div className="stat-label">
            <Activity size={18} color="var(--color-secondary)" />
            Market Arrivals
          </div>
          <div className="stat-value">{latest.arrivals.toLocaleString(undefined, {maximumFractionDigits: 0})} t</div>
          <div style={{ fontSize: '12px', color: 'var(--text-secondary)' }}>Mandi volume this week</div>
          <div className={`stat-trend ${arrivalChange >= 0 ? 'trend-up' : 'trend-down'}`}>
            {arrivalChange >= 0 ? <TrendingUp size={16} /> : <TrendingDown size={16} />}
            {Math.abs(arrivalChange).toFixed(1)}% vs last week
          </div>
        </div>

        {/* Exports Card */}
        <div className="glass-card stat-card">
          <div className="stat-label">
            <Anchor size={18} color="var(--color-accent)" />
            Export Volume
          </div>
          <div className="stat-value">{latest.exports.toLocaleString(undefined, {maximumFractionDigits: 0})} t</div>
          <div style={{ fontSize: '12px', color: 'var(--text-secondary)' }}>Weekly outgoing trade</div>
          <div className={`stat-trend ${exportChange >= 0 ? 'trend-up' : 'trend-down'}`}>
            {exportChange >= 0 ? <TrendingUp size={16} /> : <TrendingDown size={16} />}
            {Math.abs(exportChange).toFixed(1)}% vs last week
          </div>
        </div>

        {/* Yield Index Card */}
        <div className="glass-card stat-card">
          <div className="stat-label">
            <CloudSun size={18} color="var(--success)" />
            Yield Index
          </div>
          <div className="stat-value">{latest.yield_index.toFixed(1)}%</div>
          <div style={{ fontSize: '12px', color: 'var(--text-secondary)' }}>Relative crop health</div>
          <div className={`stat-trend ${yieldChange >= 0 ? 'trend-up' : 'trend-down'}`}>
            {yieldChange >= 0 ? <TrendingUp size={16} /> : <TrendingDown size={16} />}
            {Math.abs(yieldChange).toFixed(1)}% vs last week
          </div>
        </div>
      </div>

      <div className="dashboard-grid">
        {/* Main Price & Volume Chart */}
        <div className="glass-card">
          <h3 style={{ marginBottom: '20px' }}>Market Price Trend (Historical)</h3>
          <div style={{ width: '100%', height: '350px' }}>
            <ResponsiveContainer>
              <AreaChart data={cropData.slice(-100)}>
                <defs>
                  <linearGradient id="colorPrice" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="var(--color-primary)" stopOpacity={0.3}/>
                    <stop offset="95%" stopColor="var(--color-primary)" stopOpacity={0.0}/>
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="var(--card-border)" />
                <XAxis dataKey="date" tick={{fill: 'var(--text-secondary)'}} />
                <YAxis tick={{fill: 'var(--text-secondary)'}} />
                <Tooltip 
                  contentStyle={{ backgroundColor: 'var(--bg-secondary)', borderColor: 'var(--card-border)', color: 'var(--text-primary)' }}
                  formatter={(value: any) => [formatCurrency(Number(value)), 'Price']}
                />
                <Area type="monotone" dataKey="price" stroke="var(--color-primary)" strokeWidth={2} fillOpacity={1} fill="url(#colorPrice)" />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Crop Info & Alerts Sidebar */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: '24px' }}>
          {/* Crop Metadata Card */}
          <div className="glass-card">
            <h3 style={{ marginBottom: '16px', display: 'flex', alignItems: 'center', gap: '8px' }}>
              <Calendar size={20} color="var(--color-primary)" />
              Crop Calendar
            </h3>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
              <div>
                <div style={{ fontSize: '13px', color: 'var(--text-secondary)' }}>Region & Mandi</div>
                <div style={{ fontWeight: 600 }}>{cropMetadata.district}, {cropMetadata.state}</div>
              </div>
              <div>
                <div style={{ fontSize: '13px', color: 'var(--text-secondary)' }}>Crop Type</div>
                <div style={{ fontWeight: 600 }}>{cropMetadata.type}</div>
              </div>
              <div>
                <div style={{ fontSize: '13px', color: 'var(--text-secondary)' }}>Sowing Months</div>
                <div className="badge badge-success">{getMonthNames(cropMetadata.sowing_months)}</div>
              </div>
              <div>
                <div style={{ fontSize: '13px', color: 'var(--text-secondary)' }}>Harvesting Months</div>
                <div className="badge badge-info">{getMonthNames(cropMetadata.harvest_months)}</div>
              </div>
            </div>
          </div>

          {/* Anomaly Alerts */}
          <div className="glass-card" style={{ flex: 1 }}>
            <h3 style={{ marginBottom: '16px', display: 'flex', alignItems: 'center', gap: '8px' }}>
              <AlertTriangle size={20} color="var(--color-accent)" />
              Weather Warnings
            </h3>
            
            {insights && (insights.anomalies.drought_weeks_count > 0 || insights.anomalies.heavy_rain_weeks_count > 0) ? (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '12px', maxHeight: '250px', overflowY: 'auto' }}>
                {insights.anomalies.heavy_rain_weeks_count > 0 && (
                  <div className="anomaly-item rain">
                    <div className="anomaly-icon">🌧️</div>
                    <div className="anomaly-details">
                      <div className="anomaly-title">Excessive Rainfall Shock</div>
                      <div className="anomaly-desc">{insights.anomalies.heavy_rain_weeks_count} weeks of extreme rain recorded in history. Causes harvest rot.</div>
                    </div>
                  </div>
                )}
                {insights.anomalies.drought_weeks_count > 0 && (
                  <div className="anomaly-item drought">
                    <div className="anomaly-icon">☀️</div>
                    <div className="anomaly-details">
                      <div className="anomaly-title">Severe Soil Moisture Deficit</div>
                      <div className="anomaly-desc">{insights.anomalies.drought_weeks_count} dry weeks logged. Threatens vegetative stage yield.</div>
                    </div>
                  </div>
                )}
                {insights.anomalies.heatwave_weeks_count > 0 && (
                  <div className="anomaly-item heatwave">
                    <div className="anomaly-icon">🔥</div>
                    <div className="anomaly-details">
                      <div className="anomaly-title">Abnormal Summer Heatwave</div>
                      <div className="anomaly-desc">{insights.anomalies.heatwave_weeks_count} high temp anomalies. Hinders grain filling stages.</div>
                    </div>
                  </div>
                )}
              </div>
            ) : (
              <div className="flex-center" style={{ height: '100px', color: 'var(--text-secondary)', fontSize: '14px' }}>
                No active crop stress anomalies detected in recent cycles.
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};
