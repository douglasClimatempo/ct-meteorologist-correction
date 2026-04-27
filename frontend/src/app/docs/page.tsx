const curlExample = `curl -X POST http://localhost:8000/api/v1/ingest \\
  -H "Content-Type: application/json" \\
  -d '{
    "source": "weather-station-sp",
    "timestamp": "2026-03-24T12:00:00Z",
    "data": {
      "temperature_c": 28.5,
      "humidity_pct": 71,
      "station_name": "Estacao Central"
    }
  }'`;

const responseExample = `{
  "status": "accepted",
  "request_id": "generated-uuid",
  "received_at": "2026-03-24T12:00:00+00:00",
  "normalized_data": {
    "source": "weather-station-sp",
    "timestamp": "2026-03-24T12:00:00+00:00",
    "data": {
      "temperature_c": 28.5,
      "humidity_pct": 71,
      "station_name": "Estacao Central"
    }
  },
  "messages": [
    "Payload validated successfully.",
    "Audit log entry stored."
  ]
}`;

const weatherExample = `curl "http://localhost:8000/api/v1/weather/capital?capital=Sao%20Paulo%20-%20Sao%20Paulo"`;
const weatherBatchExample = `curl "http://localhost:8000/api/v1/weather/capitals"`;

export default function DocsPage() {
  return (
    <section className="docs-grid">
      <div className="panel">
        <p className="eyebrow">Endpoints</p>
        <h1>Operational API reference</h1>
        <ul className="feature-list">
          <li>
            <strong>POST /api/v1/ingest</strong>: receives the JSON payload and returns the normalized response.
          </li>
          <li>
            <strong>GET /api/v1/schema</strong>: returns schema and examples for the accepted contract.
          </li>
          <li>
            <strong>GET /api/v1/weather/capital</strong>: resolves one capital from <code>capitals.json</code> and
            fetches Climatempo forecast data for today plus 2 days.
          </li>
          <li>
            <strong>GET /api/v1/weather/capitals</strong>: fetches all capitals and returns a readable batch response
            with <code>period</code>, <code>capitals</code> and <code>errors</code>.
          </li>
          <li>
            <strong>GET /api/v1/health</strong>: provides backend health and environment metadata.
          </li>
        </ul>
      </div>

      <div className="panel code-panel">
        <p className="eyebrow">Request</p>
        <pre>{curlExample}</pre>
      </div>

      <div className="panel code-panel">
        <p className="eyebrow">Response</p>
        <pre>{responseExample}</pre>
      </div>

      <div className="panel code-panel">
        <p className="eyebrow">Weather by capital</p>
        <pre>{weatherExample}</pre>
      </div>

      <div className="panel code-panel">
        <p className="eyebrow">Weather for all capitals</p>
        <pre>{weatherBatchExample}</pre>
      </div>

      <div className="panel">
        <p className="eyebrow">Notes</p>
        <ul className="feature-list">
          <li>`source` is normalized to lowercase slug style.</li>
          <li>`timestamp` is returned in UTC ISO-8601 format.</li>
          <li>`data` keys are normalized to snake_case recursively.</li>
          <li>Blank extra whitespace in string values is collapsed.</li>
          <li>The weather route returns grouped `precipitation.data`, `temperature.data` and `icon.data` by capital.</li>
          <li>The batch weather route returns all capitals with a shared period and a separate error list for partial failures.</li>
        </ul>
      </div>
    </section>
  );
}
