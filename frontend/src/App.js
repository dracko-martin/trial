

import React, { useState, useEffect, useContext, createContext, useRef, useCallback } from "react";
import L from "leaflet";
import "leaflet/dist/leaflet.css";
import markerIcon2x from "leaflet/dist/images/marker-icon-2x.png";
import markerIcon from "leaflet/dist/images/marker-icon.png";
import markerShadow from "leaflet/dist/images/marker-shadow.png";
import {
  BrowserRouter as Router,
  Routes,
  Route,
  NavLink,
  useNavigate,
  Navigate,
} from "react-router-dom";
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
  ScatterChart,
  Scatter,
} from "recharts";

delete L.Icon.Default.prototype._getIconUrl;
L.Icon.Default.mergeOptions({
  iconRetinaUrl: markerIcon2x,
  iconUrl: markerIcon,
  shadowUrl: markerShadow,
});

/* ===========================
   Contexts
   =========================== */
const ThemeContext = createContext(null);
const AuthContext = createContext(null);

const ThemeProvider = ({ children }) => {
  const [theme, setTheme] = useState(() => localStorage.getItem("theme") || "light");
  useEffect(() => {
    const root = document.documentElement;
    root.classList.toggle("dark", theme === "dark");
    localStorage.setItem("theme", theme);
  }, [theme]);
  const toggleTheme = () => setTheme((p) => (p === "light" ? "dark" : "light"));
  return <ThemeContext.Provider value={{ theme, toggleTheme }}>{children}</ThemeContext.Provider>;
};
const useTheme = () => useContext(ThemeContext);

const AuthProvider = ({ children }) => {
  const [token, setToken] = useState(() => localStorage.getItem("accessToken") || null);
  const [user, setUser] = useState(null);
  const logout = useCallback(() => {
    setUser(null); setToken(null); localStorage.removeItem("accessToken");
  }, []);

  useEffect(() => {
    if (!token) return;
    const fetchProfile = async () => {
      try {
        const res = await fetch("http://127.0.0.1:8000/api/users/profile/", {
          headers: { Authorization: `Bearer ${token}` },
        });
        if (res.ok) setUser(await res.json());
        else logout();
      } catch { logout(); }
    };
    fetchProfile();
  }, [token, logout]);

  const login = async (username, password) => {
    try {
      const res = await fetch("http://127.0.0.1:8000/api/token/", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ username, password }),
      });
      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        return { success: false, message: err.detail || "Login failed" };
      }
      const data = await res.json();
      localStorage.setItem("accessToken", data.access);
      setToken(data.access);
      return { success: true };
    } catch {
      return { success: false, message: "Network error" };
    }
  };

  const register = async (payload) => {
    try {
      const res = await fetch("http://127.0.0.1:8000/api/users/register/", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      return res.ok ? { success: true } : { success: false, message: "Register failed" };
    } catch { return { success: false, message: "Network error" }; }
  };

  return <AuthContext.Provider value={{ token, user, login, logout, register }}>{children}</AuthContext.Provider>;
};
const useAuth = () => useContext(AuthContext);

/* ===========================
   UI Components
   =========================== */
const SidebarTab = ({ to, icon, text }) => (
  <NavLink
    to={to}
    end
    className={({ isActive }) =>
      `flex flex-col items-center justify-center w-16 h-16 rounded-lg transition ${
        isActive
          ? "bg-black text-white dark:bg-white dark:text-black"
          : "text-gray-600 hover:bg-gray-200 dark:text-gray-300 dark:hover:bg-gray-800"
      }`
    }
    title={text}
  >
    <div>{icon}</div>
    <div className="text-xs mt-1">{text}</div>
  </NavLink>
);

const Sidebar = () => {
  const { user } = useAuth();
  return (
    <aside className="w-20 bg-white dark:bg-black text-black dark:text-white p-3 flex flex-col items-center space-y-4 border-r border-gray-200 dark:border-gray-800">
      <div className="p-2 rounded-lg bg-black text-white dark:bg-white dark:text-black">🐟</div>
      <nav className="flex flex-col space-y-2">
        <SidebarTab to="/" icon="📊" text="Dashboard" />
        {user?.role === "scientist" && <SidebarTab to="/upload" icon="⏫" text="Upload" />}
        <SidebarTab to="/analysis" icon="📈" text="Analysis" />
        <SidebarTab to="/about" icon="ℹ️" text="About" />
        <SidebarTab to="/credits" icon="🏅" text="Credits" />
      </nav>
    </aside>
  );
};

