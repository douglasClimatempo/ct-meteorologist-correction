"use client";

import { useEffect, useRef, useState } from "react";

import { TMIN_INVERTED_PERIODS, type TminInvertedPeriod } from "@/lib/forecast-data";

type TminFieldCardProps = {
  capitalName: string;
  date: string;
  value: string;
  invertedPeriod?: "" | TminInvertedPeriod;
  editable: boolean;
  onValueChange?: (value: string) => void;
  onInvertedChange?: (value: TminInvertedPeriod | undefined) => void;
  onOpenChange?: (isOpen: boolean) => void;
};

const TMIN_INVERTED_TITLE = "M\u00ednima Invertida ?";

function renderMetricValue(value: string) {
  return value || "\u00A0";
}

function TminInvertedIcon() {
  return (
    <svg className="tmin-inverted-icon" viewBox="0 0 24 24" aria-hidden="true">
      <path
        d="M12 4a2.4 2.4 0 0 0-2.4 2.4v7.2a4.6 4.6 0 1 0 4.8 0V6.4A2.4 2.4 0 0 0 12 4Z"
        fill="none"
        stroke="#d8e2f2"
        strokeLinecap="round"
        strokeLinejoin="round"
        strokeWidth="1.7"
      />
      <path
        d="M12 15.4V8.2"
        fill="none"
        stroke="#d8e2f2"
        strokeLinecap="round"
        strokeWidth="1.7"
      />
      <circle cx="12" cy="18.2" r="2.1" fill="#d8e2f2" />
      <path
        d="M18.5 9.5V4.8m0 0-1.9 1.9m1.9-1.9 1.9 1.9"
        fill="none"
        stroke="#ff6b6b"
        strokeLinecap="round"
        strokeLinejoin="round"
        strokeWidth="1.8"
      />
      <path
        d="M5.5 14.5v4.7m0 0-1.9-1.9m1.9 1.9 1.9-1.9"
        fill="none"
        stroke="#55a9ff"
        strokeLinecap="round"
        strokeLinejoin="round"
        strokeWidth="1.8"
      />
    </svg>
  );
}

export function TminFieldCard({
  capitalName,
  date,
  value,
  invertedPeriod,
  editable,
  onValueChange,
  onInvertedChange,
  onOpenChange
}: TminFieldCardProps) {
  const [isMenuOpen, setIsMenuOpen] = useState(false);
  const containerRef = useRef<HTMLDivElement>(null);
  const selectedLabel = invertedPeriod || null;

  function updateOpenState(nextOpen: boolean) {
    setIsMenuOpen(nextOpen);
    onOpenChange?.(nextOpen);
  }

  useEffect(() => {
    if (!editable && isMenuOpen) {
      updateOpenState(false);
    }
  }, [editable, isMenuOpen]);

  useEffect(() => {
    if (!isMenuOpen) {
      return undefined;
    }

    function handlePointerDown(event: PointerEvent) {
      if (!containerRef.current?.contains(event.target as Node)) {
        updateOpenState(false);
      }
    }

    function handleKeyDown(event: KeyboardEvent) {
      if (event.key === "Escape") {
        updateOpenState(false);
      }
    }

    document.addEventListener("pointerdown", handlePointerDown);
    document.addEventListener("keydown", handleKeyDown);

    return () => {
      document.removeEventListener("pointerdown", handlePointerDown);
      document.removeEventListener("keydown", handleKeyDown);
    };
  }, [isMenuOpen]);

  return (
    <div
      ref={containerRef}
      className={`metric-card ${editable ? "metric-card-editable" : "metric-card-static"} metric-card-tmin`}
    >
      {editable ? (
        <div className="tmin-inverted-field-stack">
          <input
            className="metric-field-input"
            type="number"
            inputMode="numeric"
            step="1"
            value={value}
            onChange={(event) => onValueChange?.(event.target.value)}
            aria-label={`TMIN de ${capitalName} em ${date}`}
          />

          <div className="tmin-inverted-shell">
            <button
              className={`tmin-inverted-trigger${isMenuOpen ? " is-open" : ""}`}
              type="button"
              aria-expanded={isMenuOpen}
              aria-haspopup="menu"
              aria-label={`${TMIN_INVERTED_TITLE} de ${capitalName} em ${date}${selectedLabel ? `. Selecionado: ${selectedLabel}` : ""}`}
              title={TMIN_INVERTED_TITLE}
              onClick={() => updateOpenState(!isMenuOpen)}
            >
              <TminInvertedIcon />
              {selectedLabel ? <span>{selectedLabel}</span> : null}
              <span className="sr-only">
                {selectedLabel ? `${TMIN_INVERTED_TITLE} Selecionado: ${selectedLabel}` : TMIN_INVERTED_TITLE}
              </span>
            </button>

            {isMenuOpen ? (
              <div className="tmin-inverted-menu" role="menu" aria-label={`Opcoes de ${TMIN_INVERTED_TITLE}`}>
                {TMIN_INVERTED_PERIODS.map((period) => {
                  const isSelected = invertedPeriod === period;

                  return (
                    <button
                      key={period}
                      className={`tmin-inverted-option${isSelected ? " is-selected" : ""}`}
                      type="button"
                      role="menuitemradio"
                      aria-checked={isSelected}
                      onClick={() => {
                        onInvertedChange?.(isSelected ? undefined : period);
                        updateOpenState(false);
                      }}
                    >
                      {period}
                    </button>
                  );
                })}
              </div>
            ) : null}
          </div>
        </div>
      ) : (
        <strong>{renderMetricValue(value)}</strong>
      )}

      {selectedLabel && !editable ? (
        <span className="tmin-inverted-static">
          <TminInvertedIcon />
          <span>{selectedLabel}</span>
        </span>
      ) : null}
    </div>
  );
}
