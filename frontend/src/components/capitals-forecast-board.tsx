"use client";

import { useRouter } from "next/navigation";
import { useDeferredValue, useEffect, useRef, useState } from "react";

import { PeriodImageDropdown } from "@/components/period-image-dropdown";
import { TminFieldCard } from "@/components/tmin-field-card";
import { fetchForecastBatchWithRetry } from "@/lib/api";
import {
  buildDraftIndex,
  buildEditableRows,
  buildValidationSnapshot,
  findFirstEditableRowValidationIssue,
  formatEditableRowValidationIssue,
  formatShortDate,
  formatUtcOffset,
  isNumericField,
  normalizeIntegerInput,
  NUMERIC_FIELDS,
  PARTS,
  requiresPositiveRainForRow,
  saveValidationSnapshot,
  type EditableField,
  type EditableRowsByCapital,
  type WeatherBatchPayload
} from "@/lib/forecast-data";
import { resolveTone } from "@/lib/forecast-periods";

type ForecastState =
  | { phase: "loading" }
  | { phase: "error"; message: string }
  | { phase: "success"; payload: WeatherBatchPayload };

type ForecastViewMode = "selection" | "details";

function isMissingWeatherConfiguration(message: string): boolean {
  return message.includes("CLIMATEMPO_API_KEY is not configured");
}

