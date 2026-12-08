
import { useEffect, useState, useRef } from "react";
import {
  Activity,
  AlertTriangle,
  BrainCircuit,
  Check,
  CheckCircle2,
  ChevronDown,
  Clock3,
  GitBranch,
  Network,
  Play,
  Radio,
  RefreshCw,
  ShieldCheck,
  Zap,
} from "lucide-react";
import "./App.css";

const API_URL =
  import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

/* CUSTOM PREMIUM DROPDOWN */

function CustomSelect({ label, value, options, onChange }) {
  const [open, setOpen] = useState(false);
  const wrapperRef = useRef(null);
  const menuId = `select-${label.toLowerCase().replace(/\s+/g, "-")}`;
  const selectedIndex = options.findIndex(
    (item) => item.value === value
  );

  useEffect(() => {
    const handlePointerDown = (event) => {
      if (
        wrapperRef.current &&
        !wrapperRef.current.contains(event.target)
      ) {
        setOpen(false);
      }
    };

    const handleKeyDown = (event) => {
      if (event.key === "Escape") {
        setOpen(false);
      }
    };

    document.addEventListener("mousedown", handlePointerDown);
    document.addEventListener("touchstart", handlePointerDown);
    document.addEventListener("keydown", handleKeyDown);

    return () => {
      document.removeEventListener("mousedown", handlePointerDown);
      document.removeEventListener("touchstart", handlePointerDown);
      document.removeEventListener("keydown", handleKeyDown);
    };
  }, []);

  const chooseOption = (option) => {
    onChange(option.value);
    setOpen(false);
  };

  const handleTriggerKeyDown = (event) => {
    if (event.key === "ArrowDown" || event.key === "ArrowUp") {
      event.preventDefault();

      if (!open) {
        setOpen(true);
        return;
      }

      const direction = event.key === "ArrowDown" ? 1 : -1;
      const nextIndex =
        (selectedIndex + direction + options.length) % options.length;

      onChange(options[nextIndex].value);
    }

    if (event.key === "Enter" || event.key === " ") {
      event.preventDefault();
      setOpen((previous) => !previous);
    }
  };

  const selectedOption = options.find(
    (item) => item.value === value
  );

  return (
    <div className="custom-select-field">
      <span className="custom-select-label">{label}</span>

      <div className="custom-select-wrapper" ref={wrapperRef}>
        <button
          type="button"
          className={`custom-select-trigger ${open ? "is-open" : ""}`}
          onClick={() => setOpen((previous) => !previous)}
          onKeyDown={handleTriggerKeyDown}
          aria-label={label}
          aria-haspopup="listbox"
          aria-expanded={open}
          aria-controls={menuId}
        >
          <span>{selectedOption?.label ?? "Select option"}</span>

          <ChevronDown
            size={18}
            className={`select-chevron ${open ? "rotated" : ""}`}
          />
        </button>

        {open && (
          <div
            className="custom-select-menu"
            id={menuId}
            role="listbox"
            aria-label={label}
          >
            {options.map((option) => {
              const selected = option.value === value;

              return (
                <button
                  type="button"
                  key={option.value}
                  role="option"
                  aria-selected={selected}
                  className={`custom-select-option ${
                    selected ? "selected" : ""
                  }`}
                  onClick={() => chooseOption(option)}
                >
                  <span>{option.label}</span>
                  {selected && <Check size={17} />}
                </button>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
}

/* STAT CARD */

function StatCard({ icon: Icon, label, value, detail, color }) {
  return (
    <div className="stat-card">
      <div className={`stat-icon ${color}`}>
        <Icon size={21} />
      </div>

      <div className="stat-content">
        <span className="stat-label">{label}</span>
        <strong>{value ?? "—"}</strong>
        <small>{detail}</small>
      </div>
    </div>
  );
}

/* METRIC VALUE */

function MetricValue({ value, suffix = "" }) {
  if (value === null || value === undefined) {
    return "Unavailable";
  }

  return `${value}${suffix}`;
}

/* NETWORK VISUALIZATION */

function NetworkMap({ data }) {
  if (!data?.nodes || !data?.links) {
    return (
      <div className="empty-map">
        Network visualization will appear here.
      </div>
    );
  }

  const nodePositions = {};

  data.nodes.forEach((node) => {
    nodePositions[node.id] = {
      x: 35 + ((node.x + 1) / 2) * 830,
      y: 25 + ((1 - node.y) / 2) * 510,
    };
  });

  const routeEdges = new Set(
    (data.recovery?.route_edges || []).map(
      ([a, b]) => `${Math.min(a, b)}-${Math.max(a, b)}`
    )
  );

  const relayEdges = new Set(
    (data.recovery?.emergency_relays || []).map(
      ([a, b]) => `${Math.min(a, b)}-${Math.max(a, b)}`
    )
  );

  const edgeKey = (a, b) =>
    `${Math.min(a, b)}-${Math.max(a, b)}`;

  const nodeColor = (node) => {
    if (node.status === "failed") return "#f05268";
    if (node.prediction === "Degraded") return "#f4b942";
    return "#35d6a0";
  };

  return (
    <div className="network-map">
      <svg
        viewBox="0 0 900 560"
        role="img"
        aria-label="Disaster mesh network graph"
      >
        {data.links.map((link, index) => {
          const start = nodePositions[link.source];
          const end = nodePositions[link.target];

          if (!start || !end) return null;

          const key = edgeKey(link.source, link.target);
          const isRoute = routeEdges.has(key);
          const isRelay = relayEdges.has(key);

          let stroke = "#34445a";
          let width = 1;
          let dash = "none";
          let opacity = 0.55;

          if (link.status === "failed") {
            stroke = "#ef5369";
            dash = "4 5";
            opacity = 0.5;
          } else if (isRelay) {
            stroke = "#c084fc";
            width = 3;
            opacity = 1;
          } else if (isRoute) {
            stroke = "#48a9ff";
            width = 3;
            opacity = 1;
          } else if (link.congested) {
            stroke = "#f4b942";
            dash = "5 4";
            opacity = 0.9;
          }

          return (
            <line
              key={`edge-${index}`}
              x1={start.x}
              y1={start.y}
              x2={end.x}
              y2={end.y}
              stroke={stroke}
              strokeWidth={width}
              strokeDasharray={dash}
              opacity={opacity}
            >
              <title>
                Link {link.source}–{link.target}: {link.status},
                latency {link.latency} ms
              </title>
            </line>
          );
        })}

        {data.nodes.map((node) => {
          const position = nodePositions[node.id];

          if (!position) return null;

          return (
            <g key={node.id}>
              <circle
                cx={position.x}
                cy={position.y}
                r={node.status === "failed" ? 5 : 6}
                fill={nodeColor(node)}
                stroke="#101a29"
                strokeWidth="1.5"
              >
                <title>
                  Node {node.id} | {node.status} | AI: {node.prediction}
                </title>
              </circle>

              {node.id === 0 || node.id === 55 ? (
                <text
                  x={position.x}
                  y={position.y - 12}
                  fill="#ffffff"
                  fontSize="11"
                  textAnchor="middle"
                  fontWeight="bold"
                >
                  {node.id === 0 ? "SOURCE" : "DESTINATION"}
                </text>
              ) : null}
            </g>
          );
        })}
      </svg>

      <div className="map-legend">
        <span><i className="legend-dot healthy" /> Active node</span>
        <span><i className="legend-dot failed" /> Failed node</span>
        <span><i className="legend-dot degraded" /> Degraded prediction</span>
        <span><i className="legend-line route" /> AI recovery route</span>
        <span><i className="legend-line relay" /> Emergency relay</span>
        <span><i className="legend-line congested" /> Congested link</span>
      </div>
    </div>
  );
}

/* ROUTING COMPARISON CARD */

function RouteCard({ title, result, type }) {
  const metrics = result?.metrics;

  return (
    <div className={`route-card ${type}`}>
      <div className="route-card-heading">
        <div>
          <span className="route-method">{title}</span>
          <h3>
            {result?.available
              ? "Route available"
              : "No route available"}
          </h3>
        </div>

        {result?.available ? (
          <CheckCircle2 size={21} className="success-icon" />
        ) : (
          <AlertTriangle size={21} className="warning-icon" />
        )}
      </div>

      <div className="route-metrics">
        <div>
          <small>Hops</small>
          <strong><MetricValue value={metrics?.hops} /></strong>
        </div>

        <div>
          <small>Delay</small>
          <strong>
            <MetricValue value={metrics?.delay_ms} suffix=" ms" />
          </strong>
        </div>

        <div>
          <small>Packet delivery</small>
          <strong>
            <MetricValue value={metrics?.pdr} suffix="%" />
          </strong>
        </div>

        <div>
          <small>Route cost</small>
          <strong><MetricValue value={metrics?.cost} /></strong>
        </div>
      </div>

      {result?.route?.length > 0 && (
        <div className="route-path">
          <small>Selected path</small>
          <p>{result.route.join(" → ")}</p>
        </div>
      )}
    </div>
  );
}

/* MAIN APPLICATION */

export default function App() {
  const [scenario, setScenario] = useState("combined");
  const [severity, setSeverity] = useState("medium");
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [lastUpdated, setLastUpdated] = useState("");

  const overviewRef = useRef(null);
  const simulationRef = useRef(null);
  const aiRef = useRef(null);
  const recoveryRef = useRef(null);

  const [activeSection, setActiveSection] = useState("overview");

  const navigateTo = (section, ref) => {
    setActiveSection(section);

    ref.current?.scrollIntoView({
      behavior: "smooth",
      block: "start",
    });
  };

  const runSimulation = async () => {
    setLoading(true);
    setError("");

    try {
      const response = await fetch(`${API_URL}/api/simulate`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ scenario, severity }),
      });

      const result = await response.json();

      if (!response.ok) {
        throw new Error(
          result.detail || "Simulation request failed."
        );
      }

      setData(result);
      setLastUpdated(new Date().toLocaleTimeString());
    } catch (err) {
      setError(
        `${err.message}. Make sure the FastAPI backend is running at ${API_URL}.`
      );
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    runSimulation();
    // Initial simulation when dashboard opens.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const network = data?.network;
  const ai = data?.ai?.predictions;
  const recovery = data?.recovery;
  const comparison = data?.comparison;
  const execution = data?.execution_time_ms;

  const scenarioOptions = [
    { value: "earthquake", label: "Earthquake" },
    { value: "flood", label: "Flood" },
    { value: "congestion", label: "Network congestion" },
    { value: "combined", label: "Combined disaster" },
  ];

  const severityOptions = [
    { value: "low", label: "Low" },
    { value: "medium", label: "Medium" },
    { value: "high", label: "High" },
  ];

  return (
    <div className="app-shell">
      {/* SIDEBAR */}
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-mark">
            <ShieldCheck size={25} strokeWidth={1.8} />
            <Network size={12} className="brand-network" />
          </div>

          <div className="brand-copy">
            <strong>Mesh<span>Guard</span></strong>
            <small>DISASTER INTELLIGENCE</small>
          </div>
        </div>

        <div className="side-label">MONITORING</div>

        <button
          className={`side-link ${activeSection === "overview" ? "active" : ""}`}
          onClick={() => navigateTo("overview", overviewRef)}
        >
          <Activity size={18} />
          Network overview
        </button>

        <button
          className={`side-link ${activeSection === "simulation" ? "active" : ""}`}
          onClick={() => navigateTo("simulation", simulationRef)}
        >
          <Radio size={18} />
          Disaster simulation
        </button>

        <button
          className={`side-link ${activeSection === "ai" ? "active" : ""}`}
          onClick={() => navigateTo("ai", aiRef)}
        >
          <BrainCircuit size={18} />
          AI intelligence
        </button>

        <button
          className={`side-link ${activeSection === "recovery" ? "active" : ""}`}
          onClick={() => navigateTo("recovery", recoveryRef)}
        >
          <ShieldCheck size={18} />
          Self-healing
        </button>

        <div className="sidebar-bottom">
          <div className="system-status">
            <span className="pulse-dot" />

            <div>
              <strong>Simulation engine</strong>
              <small>Backend connection</small>
            </div>

            <span className={data ? "online-text" : "offline-text"}>
              {data ? "ONLINE" : "—"}
            </span>
          </div>

          <small className="version-text">
            AI MESH NETWORK · VERSION 1.0
          </small>
        </div>
      </aside>

      {/* MAIN CONTENT */}
      <main className="main-content">
        <header className="topbar" ref={overviewRef}>
          <div>
            <div className="eyebrow">
              DISASTER RESPONSE PLATFORM
            </div>

            <h1>Network Command Center</h1>

            <p>
              Monitor, simulate and restore connectivity across a
              virtual disaster mesh.
            </p>
          </div>

          <div className="topbar-right">
            <span className="live-indicator">
              <i /> LIVE SIMULATION
            </span>

            <span className="updated-time">
              {lastUpdated
                ? `Updated ${lastUpdated}`
                : "Waiting for data"}
            </span>
          </div>
        </header>

        {error && (
          <div className="error-banner">
            <AlertTriangle size={19} />
            <span>{error}</span>
          </div>
        )}

        {/* SIMULATION CONTROLS */}
        <section className="control-panel" ref={simulationRef}>
          <div className="control-intro">
            <div className="control-icon">
              <Zap size={21} />
            </div>

            <div>
              <h2>Disaster simulation</h2>
              <p>
                Choose an event and severity to generate a new
                network scenario.
              </p>
            </div>
          </div>

          <div className="control-fields">
            <CustomSelect
              label="Disaster type"
              value={scenario}
              options={scenarioOptions}
              onChange={setScenario}
            />

            <CustomSelect
              label="Severity"
              value={severity}
              options={severityOptions}
              onChange={setSeverity}
            />

            <button
              className="simulate-button"
              onClick={runSimulation}
              disabled={loading}
            >
              {loading ? (
                <RefreshCw size={17} className="spin" />
              ) : (
                <Play size={17} fill="currentColor" />
              )}

              {loading ? "Simulating..." : "Run simulation"}
            </button>
          </div>
        </section>

        {/* NETWORK STATISTICS */}
        <section className="stats-grid">
          <StatCard
            icon={Network}
            label="Total nodes"
            value={network?.total_nodes}
            detail="Virtual network devices"
            color="blue"
          />

          <StatCard
            icon={CheckCircle2}
            label="Active nodes"
            value={network?.active_nodes}
            detail="Currently operational"
            color="green"
          />

          <StatCard
            icon={AlertTriangle}
            label="Failed nodes"
            value={network?.failed_nodes}
            detail="Require network recovery"
            color="red"
          />

          <StatCard
            icon={GitBranch}
            label="Active links"
            value={network?.active_links}
            detail={`${network?.failed_links ?? "—"} failed links`}
            color="purple"
          />
        </section>

        {/* ROUTING COMPARISON */}
        <section className="panel comparison-panel">
          <div className="panel-heading">
            <div>
              <div className="eyebrow">ROUTING PERFORMANCE</div>
              <h2>Routing strategy comparison</h2>
              <p>
                All strategies evaluated against the simulated network
                after recovery.
              </p>
            </div>

            <span className="panel-tag">LIVE RESULTS</span>
          </div>

          <div className="comparison-grid">
            <RouteCard
              title="Conventional routing"
              result={comparison?.conventional}
              type="conventional"
            />

            <RouteCard
              title="Dynamic Dijkstra"
              result={comparison?.dynamic_dijkstra}
              type="dijkstra"
            />

            <RouteCard
              title="Hybrid AI recovery"
              result={comparison?.hybrid_ai}
              type="hybrid"
            />
          </div>
        </section>

        {/* NETWORK TOPOLOGY AND AI */}
        <section className="content-grid">
          <div className="panel network-panel">
            <div className="panel-heading">
              <div>
                <div className="eyebrow">LIVE TOPOLOGY</div>
                <h2>Virtual mesh network</h2>
                <p>
                  75 virtual nodes · Network connectivity and recovery path
                </p>
              </div>

              <span className="panel-tag">
                {data?.scenario?.toUpperCase() || "LOADING"}
              </span>
            </div>

            {loading && !data ? (
              <div className="loading-map">
                Building virtual network...
              </div>
            ) : (
              <NetworkMap data={data} />
            )}
          </div>

          <div className="right-column">
            {/* AI HEALTH */}
            <div className="panel health-panel" ref={aiRef}>
              <div className="eyebrow">AI FAULT DETECTION</div>
              <h2>Node health analysis</h2>

              <p className="panel-description">
                Random Forest classification results
              </p>

              {[
                {
                  name: "Healthy",
                  value: ai?.Healthy,
                  color: "health-green",
                },
                {
                  name: "Degraded",
                  value: ai?.Degraded,
                  color: "health-yellow",
                },
                {
                  name: "Failed",
                  value: ai?.Failed,
                  color: "health-red",
                },
              ].map((item) => {
                const total = network?.total_nodes || 1;
                const percentage =
                  ((item.value || 0) / total) * 100;

                return (
                  <div className="health-row" key={item.name}>
                    <div className="health-label">
                      <span>{item.name}</span>
                      <strong>{item.value ?? "—"}</strong>
                    </div>

                    <div className="progress-track">
                      <div
                        className={`progress-fill ${item.color}`}
                        style={{ width: `${percentage}%` }}
                      />
                    </div>
                  </div>
                );
              })}

              <div className="health-footnote">
                <BrainCircuit size={16} />
                Predictions from the backend Random Forest model
              </div>
            </div>

            {/* SELF HEALING */}
            <div className="panel recovery-panel" ref={recoveryRef}>
              <div className="eyebrow">SELF-HEALING ENGINE</div>
              <h2>Recovery status</h2>

              <div className="recovery-highlight">
                <div className="recovery-symbol">
                  <ShieldCheck size={25} />
                </div>

                <div>
                  <strong>
                    {recovery?.relay_count ?? "—"} emergency relays
                  </strong>
                  <small>Simulated relay links created</small>
                </div>
              </div>

              <div className="recovery-detail">
                <span>Recovery route</span>
                <strong>
                  {recovery?.route?.length
                    ? `${recovery.route.length - 1} hops`
                    : "Unavailable"}
                </strong>
              </div>

              <div className="recovery-detail">
                <span>Route source</span>
                <strong>Node 0</strong>
              </div>

              <div className="recovery-detail">
                <span>Destination</span>
                <strong>Node 55</strong>
              </div>
            </div>
          </div>
        </section>

        {/* NETWORK CONDITIONS AND EXECUTION TIME */}
        <section className="bottom-grid">
          <div className="panel">
            <div className="eyebrow">NETWORK CONDITIONS</div>
            <h2>Link status overview</h2>

            <div className="condition-grid">
              <div>
                <span className="condition-dot active-dot" />
                <small>Active links</small>
                <strong>{network?.active_links ?? "—"}</strong>
              </div>

              <div>
                <span className="condition-dot failed-dot" />
                <small>Failed links</small>
                <strong>{network?.failed_links ?? "—"}</strong>
              </div>

              <div>
                <span className="condition-dot congested-dot" />
                <small>Congested links</small>
                <strong>{network?.congested_links ?? "—"}</strong>
              </div>
            </div>

            <div className="initial-conditions">
              <h3>Initial link quality</h3>

              <div className="initial-row">
                <span>Normal</span>
                <strong>
                  {network?.initial_link_conditions?.normal ?? "—"}
                </strong>
              </div>

              <div className="initial-row">
                <span>Degraded</span>
                <strong>
                  {network?.initial_link_conditions?.degraded ?? "—"}
                </strong>
              </div>

              <div className="initial-row">
                <span>Poor</span>
                <strong>
                  {network?.initial_link_conditions?.poor ?? "—"}
                </strong>
              </div>
            </div>
          </div>

          <div className="panel execution-panel">
            <div className="eyebrow">COMPUTATION METRICS</div>
            <h2>Execution time</h2>

            <p className="panel-description">
              Backend algorithm runtime for this simulation
            </p>

            <div className="execution-row">
              <span>
                <Activity size={16} /> Disaster simulation
              </span>
              <strong>
                {execution?.disaster_simulation ?? "—"} ms
              </strong>
            </div>

            <div className="execution-row">
              <span>
                <GitBranch size={16} /> Dynamic Dijkstra
              </span>
              <strong>
                {execution?.dynamic_dijkstra ?? "—"} ms
              </strong>
            </div>

            <div className="execution-row">
              <span>
                <BrainCircuit size={16} /> Hybrid AI
              </span>
              <strong>
                {execution?.hybrid_ai ?? "—"} ms
              </strong>
            </div>

            <div className="metric-note">
              <Clock3 size={15} />
              Runtime measures computation, not real-world disaster
              recovery time.
            </div>
          </div>
        </section>

        {/* FOOTER */}
        <footer className="footer">
          <span>
            MESHGUARD · AI-BASED SELF-HEALING DISASTER MESH NETWORK
          </span>

          <span>
            Academic simulation · Software-only virtual network
          </span>
        </footer>
      </main>
    </div>
  );
}