const Header = () => {
  const { user, logout } = useAuth();
  const { theme, toggleTheme } = useTheme();
  return (
    <header className="bg-white dark:bg-black text-black dark:text-white border-b border-gray-200 dark:border-gray-800 flex items-center justify-between px-6 py-3">
      <h1 className="text-xl font-bold">Ocean Analytics</h1>
      <div className="flex items-center gap-4">
        <button onClick={toggleTheme} className="p-2 rounded hover:bg-gray-200 dark:hover:bg-gray-800">
          {theme === "dark" ? "🌞" : "🌙"}
        </button>
        {user ? (
          <div className="flex items-center gap-3">
            <span>Welcome, <strong>{user.username}</strong></span>
            <button onClick={logout} className="px-3 py-1 bg-black text-white rounded hover:bg-gray-800 dark:bg-white dark:text-black dark:hover:bg-gray-200">
              Logout
            </button>
          </div>
        ) : (
          <div className="flex items-center gap-2">
            <NavLink to="/login" className="px-3 py-1 hover:underline">Login</NavLink>
            <NavLink to="/register" className="px-3 py-1 bg-black text-white rounded hover:bg-gray-800 dark:bg-white dark:text-black dark:hover:bg-gray-200">Register</NavLink>
          </div>
        )}
      </div>
    </header>
  );
};

/* ===========================
   MapView (Leaflet) - reliable with click debug
   =========================== */
   

const MapView = ({ locations = [], onMapClick, height = "60vh" }) => {
  const mapRef = useRef(null);
  const mapInstance = useRef(null);
  const layerGroup = useRef(null);

  useEffect(() => {
    if (mapRef.current && !mapInstance.current) {
      console.log("Initializing Leaflet map…");
      mapInstance.current = L.map(mapRef.current).setView([15, 65], 4);

      L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
        attribution: "&copy; OpenStreetMap contributors",
      }).addTo(mapInstance.current);

      layerGroup.current = L.layerGroup().addTo(mapInstance.current);

      console.log("Attaching click handler…");
      mapInstance.current.on("click", (e) => {
        console.log("CLICKED:", e.latlng);
        if (onMapClick) onMapClick(e.latlng);
      });
    }
  }, [onMapClick]);

  useEffect(() => {
    if (!mapInstance.current || !layerGroup.current) return;

    layerGroup.current.clearLayers();
    if (locations.length > 0) {
      const markers = locations.map((loc) => {
        const lat = parseFloat(loc.latitude || loc.lat);
        const lon = parseFloat(loc.longitude || loc.lon);
        const marker = L.marker([lat, lon]);
        const popupHtml = `
  <div>
    <b>Species:</b> ${loc.species_name || loc.species || "Unknown"}<br/>
    <b>Catch Score:</b> ${loc.catch_score !== undefined ? loc.catch_score : "N/A"}<br/>
    <b>Cluster:</b> ${loc.cluster_id !== undefined ? loc.cluster_id : "N/A"}
  </div>
`;
marker.bindPopup(popupHtml);

        return marker;
      });

      const group = L.featureGroup(markers);
      group.addTo(layerGroup.current);
      try {
        mapInstance.current.fitBounds(group.getBounds().pad(0.1));
      } catch {}
    } else {
      mapInstance.current.setView([15, 65], 4);
    }
  }, [locations]);

  return (
    <div
      ref={mapRef}
      style={{ width: "100%", height }}
      className="rounded-lg shadow-md"
    />
  );
};

  
  