export function CapitalsForecastBoard() {
  const router = useRouter();
  const [query, setQuery] = useState("");
  const deferredQuery = useDeferredValue(query);
  const [state, setState] = useState<ForecastState>({ phase: "loading" });
  const [draftRows, setDraftRows] = useState<EditableRowsByCapital>({});
  const [selectedCapitals, setSelectedCapitals] = useState<string[]>([]);
  const [viewMode, setViewMode] = useState<ForecastViewMode>("selection");
  const [activeDropdownCapital, setActiveDropdownCapital] = useState<string | null>(null);
  const [validationError, setValidationError] = useState<string | null>(null);
  const [shouldScrollToFirstCity, setShouldScrollToFirstCity] = useState(false);
  const firstVisibleCityRef = useRef<HTMLElement | null>(null);

  useEffect(() => {
    let active = true;

    async function loadForecast() {
      try {
        const payload = await fetchForecastBatchWithRetry<WeatherBatchPayload>();
        if (active) {
          setDraftRows(buildDraftIndex(payload.capitals));
          setState({ phase: "success", payload });
        }
      } catch (error) {
        if (active) {
          setState({
            phase: "error",
            message: error instanceof Error ? error.message : "Unknown error"
          });
        }
      }
    }

    loadForecast();
    return () => {
      active = false;
    };
  }, []);

  function updateRow(capitalName: string, date: string, field: EditableField, value: string) {
    setValidationError(null);

    setDraftRows((current) => {
      const capitalRows = current[capitalName] ?? [];
      const nextValue = isNumericField(field) ? normalizeIntegerInput(field, value) : value;
      if (nextValue === null) {
        return current;
      }

      return {
        ...current,
        [capitalName]: capitalRows.map((row) => (row.date === date ? { ...row, [field]: nextValue } : row))
      };
    });
  }

  function buildValidationErrorMessage(capitalName: string, rows: EditableRowsByCapital[string]): string | null {
    const issue = findFirstEditableRowValidationIssue(rows);
    return issue ? formatEditableRowValidationIssue(capitalName, issue) : null;
  }

  function updateActiveDropdownCapital(capitalName: string, isOpen: boolean) {
    setActiveDropdownCapital((current) => {
      if (isOpen) {
        return capitalName;
      }

      return current === capitalName ? null : current;
    });
  }

  function toggleCapitalSelection(capitalName: string) {
    setValidationError(null);
    setSelectedCapitals((current) =>
      current.includes(capitalName) ? current.filter((item) => item !== capitalName) : [...current, capitalName]
    );
  }

  function handleStart() {
    if (selectedCapitals.length === 0) {
      return;
    }

    setQuery("");
    setValidationError(null);
    setShouldScrollToFirstCity(true);
    setViewMode("details");
  }

  function handleBackToSelection() {
    setQuery("");
    setValidationError(null);
    setViewMode("selection");
  }

  const selectedCapitalSet = new Set(selectedCapitals);
  const searchText = deferredQuery.trim().toLowerCase();
  const successCapitals = state.phase === "success" && Array.isArray(state.payload.capitals) ? state.payload.capitals : [];
  const successErrors = state.phase === "success" && Array.isArray(state.payload.errors) ? state.payload.errors : [];
  const selectedPayloadCapitals =
    state.phase === "success" ? successCapitals.filter((capital) => selectedCapitalSet.has(capital.capital)) : [];
  const visibleCapitals = selectedPayloadCapitals.filter((capital) => capital.capital.toLowerCase().includes(searchText));
  const visibleErrors =
    state.phase === "success"
      ? successErrors
          .filter((error) => selectedCapitalSet.has(error.capital))
          .filter((error) => error.capital.toLowerCase().includes(searchText))
      : [];
  const firstVisibleCapitalName = visibleCapitals[0]?.capital ?? null;

  useEffect(() => {
    if (state.phase !== "success" || viewMode !== "details" || !shouldScrollToFirstCity || !firstVisibleCityRef.current) {
      return;
    }

    const frameId = window.requestAnimationFrame(() => {
      firstVisibleCityRef.current?.scrollIntoView({
        block: "start",
        behavior: "auto"
      });
      setShouldScrollToFirstCity(false);
    });

    return () => {
      window.cancelAnimationFrame(frameId);
    };
  }, [firstVisibleCapitalName, shouldScrollToFirstCity, state.phase, viewMode]);

  if (state.phase === "loading") {
    return (
      <section className="forecast-board">
        <div className="forecast-board-header">
          <div>
            <p className="eyebrow">Painel ao vivo</p>
            <h2>Carregando capitais e previsoes...</h2>
          </div>
        </div>
        <div className="forecast-loading-grid">
          <div className="forecast-skeleton" />
          <div className="forecast-skeleton" />
          <div className="forecast-skeleton" />
        </div>
      </section>
    );
  }

  if (state.phase === "error") {
    const missingWeatherConfiguration = isMissingWeatherConfiguration(state.message);

    return (
      <section className="forecast-board">
        <div className="forecast-board-header">
          <div>
            <p className="eyebrow">Painel ao vivo</p>
            <h2>{missingWeatherConfiguration ? "Configure a chave da Climatempo" : "Falha ao carregar previsoes"}</h2>
            <p className="lead">
              {missingWeatherConfiguration
                ? "O frontend subiu, mas o backend ainda esta sem `CLIMATEMPO_API_KEY`, entao o lote de previsoes nao pode ser montado."
                : state.message}
            </p>
            {missingWeatherConfiguration ? (
              <p className="lead">
                Preencha `CLIMATEMPO_API_KEY` no arquivo `.env` da raiz ou passe a variavel no container e suba de novo
                com `docker compose up --build`.
              </p>
            ) : null}
          </div>
        </div>
      </section>
    );
  }

  const payload = state.payload;
  const availableCapitals = successCapitals;

  function handleValidate() {
    if (selectedPayloadCapitals.length === 0) {
      return;
    }

    for (const capital of selectedPayloadCapitals) {
      const rows = draftRows[capital.capital] ?? buildEditableRows(capital);
      const issueMessage = buildValidationErrorMessage(capital.capital, rows);
      if (issueMessage) {
        setQuery("");
        setValidationError(null);
        return;
      }
    }

    try {
      saveValidationSnapshot(
        buildValidationSnapshot(
          payload,
          draftRows,
          selectedPayloadCapitals.map((capital) => capital.capital)
        )
      );
      setValidationError(null);
      router.push("/validate");
    } catch {
      setValidationError("Nao foi possivel abrir a validacao nesta aba.");
    }
  }

  if (viewMode === "selection") {
    return (
      <section className="forecast-board">
        <div className="forecast-board-header">
          <div>
            <p className="eyebrow">Painel ao vivo</p>
            <h2>Escolha as capitais para iniciar a leitura detalhada</h2>
            <p className="lead">
              Marque as capitais desejadas na lista abaixo. Depois clique em `Inciar` para abrir somente os cards
              selecionados, mantendo o mesmo formato atual de leitura e edicao.
            </p>
          </div>

          <div className="forecast-controls">
            <div className="board-stat-grid">
              <div className="board-stat">
                <strong>{availableCapitals.length}</strong>
                <span>Capitais disponiveis</span>
              </div>
              <div className="board-stat">
                <strong>{selectedCapitals.length}</strong>
                <span>Capitais selecionadas</span>
              </div>
            </div>
          </div>
        </div>

        <div className="capital-selection-grid">
          {availableCapitals.map((capital) => {
            const checked = selectedCapitalSet.has(capital.capital);

            return (
              <label
                key={capital.capital}
                className={`capital-selection-item${checked ? " capital-selection-item-active" : ""}`}
              >
                <input
                  className="capital-selection-input"
                  type="checkbox"
                  checked={checked}
                  onChange={() => toggleCapitalSelection(capital.capital)}
                />
                <span className="capital-selection-label">{capital.capital}</span>
              </label>
            );
          })}
        </div>

        <div className="board-action-row">
          <button className="button button-primary" type="button" disabled={selectedCapitals.length === 0} onClick={handleStart}>
            Inciar
          </button>
        </div>
      </section>
    );
  }

  return (
    <section className="forecast-board">
      <div className="forecast-board-header">
        <div>
          <p className="eyebrow">Painel ao vivo</p>
          <h2>Leitura por capital com mais hierarquia que a referencia</h2>
          <p className="lead">
            Cada linha combina temperatura, acumulado de chuva e condicoes por periodo do dia para as capitais
            selecionadas.
          </p>
        </div>

        <div className="forecast-controls">
          <label className="search-shell">
            <span>Filtrar capital</span>
            <input
              className="search-input"
              type="search"
              value={query}
              onChange={(event) => setQuery(event.target.value)}
              placeholder="Ex.: Sao Paulo"
            />
          </label>
          <div className="board-stat-grid">
            <div className="board-stat">
              <strong>{visibleCapitals.length}</strong>
              <span>Capitais visiveis</span>
            </div>
            <div className="board-stat">
              <strong>{visibleErrors.length}</strong>
              <span>Falhas selecionadas</span>
            </div>
          </div>
        </div>
      </div>

      <div className="board-period-ribbon">
        <span>Inicio: {payload.period.start_date}</span>
        <span>Fim: {payload.period.final_date}</span>
        <span>Selecionadas: {selectedPayloadCapitals.length}</span>
      </div>

      {visibleErrors.length > 0 ? (
        <div className="forecast-error-strip">
          {visibleErrors.map((error) => (
            <div key={error.capital} className="forecast-error-chip">
              <strong>{error.capital}</strong>
              <span>{error.message}</span>
            </div>
          ))}
        </div>
      ) : null}

      <div className="city-board-stack">
        {visibleCapitals.map((capital) => {
          const rows = draftRows[capital.capital] ?? buildEditableRows(capital);
          const actionError = buildValidationErrorMessage(capital.capital, rows);

          return (
            <article
              key={capital.capital}
              className={`city-board${activeDropdownCapital === capital.capital ? " city-board-active" : ""}`}
              ref={
                capital.capital === firstVisibleCapitalName
                  ? (node) => {
                      firstVisibleCityRef.current = node;
                    }
                  : undefined
              }
            >
              <header className="city-board-header">
                <div>
                  <h3>{capital.capital}</h3>
                  <p>
                    {formatUtcOffset(capital.utcOffset)} | Lat {capital.coordinates.latitude.toFixed(3)} | Lon{" "}
                    {capital.coordinates.longitude.toFixed(3)}
                  </p>
                </div>
                <div className="city-board-badges">
                  <span className="city-badge">3 dias</span>
                  <span className="city-badge">API Climatempo</span>
                </div>
              </header>

              <div className="forecast-grid-head">
                <span>Dia</span>
                <span>Tmin</span>
                <span>Tmax</span>
                <span>Chuva</span>
                <span>Madrugada</span>
                <span>Manha</span>
                <span>Tarde</span>
                <span>Noite</span>
              </div>

              <div className="forecast-grid-body">
                {rows.map((row) => (
                  <div key={`${capital.capital}-${row.date}`} className="forecast-grid-row">
                    <div className="metric-card metric-card-date">
                      <strong>{formatShortDate(row.date)}</strong>
                      <span>{row.date}</span>
                    </div>

                    {NUMERIC_FIELDS.map((field) => {
                      if (field.key === "tmin") {
                        return (
                          <TminFieldCard
                            key={field.key}
                            capitalName={capital.capital}
                            date={row.date}
                            value={row.tmin}
                            invertedPeriod={row.minima_invertida}
                            editable
                            onValueChange={(nextValue) => updateRow(capital.capital, row.date, "tmin", nextValue)}
                            onInvertedChange={(nextValue) => updateRow(capital.capital, row.date, "minima_invertida", nextValue ?? "")}
                            onOpenChange={(isOpen) => updateActiveDropdownCapital(capital.capital, isOpen)}
                          />
                        );
                      }

                      return (
                        <label key={field.key} className="metric-card metric-card-editable">
                          <input
                            className="metric-field-input"
                            type="number"
                            inputMode="numeric"
                            step="1"
                            min={field.key === "rain" && requiresPositiveRainForRow(row) ? 1 : field.minValue}
                            value={row[field.key]}
                            onChange={(event) => updateRow(capital.capital, row.date, field.key, event.target.value)}
                            aria-label={`${field.label} de ${capital.capital} em ${row.date}`}
                          />
                        </label>
                      );
                    })}

                    {PARTS.map((part) => (
                      <div key={part} className={`period-card period-card-editable ${resolveTone(row[part], part)}`}>
                        <PeriodImageDropdown
                          capitalName={capital.capital}
                          date={row.date}
                          part={part}
                          value={row[part]}
                          onChange={(nextValue) => updateRow(capital.capital, row.date, part, nextValue)}
                          onOpenChange={(isOpen) => updateActiveDropdownCapital(capital.capital, isOpen)}
                        />
                      </div>
                    ))}
                  </div>
                ))}
              </div>

              {actionError ? (
                <footer className="city-board-footer">
                  <p className="city-board-action-error" role="alert">
                    {actionError}
                  </p>
                </footer>
              ) : null}
            </article>
          );
        })}
      </div>

      <div className="board-action-row">
        {validationError ? (
          <p className="board-action-error" role="alert">
            {validationError}
          </p>
        ) : null}
        <button className="button button-secondary" type="button" onClick={handleBackToSelection}>
          Trocar selecao
        </button>
        <button className="button button-primary" type="button" onClick={handleValidate}>
          Validar
        </button>
      </div>
    </section>
  );
}
