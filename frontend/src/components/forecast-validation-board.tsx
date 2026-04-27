"use client";

import Image from "next/image";
import { useEffect, useState } from "react";

import { PeriodImageDropdown } from "@/components/period-image-dropdown";
import { TminFieldCard } from "@/components/tmin-field-card";
import {
  cloneEditableRows,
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
  type ForecastValidationSnapshot,
  type PeriodPart
} from "@/lib/forecast-data";
import {
  formatDropdownFilename,
  getPeriodImageOption,
  PERIOD_FALLBACK_LABEL,
  resolveTone
} from "@/lib/forecast-periods";

type PeriodImagePreviewProps = {
  part: PeriodPart;
  value: string;
};

function PeriodImagePreview({ part, value }: PeriodImagePreviewProps) {
  const selectedOption = getPeriodImageOption(value, part);

  return (
    <div className="period-static-display">
      {selectedOption ? (
        <>
          <Image
            className="period-icon-image"
            src={selectedOption.image}
            alt={selectedOption.label}
            title={selectedOption.label}
            width={44}
            height={44}
          />
          <span className="period-dropdown-filename">{formatDropdownFilename(selectedOption.filename)}</span>
          <span className="sr-only">{selectedOption.label}</span>
        </>
      ) : (
        <span className="period-icon-fallback">{PERIOD_FALLBACK_LABEL}</span>
      )}
    </div>
  );
}

function renderMetricValue(value: string) {
  return value || "\u00A0";
}

export function ForecastValidationBoard({ snapshot }: { snapshot: ForecastValidationSnapshot }) {
  const [savedSnapshot, setSavedSnapshot] = useState(snapshot);
  const [draftRowsByCapital, setDraftRowsByCapital] = useState<EditableRowsByCapital>({});
  const [editableCapitals, setEditableCapitals] = useState<Record<string, boolean>>({});
  const [activeDropdownCapital, setActiveDropdownCapital] = useState<string | null>(null);
  const [saveErrors, setSaveErrors] = useState<Record<string, string>>({});

  useEffect(() => {
    setSavedSnapshot(snapshot);
    setDraftRowsByCapital({});
    setEditableCapitals({});
    setActiveDropdownCapital(null);
    setSaveErrors({});
  }, [snapshot]);

  function updateRow(capitalName: string, date: string, field: EditableField, value: string) {
    setSaveErrors((current) => {
      const nextErrors = { ...current };
      delete nextErrors[capitalName];
      return nextErrors;
    });

    setDraftRowsByCapital((current) => {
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

  function buildSaveErrorMessage(capitalName: string, rows: EditableRowsByCapital[string]): string | null {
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

  function handleCorrect(capitalName: string) {
    const capital = savedSnapshot.capitals.find((entry) => entry.capital === capitalName);
    if (!capital) {
      return;
    }

    setDraftRowsByCapital((current) => ({
      ...current,
      [capitalName]: cloneEditableRows(capital.rows)
    }));
    setEditableCapitals((current) => ({
      ...current,
      [capitalName]: true
    }));
    setSaveErrors((current) => {
      const nextErrors = { ...current };
      delete nextErrors[capitalName];
      return nextErrors;
    });
  }

  function handleSave(capitalName: string) {
    const capitalDraftRows = draftRowsByCapital[capitalName];
    if (!capitalDraftRows) {
      setEditableCapitals((current) => ({
        ...current,
        [capitalName]: false
      }));
      return;
    }

    const saveErrorMessage = buildSaveErrorMessage(capitalName, capitalDraftRows);
    if (saveErrorMessage) {
      return;
    }

    const nextSnapshot: ForecastValidationSnapshot = {
      ...savedSnapshot,
      capitals: savedSnapshot.capitals.map((capital) =>
        capital.capital === capitalName ? { ...capital, rows: cloneEditableRows(capitalDraftRows) } : capital
      )
    };

    try {
      saveValidationSnapshot(nextSnapshot);
      setSavedSnapshot(nextSnapshot);
      setEditableCapitals((current) => ({
        ...current,
        [capitalName]: false
      }));
      setDraftRowsByCapital((current) => {
        const nextDraftRows = { ...current };
        delete nextDraftRows[capitalName];
        return nextDraftRows;
      });
      setSaveErrors((current) => {
        const nextErrors = { ...current };
        delete nextErrors[capitalName];
        return nextErrors;
      });
    } catch {
      setSaveErrors((current) => ({
        ...current,
        [capitalName]: "Nao foi possivel salvar esta correcao na sessao atual."
      }));
    }
  }

  return (
    <section className="forecast-board validation-board">
      <div className="forecast-board-header">
        <div>
          <p className="eyebrow">Validacao</p>
          <h2>Leitura final das capitais selecionadas com correcao por capital</h2>
          <p className="lead">
            Cada capital selecionada abre em modo estatico. Clique em `Corrigir` para habilitar apenas aquele card e
            em `Salvar` para voltar ao modo de leitura.
          </p>
        </div>
      </div>

      <div className="board-period-ribbon">
        <span>Inicio: {savedSnapshot.period.start_date}</span>
        <span>Fim: {savedSnapshot.period.final_date}</span>
        <span>Capitais: {savedSnapshot.capitals.length}</span>
      </div>

      <div className="city-board-stack">
        {savedSnapshot.capitals.map((capital) => {
          const isEditing = editableCapitals[capital.capital] ?? false;
          const rows = isEditing ? draftRowsByCapital[capital.capital] ?? capital.rows : capital.rows;
          const actionError = saveErrors[capital.capital] ?? buildSaveErrorMessage(capital.capital, rows);

          return (
            <article
              key={capital.capital}
              className={`city-board${activeDropdownCapital === capital.capital ? " city-board-active" : ""}`}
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
                  <span className="city-badge">{isEditing ? "Correcao ativa" : "Modo validacao"}</span>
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
                            editable={isEditing}
                            onValueChange={
                              isEditing ? (nextValue) => updateRow(capital.capital, row.date, "tmin", nextValue) : undefined
                            }
                            onInvertedChange={
                              isEditing
                                ? (nextValue) => updateRow(capital.capital, row.date, "minima_invertida", nextValue ?? "")
                                : undefined
                            }
                            onOpenChange={isEditing ? (isOpen) => updateActiveDropdownCapital(capital.capital, isOpen) : undefined}
                          />
                        );
                      }

                      return isEditing ? (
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
                      ) : (
                        <div key={field.key} className="metric-card metric-card-static">
                          <strong>{renderMetricValue(row[field.key])}</strong>
                        </div>
                      );
                    })}

                    {PARTS.map((part) =>
                      isEditing ? (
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
                      ) : (
                        <div key={part} className={`period-card period-card-static ${resolveTone(row[part], part)}`}>
                          <PeriodImagePreview part={part} value={row[part]} />
                        </div>
                      )
                    )}
                  </div>
                ))}
              </div>

              <footer className="city-board-footer">
                {actionError ? (
                  <p className="city-board-action-error" role="alert">
                    {actionError}
                  </p>
                ) : null}

                {isEditing ? (
                  <button
                    className="button button-primary button-small"
                    type="button"
                    onClick={() => handleSave(capital.capital)}
                  >
                    Salvar
                  </button>
                ) : (
                  <button
                    className="button button-correct button-small"
                    type="button"
                    onClick={() => handleCorrect(capital.capital)}
                  >
                    Corrigir
                  </button>
                )}
              </footer>
            </article>
          );
        })}
      </div>
    </section>
  );
}