/* ===========================
   DASHBOARD PAGE
   =========================== */
   const DashboardPage = () => {
    const [speciesList, setSpeciesList] = useState([]);
    const [selectedSpecies, setSelectedSpecies] = useState("");
    const [speciesPoints, setSpeciesPoints] = useState([]);
    const [stats, setStats] = useState({ totalSpecies: 0, hotspots: 0, avgWQI: 0 });
  
    // Variable comparison chart states
    const [xVar, setXVar] = useState("sst");
    const [yVar, setYVar] = useState("salinity");
    const [varData, setVarData] = useState([]);
  
    const varOptions = [
      { key: "sst", label: "SST" },
      { key: "salinity", label: "Salinity" },
      { key: "chlorophyll", label: "Chlorophyll" },
      { key: "oxygen", label: "Oxygen Dissolved" },
      { key: "current_east", label: "Eastward Current" },
      { key: "current_north", label: "Northward Current" },
      { key: "event_date", label: "Time" },
    ];
  
    useEffect(() => {
      // load species names
      fetch("http://127.0.0.1:8000/api/datahub/species-names/")
        .then((res) => (res.ok ? res.json() : []))
        .then((data) => setSpeciesList(data))
        .catch(() => setSpeciesList([]));
  
      // demo stats (replace with backend metrics if available)
      setStats({ totalSpecies: 120, hotspots: 12, avgWQI: 68 });
    }, []);
  
    useEffect(() => {
      if (!selectedSpecies) {
        setSpeciesPoints([]);
        return;
      }
      fetch(
        `http://127.0.0.1:8000/api/datahub/species-points/?species=${encodeURIComponent(
          selectedSpecies
        )}`
      )
        .then((res) => (res.ok ? res.json() : []))
        .then((data) => setSpeciesPoints(data))
        .catch(() => setSpeciesPoints([]));
    }, [selectedSpecies]);
  
    // Fetch data whenever variables change
    useEffect(() => {
      const fetchVars = async () => {
        try {
          const res = await fetch(
            `http://127.0.0.1:8000/api/datahub/variables/?x=${xVar}&y=${yVar}`
          );
          if (res.ok) {
            const data = await res.json();
            setVarData(data);
          }
        } catch (err) {
          console.error("Error fetching variable data:", err);
        }
      };
      fetchVars();
    }, [xVar, yVar]);
  
    return (
      <div className="p-8 space-y-6">
        <h1 className="text-3xl font-bold">Dashboard</h1>
  
        {/* Stat Cards */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          <div className="p-4 rounded-xl bg-blue-50 dark:bg-blue-900/30 shadow">
            <p className="text-sm text-gray-500">Total Species</p>
            <p className="text-2xl font-bold text-blue-600 dark:text-blue-300">
              {stats.totalSpecies}
            </p>
          </div>
          <div className="p-4 rounded-xl bg-green-50 dark:bg-green-900/30 shadow">
            <p className="text-sm text-gray-500">Hotspots</p>
            <p className="text-2xl font-bold text-green-600 dark:text-green-300">
              {stats.hotspots}
            </p>
          </div>
          <div className="p-4 rounded-xl bg-yellow-50 dark:bg-yellow-900/30 shadow">
            <p className="text-sm text-gray-500">Average WQI</p>
            <p className="text-2xl font-bold text-yellow-600 dark:text-yellow-300">
              {stats.avgWQI}
            </p>
          </div>
        </div>
  
        {/* Species Map */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Species Selector */}
          <div className="lg:col-span-1 p-4 rounded border border-gray-200 dark:border-gray-800 bg-white dark:bg-gray-900 shadow">
            <label className="block mb-2 text-sm font-medium text-gray-700 dark:text-gray-300">
              Show species on map
            </label>
            <select
              className="w-full p-2 border rounded bg-white text-black dark:bg-gray-700 dark:text-white"
              value={selectedSpecies}
              onChange={(e) => setSelectedSpecies(e.target.value)}
            >
              <option value="">-- Select species --</option>
              {speciesList.map((s) => (
                <option key={s} value={s}>
                  {s}
                </option>
              ))}
            </select>
            <p className="mt-2 text-sm text-gray-600 dark:text-gray-400">
              Select a species to see occurrence points on the map.
            </p>
          </div>
  
          {/* Map */}
          <div className="lg:col-span-2 p-2 rounded border border-gray-200 dark:border-gray-800 bg-white dark:bg-gray-900 shadow">
            <div style={{ height: "60vh" }}>
              <MapView
                locations={speciesPoints.map((p) => ({
                  latitude: p.lat,
                  longitude: p.lon,
                  species_name: p.species_name,
                }))}
              />
            </div>
          </div>
        </div>
  
        {/* Variable Comparison Chart */}
        <div className="p-4 rounded border border-gray-200 dark:border-gray-800 bg-white dark:bg-gray-900 shadow">
          <h3 className="text-lg font-semibold mb-4">Variable Comparison</h3>
  
          {/* X-axis chips */}
          <div className="flex flex-wrap gap-2 mb-4">
            {varOptions.map((v) => (
              <button
                key={v.key}
                onClick={() => setXVar(v.key)}
                className={`px-3 py-1 rounded-full border text-sm ${
                  xVar === v.key
                    ? "bg-blue-600 text-white border-blue-600"
                    : "bg-gray-100 text-gray-700 dark:bg-gray-800 dark:text-gray-300 border-gray-300 dark:border-gray-700"
                }`}
              >
                X: {v.label}
              </button>
            ))}
          </div>
  
          {/* Y-axis chips */}
          <div className="flex flex-wrap gap-2 mb-6">
            {varOptions.map((v) => (
              <button
                key={v.key}
                onClick={() => setYVar(v.key)}
                className={`px-3 py-1 rounded-full border text-sm ${
                  yVar === v.key
                    ? "bg-green-600 text-white border-green-600"
                    : "bg-gray-100 text-gray-700 dark:bg-gray-800 dark:text-gray-300 border-gray-300 dark:border-gray-700"
                }`}
              >
                Y: {v.label}
              </button>
            ))}
          </div>
  
          {/* Chart */}
          {varData.length > 0 ? (
            xVar === "event_date" || yVar === "event_date" ? (
              // Time series chart
              <ResponsiveContainer width="100%" height={400}>
                <LineChart data={varData}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="date" />
                  <YAxis />
                  <Tooltip />
                  <Legend />
                  <Line
                    type="monotone"
                    dataKey={xVar === "event_date" ? yVar : xVar}
                    stroke="#1d4ed8"
                  />
                </LineChart>
              </ResponsiveContainer>
            ) : (
              // Scatter chart
              <ResponsiveContainer width="100%" height={400}>
                <ScatterChart>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey={xVar} name={xVar} />
                  <YAxis dataKey={yVar} name={yVar} />
                  <Tooltip cursor={{ strokeDasharray: "3 3" }} />
                  <Scatter data={varData} fill="#1d4ed8" />
                </ScatterChart>
              </ResponsiveContainer>
            )
          ) : (
            <p className="text-gray-500">No data available.</p>
          )}
        </div>
      </div>
    );
  };
  
  
  

/* ===========================
   UPLOAD PAGE (Drag & Drop + Detailed Response)
   =========================== */
   const UploadPage = () => {
    const [message, setMessage] = useState("");
    const [file, setFile] = useState(null);
    const [msg, setMsg] = useState('');
    const [dragActive, setDragActive] = useState(false);
    const [loading, setLoading] = useState(false);
  
    const onFileChange = (e) => {
      setFile(e.target.files[0]);
      setMsg('');
    };
  
    const onDragOver = (e) => {
      e.preventDefault();
      e.stopPropagation();
      setDragActive(true);
    };
  
    const onDragLeave = (e) => {
      e.preventDefault();
      e.stopPropagation();
      setDragActive(false);
    };
  
    const onDrop = (e) => {
      e.preventDefault();
      e.stopPropagation();
      setDragActive(false);
  
      if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
        setFile(e.dataTransfer.files[0]);
        setMsg('');
        e.dataTransfer.clearData();
      }
    };
  
    const upload = async () => {
      if (!file) {
        setMsg("Please select a file first");
        return;
      }
      setLoading(true);
      const fd = new FormData();
      fd.append("file", file);
  
      const token = localStorage.getItem("accessToken");
      const res = await fetch("http://127.0.0.1:8000/api/uploads/upload/", {
        method: "POST",
        headers: { "Authorization": `Bearer ${token}` },
        body: fd
      });
  
      setLoading(false);
      const data = await res.json().catch(() => ({}));
      if (res.ok) {
        

        setMsg(
          `✅ Upload successful\n` +
          `Inserted: ${data.inserted || 0} rows\n` +
          `Updated: ${data.updated || 0} rows\n` +
          `Skipped: ${data.skipped || 0} rows\n` +
          `Table created: ${data.table_created ? "Yes" : "No"}`
        );
      } else {
        const err = await res.json().catch(() => ({}));
        setMessage(`❌ Upload failed: ${data.error || res.status}`);
      }
    };
  
    return (
      <div className="p-8 max-w-xl mx-auto">
        <h1 className="text-3xl font-bold mb-6">Upload CSV</h1>
  
        <div
          onDragOver={onDragOver}
          onDragLeave={onDragLeave}
          onDrop={onDrop}
          className={`border-2 border-dashed rounded-lg p-10 text-center cursor-pointer transition
             ${dragActive 
    ? "border-blue-500 bg-blue-50 dark:border-blue-400 dark:bg-gray-700" 
    : "border-gray-400 bg-gray-100 dark:border-gray-600 dark:bg-gray-800"
  } text-gray-700 dark:text-gray-200`}
        >
          {file ? (
            <p className="font-semibold">📂 {file.name}</p>
          ) : (
            <p className="text-gray-600">Drag & drop a CSV file here, or click to browse</p>
          )}
          <input
            type="file"
            accept=".csv"
            onChange={onFileChange}
            className="hidden"
            id="fileInput"
          />
          <label
            htmlFor="fileInput"
            className="block mt-4 px-4 py-2 bg-black text-white dark:bg-white dark:text-black rounded cursor-pointer hover:bg-gray-800 dark:hover:bg-gray-200"

          >
            Choose File
          </label>
        </div>
  
        <button
          onClick={upload}
          className="mt-6 px-6 py-2 bg-green-600 text-white rounded hover:bg-green-700"
          disabled={loading}
        >
          {loading ? "Uploading..." : "Upload"}
        </button>
  
        {msg && (
  <pre className="mt-4 p-3 rounded whitespace-pre-wrap
    bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-200">
    {msg}
  </pre>
)}
{message && (
  <div className="mt-4 p-3 rounded
    bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-200">
    {message}
  </div>
)}
      </div>
    );
  };
  

