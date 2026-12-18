import { useEffect, useState } from "react";
import { createReport, recentRuns } from "./api";

const QUESTIONS = [
  "What weather risks should I plan for over the next 7 days?",
  "Do the next 24 hours look unsuitable for spraying?",
  "What rainfall and reference ET should irrigation planning consider?",
  "How does today compare with the same date last year?",
];

function placeName(location) {
  return [location?.name, location?.admin_area, location?.country].filter(Boolean).join(", ");
}

function MetricList({ evaluation }) {
  const quality = (evaluation || []).filter((item) =>
    ["groundedness", "served_constraint_adherence", "model_constraint_adherence", "section_completeness", "schema_validity"].includes(
      item.name,
    ),
  );
  const usage = (evaluation || []).filter((item) => ["latency_ms", "prompt_tokens", "completion_tokens"].includes(item.name));
  return (
    <div className="metrics">
      {quality.map((item) => (
        <div key={item.name}>
          <div className="metric-label">
            <span>{item.name.replaceAll("_", " ")}</span>
            <strong>{Math.round(item.score * 100)}%</strong>
          </div>
          <div className="bar">
            <span style={{ width: `${Math.max(0, Math.min(100, item.score * 100))}%` }} />
          </div>
        </div>
      ))}
      <dl className="usage">
        {usage.map((item) => (
          <div key={item.name}>
            <dt>{item.name.replaceAll("_", " ")}</dt>
            <dd>{item.score}</dd>
          </div>
        ))}
      </dl>
    </div>
  );
}

export default function App() {
  const [location, setLocation] = useState("Hyderabad");
  const [question, setQuestion] = useState(QUESTIONS[0]);
  const [report, setReport] = useState(null);
  const [runs, setRuns] = useState([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    recentRuns().then(setRuns).catch(() => setRuns([]));
  }, []);

  async function onSubmit(event) {
    event.preventDefault();
    setLoading(true);
    setError("");
    try {
      const next = await createReport(location, question);
      setReport(next);
      setRuns(await recentRuns());
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="page">
      <header>
        <p className="eyebrow">AgriMind AI · Agent 01</p>
        <h1>Weather intelligence</h1>
        <p className="lede">
          Observations, a 24-hour window, and a 7-day forecast, read as farm-planning risks. Indicators only: not a
          disease diagnosis and not a spray decision.
        </p>
      </header>

      <form onSubmit={onSubmit} className="panel">
        <label>
          Location
          <input value={location} onChange={(event) => setLocation(event.target.value)} required minLength={2} />
        </label>
        <label>
          Question
          <textarea value={question} onChange={(event) => setQuestion(event.target.value)} required maxLength={1000} />
        </label>
        <div className="chips">
          {QUESTIONS.map((item) => (
            <button key={item} type="button" onClick={() => setQuestion(item)}>
              {item}
            </button>
          ))}
        </div>
        <button className="primary" type="submit" disabled={loading}>
          {loading ? "Reading the forecast…" : "Build weather report"}
        </button>
        {error ? <p className="error">{error}</p> : null}
      </form>

      {report ? (
        <section className="report">
          <div className="report-head">
            <div>
              <h2>{placeName(report.location)}</h2>
              <p>
                {report.location.timezone} · {report.model_name} · {report.latency_ms} ms
              </p>
            </div>
          </div>
          <div className="stats">
            <article>
              <span>Temperature</span>
              <strong>{report.current.temperature_c ?? "—"}°C</strong>
              <small>Apparent {report.current.apparent_temperature_c ?? "—"}°C</small>
            </article>
            <article>
              <span>Humidity</span>
              <strong>{report.current.relative_humidity_pct ?? "—"}%</strong>
              <small>Dew point {report.current.dew_point_c ?? "—"}°C</small>
            </article>
            <article>
              <span>Wind</span>
              <strong>{report.current.wind_speed_kmh ?? "—"} km/h</strong>
              <small>Gusts {report.current.wind_gusts_kmh ?? "—"} km/h</small>
            </article>
            <article>
              <span>Next 24 hours</span>
              <strong>{report.next_24h.precipitation_mm ?? "—"} mm</strong>
              <small>Rain chance {report.next_24h.max_precipitation_probability_pct ?? "—"}%</small>
            </article>
          </div>

          <h3>Risk indicators</h3>
          <ul className="risks">
            {report.risks.map((risk) => (
              <li key={risk.code} className={risk.level}>
                <div>
                  <strong>{risk.title}</strong>
                  <em>{risk.level}</em>
                </div>
                <p>{risk.evidence}</p>
                <small>{risk.limit}</small>
              </li>
            ))}
          </ul>

          <h3>Seven-day forecast</h3>
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Date</th>
                  <th>Max</th>
                  <th>Min</th>
                  <th>Rain</th>
                  <th>Wind</th>
                  <th>ET₀</th>
                  <th>Sun</th>
                </tr>
              </thead>
              <tbody>
                {report.daily.map((day) => (
                  <tr key={day.date}>
                    <td>{day.date}</td>
                    <td>{day.temperature_max_c ?? "—"}</td>
                    <td>{day.temperature_min_c ?? "—"}</td>
                    <td>{day.precipitation_mm ?? "—"}</td>
                    <td>{day.wind_speed_max_kmh ?? "—"}</td>
                    <td>{day.et0_mm ?? "—"}</td>
                    <td>{day.sunshine_hours ?? "—"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <h3>Advisory</h3>
          <pre className="advisory">{report.advisory}</pre>

          <h3>Evaluation</h3>
          <MetricList evaluation={report.evaluation} />
          <p className="note">
            Modelled soil moisture is {report.next_24h.soil_moisture_m3m3 ?? "not available"} m³/m³. That is a provider
            model value, not a calibrated sensor. {report.attribution}
          </p>
        </section>
      ) : null}

      <aside>
        <h2>Recent runs</h2>
        {runs.length === 0 ? <p>No stored reports yet.</p> : null}
        <ul>
          {runs.map((run) => (
            <li key={run.id}>
              <strong>{run.location_name}</strong>
              <span>{run.model_name}</span>
              <p>{run.question}</p>
            </li>
          ))}
        </ul>
      </aside>
    </div>
  );
}
