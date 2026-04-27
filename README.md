# Modular Ingest Platform

Base nova e enxuta com:

- Backend em FastAPI para ingestao JSON.
- Backend em FastAPI para consulta meteorologica por capital via Climatempo.
- Frontend em Next.js para documentacao operacional e health/status.

## Estrutura

- `backend/`: API modular em Python.
- `frontend/`: interface em Next.js.
- `docker-compose.yml`: subida local dos dois servicos.

## Executando localmente

### Backend

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export CLIMATEMPO_API_KEY=seu_token
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

O backend tambem carrega automaticamente o arquivo `.env` na raiz do projeto, sem sobrescrever variaveis ja exportadas no shell.

### Frontend

```bash
cd frontend
npm install
npm run dev
```

### Docker Compose

```bash
docker compose up --build
```

Para o painel ao vivo carregar previsoes reais, defina `CLIMATEMPO_API_KEY` na raiz do projeto antes de subir os
containers. Exemplo:

```bash
cp .env.example .env
# edite CLIMATEMPO_API_KEY no arquivo .env
docker compose up --build
```

Se a chave ficar vazia, o frontend sobe normalmente em `http://localhost:3000`, mas o painel exibira um aviso de
configuracao em vez do lote de previsoes.

### Smoke test do export para GCS

O comando abaixo faz um teste real do `POST /api/v1/weather/export`, grava um objeto no bucket configurado e valida
o JSON salvo no GCS contra o payload esperado:

```bash
docker compose exec backend python scripts/validate_weather_export_gcs.py
```

Por padrao ele usa `http://localhost:8000` a partir do container, exige que o backend esteja no ar e mantem o objeto
de teste no bucket como evidencia da execucao.

## Endpoints

- `GET /api/v1/health`
- `GET /api/v1/schema`
- `POST /api/v1/ingest`
- `GET /api/v1/weather/capital?capital=Sao%20Paulo%20-%20Sao%20Paulo`
- `GET /api/v1/weather/capitals`

## Exemplo de payload

```json
{
  "source": "weather-station-sp",
  "timestamp": "2026-03-24T12:00:00Z",
  "data": {
    "temperature_c": 28.5,
    "humidity_pct": 71,
    "station_name": "  Estacao Central  "
  }
}
```

## Consulta por capital

```bash
curl "http://localhost:8000/api/v1/weather/capital?capital=Sao%20Paulo%20-%20Sao%20Paulo"
```

Essa rota:

- resolve a capital no arquivo `capitals.json`
- usa `startDate` como hoje `00:00:00`
- usa `finalDate` como hoje + 2 dias `23:59:59`
- consulta a Climatempo com `u4`
- retorna apenas `precipitation.data`, `temperature.data` e `icon.data`
- em `icon.data`, cada periodo (`dawn`, `morning`, `afternoon`, `night`) expoe `resource` como campo canonico e pode incluir `id`
- se o provider nao enviar valor para `dawn`, o backend preserva `dawn: {}` sem inventar fallback

Exemplo resumido de `icon.data`:

```json
[
  {
    "date": "2026-03-26",
    "dawn": {},
    "morning": { "id": 12, "resource": "4t" },
    "afternoon": { "id": 12, "resource": "4t" },
    "night": { "id": 4, "resource": "4n" }
  }
]
```

## Consulta de todas as capitais

```bash
curl "http://localhost:8000/api/v1/weather/capitals"
```

Essa rota retorna um formato mais legivel para lote:

- `period`: intervalo comum a todas as capitais
- `capitals`: lista com um item por capital
- `errors`: lista de falhas parciais sem interromper o lote inteiro