/* ===========================
   ANALYSIS PAGE
   =========================== */
   const AnalysisPage = () => {
    const [speciesList, setSpeciesList] = useState([]);
    const [selectedSpecies, setSelectedSpecies] = useState("");
    const [month, setMonth] = useState("2022-01");
    const [hotspots, setHotspots] = useState([]);
    const [locationResult, setLocationResult] = useState(null);
    const [loadingLocation, setLoadingLocation] = useState(false);
    const [loadingHotspots, setLoadingHotspots] = useState(false);
  
    // Load species list
    useEffect(() => {
      fetch("http://127.0.0.1:8000/api/datahub/species-names/")
        .then((res) => res.json())
        .then(setSpeciesList)
        .catch((err) => console.error("Failed to load species list:", err));
    }, []);
  
    // Run hotspot analysis
    const runHotspotAnalysis = async () => {
      if (!selectedSpecies || !month) {
        alert("Select a species and month first!");
        return;
      }
      setLoadingHotspots(true);
      try {
        const res = await fetch(
          `http://127.0.0.1:8000/api/hotspots/?species=${selectedSpecies}&month=${month}&bbox=8,50,22,60&res=0.1`
        );
        if (res.ok) {
          const data = await res.json();
          setHotspots(
            data.features.map((f) => ({
              lat: f.geometry.coordinates[1],
              lon: f.geometry.coordinates[0],
              species_name: selectedSpecies,
              score: f.properties?.score,
            }))
          );
        } else {
          console.error("Hotspot fetch failed:", res.status);
        }
      } catch (err) {
        console.error("Hotspot error:", err);
      } finally {
        setLoadingHotspots(false);
      }
    };
  
    // Handle map click → fetch prediction + environmental data
    const onMapClick = async (latlng) => {
      setLoadingLocation(true);
      setLocationResult(null);
  
      try {
        // 1. Prediction API
        const res = await fetch("http://127.0.0.1:8000/api/predict/point/", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            month,
            latitude: latlng.lat,
            longitude: latlng.lng,
            species: selectedSpecies,
          }),
        });
  
        let result = {};
        if (res.ok) {
          result = await res.json();
        } else {
          const err = await res.json().catch(() => ({}));
          result = { error: err.detail || "No data found" };
        }
  
        // 2. Environmental API
        const resEnv = await fetch(
          `http://127.0.0.1:8000/api/analysis/location/?lat=${latlng.lat}&lon=${latlng.lng}`
        );
        const envData = resEnv.ok ? await resEnv.json() : {};
  
        // ✅ Flatten into one object
        setLocationResult({ ...result, ...envData });
      } catch (err) {
        console.error("Error in analysis:", err);
        setLocationResult({ error: "Network error" });
      } finally {
        setLoadingLocation(false);
      }
    };
  
    return (
      <div className="p-6">
        <h1 className="text-2xl font-bold mb-4">Analysis</h1>
  
        {/* Controls */}
        <div className="flex flex-wrap gap-4 mb-4">
          <select
            value={selectedSpecies}
            onChange={(e) => setSelectedSpecies(e.target.value)}
            className="border p-2 rounded bg-white text-black dark:bg-gray-700 dark:text-white"
          >
            <option value="">Select species</option>
            {speciesList.map((sp, i) => (
              <option key={i} value={sp}>
                {sp}
              </option>
            ))}
          </select>
  
          <input
            type="month"
            value={month}
            onChange={(e) => setMonth(e.target.value)}
            className="border p-2 rounded bg-white text-black dark:bg-gray-700 dark:text-white"
          />
  
          <button
            onClick={runHotspotAnalysis}
            disabled={loadingHotspots}
            className="px-4 py-2 rounded bg-black text-white hover:bg-gray-800 dark:bg-white dark:text-black dark:hover:bg-gray-200"
          >
            {loadingHotspots ? "Running…" : "Run Hotspot Analysis"}
          </button>
        </div>
  
        {/* Map */}
        <MapView locations={hotspots} onMapClick={onMapClick} />
  
        {/* Results */}
        {loadingLocation && (
          <p className="mt-4 text-blue-600 dark:text-blue-400">
            Analyzing selected point…
          </p>
        )}
  
        {locationResult && (
          <div className="mt-4 p-4 rounded-lg border border-gray-200 dark:border-gray-800 bg-white text-black dark:bg-gray-900 dark:text-white">
            {locationResult.error ? (
              <p className="text-red-600 dark:text-red-400">{locationResult.error}</p>
            ) : (
              <>
                <h3 className="text-lg font-bold mb-2">Analysis Result</h3>
  
                {/* WQI */}
                {locationResult.wqi?.score !== undefined ? (
                  <p>
                    🌊 <strong>Water Quality Index:</strong>{" "}
                    {locationResult.wqi.score.toFixed(2)} (
                    {locationResult.wqi.category})
                  </p>
                ) : (
                  <p>
                    🌊 <strong>Water Quality Category:</strong>{" "}
                    {locationResult.wqi?.category || "N/A"}
                  </p>
                )}
  
                {/* Anomaly */}
                <p>
                  ⚠️ <strong>Anomaly Detected:</strong>{" "}
                  {locationResult.anomaly?.is_outlier ? "Yes 🚨" : "No ✅"}
                  {locationResult.anomaly?.score !== undefined &&
                    ` (score: ${locationResult.anomaly.score.toFixed(3)})`}
                </p>
  
                {/* Catch prediction */}
                {locationResult.catch_pred !== null &&
                  locationResult.catch_pred !== undefined && (
                    <p>
                      🎣 <strong>Catch Prediction:</strong>{" "}
                      {locationResult.catch_pred.toFixed(2)}
                    </p>
                  )}
  
                {/* Environmental data */}
                <div className="mt-4">
                  <h4 className="font-semibold mb-2">Environmental Data</h4>
                  <p>
                    📍 <strong>Lat:</strong> {locationResult.latitude},{" "}
                    <strong>Lon:</strong> {locationResult.longitude}
                  </p>
                  <p>
                    🌊 <strong>SST:</strong>{" "}
                    {locationResult.avg_sst?.toFixed(2) || "N/A"}
                  </p>
                  <p>
                    🧂 <strong>Salinity:</strong>{" "}
                    {locationResult.avg_salinity?.toFixed(2) || "N/A"}
                  </p>
                  <p>
                    🌱 <strong>Chlorophyll:</strong>{" "}
                    {locationResult.avg_chlorophyll?.toFixed(2) || "N/A"}
                  </p>
                  <p>
                    💨 <strong>Oxygen:</strong>{" "}
                    {locationResult.avg_oxygen?.toFixed(2) || "N/A"}
                  </p>
                  <p>
                    ➡️ <strong>East Current:</strong>{" "}
                    {locationResult.avg_current_east?.toFixed(2) || "N/A"}
                  </p>
                  <p>
                    ⬆️ <strong>North Current:</strong>{" "}
                    {locationResult.avg_current_north?.toFixed(2) || "N/A"}
                  </p>
                </div>
              </>
            )}
          </div>
        )}
      </div>
    );
  };
  
  
  
  
  

