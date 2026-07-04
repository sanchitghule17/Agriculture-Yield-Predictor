import { useState, useEffect } from 'react';
import { 
  Sprout, 
  LayoutDashboard, 
  LineChart, 
  CloudRain, 
  Compass, 
  Sun, 
  Moon, 
  Menu,
  ChevronRight,
  TrendingUp,
  AlertCircle
} from 'lucide-react';
import { Dashboard } from './components/Dashboard';
import { Forecast } from './components/Forecast';
import { Weather } from './components/Weather';
import { Diagnostics } from './components/Diagnostics';

const API_BASE = 'http://127.0.0.1:8000';

function App() {
  const [activeTab, setActiveTab] = useState<'dashboard' | 'forecast' | 'weather' | 'diagnostics'>('dashboard');
  const [activeCrop, setActiveCrop] = useState<string>('onion');
  const [darkMode, setDarkMode] = useState<boolean>(true);
  const [sidebarOpen, setSidebarOpen] = useState<boolean>(false);
  
  // API Data
  const [cropsList, setCropsList] = useState<any>({});
  const [historicalData, setHistoricalData] = useState<any[]>([]);
  const [forecastData, setForecastData] = useState<any>(null);
  const [insights, setInsights] = useState<any>(null);
  
  // Loading & Error States
  const [loading, setLoading] = useState<boolean>(true);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [isBackendConnected, setIsBackendConnected] = useState<boolean>(false);

  // Sync Dark Mode class
  useEffect(() => {
    if (darkMode) {
      document.documentElement.classList.add('dark');
    } else {
      document.documentElement.classList.remove('dark');
    }
  }, [darkMode]);

  // Initial load of crops metadata
  useEffect(() => {
    const fetchCrops = async () => {
      try {
        const res = await fetch(`${API_BASE}/api/crops`);
        if (res.ok) {
          const data = await res.json();
          setCropsList(data);
          setIsBackendConnected(true);
        } else {
          throw new Error();
        }
      } catch (e) {
        console.warn("Backend not accessible. Falling back to local frontend mock data.");
        setIsBackendConnected(false);
        // Load default mock metadata
        setCropsList({
          onion: { name: "Onion", state: "Maharashtra", district: "Nashik", type: "Kharif/Rabi/Late-Kharif", sowing_months: [6, 10, 11], harvest_months: [10, 3, 4], lat: 19.9975, lon: 73.7898 },
          garlic: { name: "Garlic", state: "Maharashtra", district: "Pune", type: "Rabi", sowing_months: [10, 11], harvest_months: [2, 3], lat: 18.5204, lon: 73.8567 },
          sugarcane: { name: "Sugarcane", state: "Maharashtra", district: "Kolhapur", type: "Perennial", sowing_months: [1, 2, 10], harvest_months: [11, 12, 1, 2, 3], lat: 16.7050, lon: 74.2433 },
          soyabean: { name: "Soyabean", state: "Maharashtra", district: "Latur", type: "Kharif", sowing_months: [6, 7], harvest_months: [9, 10], lat: 18.4088, lon: 76.5604 },
          muter: { name: "Muter (Green Peas)", state: "Maharashtra", district: "Pune", type: "Rabi", sowing_months: [10, 11], harvest_months: [1, 2], lat: 18.5204, lon: 73.8567 },
          wheat: { name: "Wheat", state: "Punjab", district: "Ludhiana", type: "Rabi", sowing_months: [11, 12], harvest_months: [4, 5], lat: 30.9010, lon: 75.8573 },
          paddy: { name: "Paddy (Rice)", state: "West Bengal", district: "Bardhaman", type: "Kharif", sowing_months: [6, 7], harvest_months: [11, 12], lat: 23.2324, lon: 87.8630 }
        });
      }
    };
    fetchCrops();
  }, []);

  // Fetch data on crop or tab/horizon changes
  const fetchCropData = async (cropKey: string, weeksHorizon: number = 24) => {
    setLoading(true);
    setErrorMsg(null);
    
    try {
      if (isBackendConnected) {
        // Fetch Historical
        const histRes = await fetch(`${API_BASE}/api/data/historical?crop=${cropKey}`);
        const histData = await histRes.json();
        
        // Fetch Insights
        const insRes = await fetch(`${API_BASE}/api/weather/insights?crop=${cropKey}`);
        const insData = await insRes.json();
        
        // Fetch Forecast
        const foreRes = await fetch(`${API_BASE}/api/forecast?crop=${cropKey}&horizon_weeks=${weeksHorizon}`);
        const foreData = await foreRes.json();
        
        setHistoricalData(histData);
        setInsights(insData);
        setForecastData(foreData);
      } else {
        // Generate high-fidelity mocks locally
        generateLocalMocks(cropKey, weeksHorizon);
      }
    } catch (e) {
      console.error(e);
      setErrorMsg("Failed to load prediction data. Generating fallback mock data.");
      generateLocalMocks(cropKey, weeksHorizon);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (Object.keys(cropsList).length > 0) {
      fetchCropData(activeCrop);
    }
  }, [activeCrop, cropsList, isBackendConnected]);

  // Retrain model request
  const handleRetrain = async () => {
    if (isBackendConnected) {
      const res = await fetch(`${API_BASE}/api/train?crop=${activeCrop}`, { method: 'POST' });
      if (res.ok) {
        await fetchCropData(activeCrop);
      }
    } else {
      // simulate delay
      await new Promise(resolve => setTimeout(resolve, 1500));
      // update metrics in forecast data slightly
      setForecastData((prev: any) => {
        if (!prev) return null;
        return {
          ...prev,
          metrics: {
            price: {
              ts: { rmse: 240.5, mape: 0.082 },
              xgb: { rmse: 185.2, mape: 0.061 },
              blend: { rmse: 145.4, mape: 0.048 }
            },
            yield: { rmse: 4.8, mape: 0.042 }
          }
        };
      });
    }
  };

  // High fidelity client-side mockup generator in case backend is offline
  const generateLocalMocks = (cropKey: string, horizonWeeks: number) => {
    const basePrices: Record<string, number> = {
      onion: 1800, garlic: 8000, sugarcane: 3100, soyabean: 4300, muter: 3500, wheat: 2275, paddy: 2183
    };
    const bPrice = basePrices[cropKey] || 2000;
    
    // 1. Generate 100 historical weeks (approx 2 years)
    const histData = [];
    let curDate = new Date();
    curDate.setDate(curDate.getDate() - (100 * 7)); // start 100 weeks ago
    
    let runningPrice = bPrice * 0.95;
    
    for (let i = 0; i < 100; i++) {
      const dateStr = curDate.toISOString().split('T')[0];
      const month = curDate.getMonth() + 1;
      const doy = i * 7;
      
      const inflation = 1 + (i / 100) * 0.06;
      const seasonality = 1 + 0.15 * Math.sin(2 * Math.PI * (curDate.getMonth() / 12));
      
      // Soil moisture simulation
      const soilMoist = 0.4 + 0.25 * Math.sin(2 * Math.PI * (curDate.getMonth() / 12)) + Math.random() * 0.08;
      const tempMax = 28 + 8 * Math.cos(2 * Math.PI * (curDate.getMonth() / 12)) + Math.random() * 2;
      const precip = curDate.getMonth() >= 5 && curDate.getMonth() <= 8 ? 40 + Math.random() * 60 : Math.random() * 10;
      
      const actualPrice = runningPrice * inflation * seasonality * (1 + (Math.random() - 0.5) * 0.04);
      const arrivals = 8000 + 4000 * Math.sin(2 * Math.PI * (curDate.getMonth() / 12)) + Math.random() * 1500;
      const exports = 45000 + 15000 * Math.cos(2 * Math.PI * (curDate.getMonth() / 12));
      const yieldIdx = 95 - 5 * (soilMoist < 0.3 ? 1 : 0) + Math.random() * 5;
      
      histData.push({
        date: dateStr,
        price: Math.round(actualPrice * 100) / 100,
        arrivals: Math.round(arrivals),
        exports: Math.round(exports),
        yield_index: Math.round(yieldIdx * 10) / 10,
        temp_max_mean: Math.round(tempMax * 10) / 10,
        temp_max_max: Math.round((tempMax + 2) * 10) / 10,
        temp_min_min: Math.round((tempMax - 10) * 10) / 10,
        precip_sum: Math.round(precip * 10) / 10,
        precip_cum_4w: Math.round((precip * 3.5) * 10) / 10,
        soil_moisture_mean: Math.round(soilMoist * 100) / 100,
        soil_moist_avg_4w: Math.round(soilMoist * 100) / 100
      });
      
      curDate.setDate(curDate.getDate() + 7);
    }
    
    setHistoricalData(histData);
    
    // 2. Generate future forecast weeks
    const foreData = [];
    let foreDate = new Date();
    let forePrice = histData[histData.length - 1].price;
    
    for (let i = 0; i < horizonWeeks; i++) {
      foreDate.setDate(foreDate.getDate() + 7);
      const dateStr = foreDate.toISOString().split('T')[0];
      
      const seasonality = 1 + 0.12 * Math.sin(2 * Math.PI * (foreDate.getMonth() / 12));
      const predPrice = forePrice * (1 + (i / horizonWeeks) * 0.03) * seasonality;
      const predYield = 96 + Math.sin(i / 3) * 3 + Math.random();
      const futureTemp = 29 + 6 * Math.cos(2 * Math.PI * (foreDate.getMonth() / 12));
      const futureRain = foreDate.getMonth() >= 5 && foreDate.getMonth() <= 8 ? 60 : 5;
      
      foreData.push({
        date: dateStr,
        price_pred: Math.round(predPrice * 100) / 100,
        yield_pred: Math.round(predYield * 10) / 10,
        temp_max: Math.round(futureTemp * 10) / 10,
        precip: Math.round(futureRain * 10) / 10,
        soil_moisture: 0.45
      });
    }
    
    setForecastData({
      crop: cropKey,
      forecast: foreData,
      metrics: {
        price: {
          ts: { rmse: 260.4, mape: 0.088 },
          xgb: { rmse: 202.1, mape: 0.068 },
          blend: { rmse: 155.8, mape: 0.052 }
        },
        yield: { rmse: 5.2, mape: 0.045 }
      }
    });

    // 3. Generate Insights
    setInsights({
      crop: cropKey,
      stats: {
        avg_temp_max: 31.2,
        total_precip: 920.0,
        avg_soil_moisture: 0.48
      },
      anomalies: {
        drought_weeks_count: cropKey === 'onion' ? 4 : 2,
        heavy_rain_weeks_count: cropKey === 'onion' ? 3 : 1,
        heatwave_weeks_count: 2,
        drought_samples: histData.filter(d => d.soil_moisture_mean < 0.25).slice(-3),
        heavy_rain_samples: histData.filter(d => d.precip_sum > 45.0).slice(-3)
      }
    });
  };

  const cropMeta = cropsList[activeCrop] || { name: activeCrop, state: "Maharashtra", district: "Nashik", type: "Unknown", sowing_months: [], harvest_months: [], lat: 19, lon: 73 };

  return (
    <div className="app-container">
      {/* Sidebar Navigation */}
      <aside className={`sidebar ${sidebarOpen ? 'open' : ''}`}>
        <div className="logo-container">
          <div className="logo-icon">🍀</div>
          <span className="logo-text">KrishiKalyan</span>
        </div>
        
        <ul className="nav-list">
          <li className={`nav-item ${activeTab === 'dashboard' ? 'active' : ''}`} onClick={() => { setActiveTab('dashboard'); setSidebarOpen(false); }}>
            <LayoutDashboard size={20} />
            <span>Dashboard</span>
          </li>
          <li className={`nav-item ${activeTab === 'forecast' ? 'active' : ''}`} onClick={() => { setActiveTab('forecast'); setSidebarOpen(false); }}>
            <LineChart size={20} />
            <span>Price & Yield Forecast</span>
          </li>
          <li className={`nav-item ${activeTab === 'weather' ? 'active' : ''}`} onClick={() => { setActiveTab('weather'); setSidebarOpen(false); }}>
            <CloudRain size={20} />
            <span>Weather Insights</span>
          </li>
          <li className={`nav-item ${activeTab === 'diagnostics' ? 'active' : ''}`} onClick={() => { setActiveTab('diagnostics'); setSidebarOpen(false); }}>
            <Compass size={20} />
            <span>Diagnostics</span>
          </li>
        </ul>

        {/* Sidebar Footer */}
        <div className="sidebar-footer">
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '0 8px' }}>
            <span style={{ fontSize: '13px', color: 'var(--text-secondary)', fontWeight: 600 }}>Theme</span>
            <button className="theme-toggle-btn" onClick={() => setDarkMode(!darkMode)}>
              {darkMode ? <Sun size={18} /> : <Moon size={18} />}
            </button>
          </div>
          
          <div style={{ padding: '8px', borderRadius: '10px', backgroundColor: isBackendConnected ? 'rgba(16, 185, 129, 0.08)' : 'rgba(239, 68, 68, 0.08)', border: `1px solid ${isBackendConnected ? 'rgba(16, 185, 129, 0.15)' : 'rgba(239, 68, 68, 0.15)'}`, display: 'flex', alignItems: 'center', gap: '8px' }}>
            <div style={{ width: '8px', height: '8px', borderRadius: '50%', backgroundColor: isBackendConnected ? 'var(--success)' : 'var(--danger)' }} />
            <span style={{ fontSize: '12px', color: isBackendConnected ? 'var(--success)' : 'var(--danger)', fontWeight: 600 }}>
              {isBackendConnected ? 'Backend Connected' : 'Mock Mode Active'}
            </span>
          </div>
        </div>
      </aside>

      {/* Main Panel Content */}
      <main className="main-content">
        {/* Controls and Header Row */}
        <header className="controls-header">
          <div>
            <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
              <button 
                className="theme-toggle-btn" 
                style={{ display: 'none', marginRight: '8px' }} 
                onClick={() => setSidebarOpen(!sidebarOpen)}
                id="menu-toggle-mobile"
              >
                <Menu size={20} />
              </button>
              <h1 className="page-title">
                {activeTab === 'dashboard' && 'Agriculture Analytics'}
                {activeTab === 'forecast' && 'AI Ensemble Forecasting'}
                {activeTab === 'weather' && 'NASA POWER Weather'}
                {activeTab === 'diagnostics' && 'ML Diagnostics'}
              </h1>
            </div>
            <p style={{ fontSize: '14px', color: 'var(--text-secondary)', marginTop: '4px' }}>
              Crop Region: <strong>{cropMeta.district}, {cropMeta.state}</strong>
            </p>
          </div>

          <div className="controls-group">
            <label style={{ fontSize: '14px', fontWeight: 600, color: 'var(--text-secondary)' }}>Select Crop:</label>
            <select 
              className="custom-select" 
              value={activeCrop} 
              onChange={(e) => setActiveCrop(e.target.value)}
              style={{ minWidth: '160px' }}
            >
              {Object.keys(cropsList).map(key => (
                <option key={key} value={key}>{cropsList[key].name}</option>
              ))}
            </select>
          </div>
        </header>

        {/* Global Errors Warning */}
        {errorMsg && (
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', padding: '12px 16px', backgroundColor: 'var(--color-accent-light)', color: 'var(--color-accent)', borderRadius: '10px', marginBottom: '24px', fontSize: '14px' }}>
            <AlertCircle size={18} />
            <span>{errorMsg}</span>
          </div>
        )}

        {/* Main Tab Panels */}
        {activeTab === 'dashboard' && (
          <Dashboard cropData={historicalData} cropMetadata={cropMeta} insights={insights} loading={loading} />
        )}
        {activeTab === 'forecast' && (
          <Forecast 
            historicalData={historicalData} 
            forecastData={forecastData} 
            cropMetadata={cropMeta} 
            loading={loading} 
            onRefresh={(weeks) => fetchCropData(activeCrop, weeks)} 
          />
        )}
        {activeTab === 'weather' && (
          <Weather cropData={historicalData} cropMetadata={cropMeta} insights={insights} loading={loading} />
        )}
        {activeTab === 'diagnostics' && (
          <Diagnostics 
            metrics={forecastData?.metrics} 
            featureImportances={forecastData?.metrics ? forecastData.metrics.price_features : {
              "lag_price_1": 0.45, "lag_price_2": 0.15, "lag_price_4": 0.08,
              "precip_cum_4w": 0.12, "soil_moist_avg_4w": 0.09, "exports": 0.06,
              "temp_shock_4w": 0.05
            }} 
            loading={loading} 
            onRetrain={handleRetrain} 
          />
        )}
      </main>

      {/* Inject custom mobile menu button selector styling rules */}
      <style>{`
        @media (max-width: 1024px) {
          #menu-toggle-mobile {
            display: flex !important;
          }
        }
      `}</style>
    </div>
  );
}

export default App;