/* ===========================
   LOGIN PAGE
   =========================== */
   const LoginPage = () => {
    const { login } = useAuth();
    const navigate = useNavigate();
    const [username, setUsername] = useState('');
    const [password, setPassword] = useState('');
    const [err, setErr] = useState(null);
  
    const doLogin = async () => {
      setErr(null);
      const r = await login(username, password);
      if (r.success) navigate('/');
      else setErr(r.message || 'Login failed');
    };
  
    return (
      <div className="p-8 max-w-md mx-auto">
        <h1 className="text-2xl font-bold">Login</h1>
        {err && (
          <div className="mt-2 text-red-600 dark:text-red-400">
            {err}
          </div>
        )}
        <input
          className="w-full p-2 mt-3 border rounded bg-white text-black dark:bg-gray-700 dark:text-white"
          placeholder="username"
          value={username}
          onChange={e => setUsername(e.target.value)}
        />
        <input
          type="password"
          className="w-full p-2 mt-3 border rounded bg-white text-black dark:bg-gray-700 dark:text-white"
          placeholder="password"
          value={password}
          onChange={e => setPassword(e.target.value)}
        />
        <button
          onClick={doLogin}
          className="mt-4 px-4 py-2 rounded bg-black text-white hover:bg-gray-800 dark:bg-white dark:text-black dark:hover:bg-gray-200 w-full"
        >
          Login
        </button>
      </div>
    );
  };
  

/* ===========================
   REGISTER PAGE
   =========================== */
   const RegisterPage = () => {
    const [username, setUsername] = useState("");
    const [email, setEmail] = useState("");
    const [password, setPassword] = useState("");
    const [confirmPassword, setConfirmPassword] = useState("");
    const [role, setRole] = useState("student");
    const [message, setMessage] = useState("");
  
    const register = async () => {
      setMessage("");
      if (password !== confirmPassword) {
        setMessage("❌ Passwords do not match");
        return;
      }
  
      try {
        const res = await fetch("http://127.0.0.1:8000/api/users/register/", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            username,
            email,
            password,
            confirm_password: confirmPassword,
            role,
          }),
        });
  
        if (res.ok) {
          const data = await res.json();
          setMessage(`✅ Account created for ${data.username} (${data.role})`);
        } else {
          const err = await res.json().catch(() => ({}));
          setMessage(`❌ Failed: ${err.detail || res.status}`);
        }
      } catch (e) {
        console.error(e);
        setMessage("❌ Network error");
      }
    };
  
    return (
      <div className="max-w-md mx-auto p-8 bg-white dark:bg-gray-900 rounded-lg shadow">
        <h1 className="text-2xl font-bold mb-6 text-gray-900 dark:text-gray-100">
          Register
        </h1>
  
        <input
          type="text"
          placeholder="Username"
          value={username}
          onChange={(e) => setUsername(e.target.value)}
          className="w-full p-2 mb-3 border rounded bg-white text-black dark:bg-gray-700 dark:text-white"
        />
  
        <input
          type="email"
          placeholder="Email"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          className="w-full p-2 mb-3 border rounded bg-white text-black dark:bg-gray-700 dark:text-white"
        />
  
        <input
          type="password"
          placeholder="Password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          className="w-full p-2 mb-3 border rounded bg-white text-black dark:bg-gray-700 dark:text-white"
        />
  
        <input
          type="password"
          placeholder="Confirm Password"
          value={confirmPassword}
          onChange={(e) => setConfirmPassword(e.target.value)}
          className="w-full p-2 mb-3 border rounded bg-white text-black dark:bg-gray-700 dark:text-white"
        />
  
        <select
          value={role}
          onChange={(e) => setRole(e.target.value)}
          className="w-full p-2 mb-3 border rounded bg-white text-black dark:bg-gray-700 dark:text-white"
        >
          <option value="student">Student</option>
          <option value="scientist">Scientist</option>
          <option value="admin">Admin</option>
        </select>
  
        <button
          onClick={register}
          className="w-full py-2 rounded bg-black text-white hover:bg-gray-800 dark:bg-white dark:text-black dark:hover:bg-gray-200"
        >
          Register
        </button>
  
        {message && (
          <p className="mt-4 text-center text-sm text-gray-700 dark:text-gray-300">
            {message}
          </p>
        )}
      </div>
    );
  };
  
  

/* ===========================
   ABOUT PAGE
   =========================== */
   const AboutPage = () => {
    return (
      <div className="p-6 max-w-4xl mx-auto text-gray-800 dark:text-gray-100">
        <h1 className="text-3xl font-bold mb-6">About Ocean Analytics</h1>
        <p className="mb-4">
          <strong>Ocean Analytics</strong> is a prototype platform built to harness the power of
          open oceanographic and biodiversity data for actionable insights. The platform combines
          interactive maps, machine learning models, and rich environmental datasets to support
          decision-making for scientists, students, and policymakers.
        </p>
  
        <h2 className="text-2xl font-semibold mb-4">Our Mission</h2>
        <p className="mb-4">
          Our goal is to democratize access to ocean data by making it more usable and insightful.
          By integrating multiple sources of environmental and fisheries data, Ocean Analytics
          provides a unified interface for exploring water quality, anomaly detection, and species
          distribution patterns.
        </p>
  
        <h2 className="text-2xl font-semibold mb-4">Key Features</h2>
        <ul className="list-disc pl-6 mb-6 space-y-2">
          <li>
            🌊 <strong>Water Quality Index (WQI):</strong> Evaluate the health of marine
            environments based on environmental indicators.
          </li>
          <li>
            ⚠️ <strong>Anomaly Detection:</strong> Identify unusual oceanographic conditions that
            may affect ecosystems and fisheries.
          </li>
          <li>
            🎣 <strong>Fishing Hotspot Prediction:</strong> Explore potential fishing zones based on
            species-specific models and catch data.
          </li>
          <li>
            🗺 <strong>Interactive Map Interface:</strong> Click anywhere on the map to instantly
            analyze local water quality and anomalies.
          </li>
        </ul>
  
        <h2 className="text-2xl font-semibold mb-4">Hackathon Prototype</h2>
        <p>
          This platform was developed as part of a hackathon challenge. While not yet production-ready,
          it demonstrates the potential of combining open science with modern web technologies to
          deliver impactful tools for ocean research and sustainability.
        </p>
      </div>
    );
  };
  
/* ===========================
   CREDITS PAGE
   =========================== */
   const CreditsPage = () => {
    return (
      <div className="p-6 max-w-4xl mx-auto text-gray-800 dark:text-gray-100">
        <h1 className="text-3xl font-bold mb-6">Credits &amp; Acknowledgements</h1>
        <p className="mb-6">
          This project stands on the shoulders of giants. We would like to extend our sincere
          gratitude to the organizations, services, and tools that made the Ocean Analytics
          platform possible.
        </p>
  
        <h2 className="text-2xl font-semibold mb-4">Data Sources</h2>
        <p className="mb-4">
          The core of our platform is built upon rich, publicly available oceanographic data.
          We are immensely grateful to the following providers for their commitment to open
          science:
        </p>
  
        <div className="mb-6">
          <h3 className="text-xl font-semibold">OBIS (Ocean Biodiversity Information System)</h3>
          <p className="mb-2">
            A global open-access data platform for marine biodiversity data. Much of our initial
            species distribution data was sourced from their extensive collections, providing a
            foundational layer for our analysis.
          </p>
          <a
            href="https://obis.org"
            target="_blank"
            rel="noopener noreferrer"
            className="text-black-600 dark:text-black-400 underline"
          >
            Visit OBIS
          </a>
        </div>
  
        <div className="mb-6">
          <h3 className="text-xl font-semibold">Copernicus Marine Service</h3>
          <p className="mb-2">
            For providing comprehensive, real-time, and forecasted data on the physical and
            biogeochemical state of the ocean. Their datasets are invaluable for the environmental
            parameters used in our predictive models.
          </p>
          <a
            href="https://marine.copernicus.eu/"
            target="_blank"
            rel="noopener noreferrer"
            className="text-black-600 dark:text-black-400 underline"
          >
            Visit Copernicus Marine
          </a>
        </div>
  
        <h2 className="text-2xl font-semibold mb-4">Development Tools &amp; Assistance</h2>
        <p>
          The development of this complex full-stack application within the tight timeframe of a
          hackathon was greatly accelerated by the use of modern AI development tools and open-source
          frameworks. We are thankful to the global developer community for maintaining such
          high-quality resources.
        </p>
      </div>
    );
  };
  

/* ===========================
   App shell and routing
   =========================== */
function AppShell() {
  return (
    <Router>
      <ThemeProvider>
        <AuthProvider>
          <div className="flex h-screen bg-white dark:bg-black text-black dark:text-white">
            <Sidebar />
            <main className="flex-1 flex flex-col overflow-hidden">
              <Header />
              <div className="flex-1 overflow-y-auto">
                <Routes>
                  <Route path="/" element={<DashboardPage />} />
                  <Route path="/upload" element={<UploadPage />} />
                  <Route path="/analysis" element={<AnalysisPage />} />
                  <Route path="/about" element={<AboutPage />} />
                  <Route path="/credits" element={<CreditsPage />} />
                  <Route path="/login" element={<LoginPage />} />
                  <Route path="/register" element={<RegisterPage />} />
                  <Route path="*" element={<Navigate to="/" replace />} />
                </Routes>
              </div>
            </main>
          </div>
        </AuthProvider>
      </ThemeProvider>
    </Router>
  );
}

export default AppShell;
