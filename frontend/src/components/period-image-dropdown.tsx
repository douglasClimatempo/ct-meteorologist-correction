"use client";

import Image from "next/image";
import { useEffect, useRef, useState } from "react";

import { PART_LABELS, type PeriodPart } from "@/lib/forecast-data";
import {
  formatDropdownFilename,
  getPeriodImageOption,
  getPeriodImageOptions,
  PERIOD_FALLBACK_LABEL
} from "@/lib/forecast-periods";

type PeriodImageDropdownProps = {
  capitalName: string;
  date: string;
  part: PeriodPart;
  value: string;
  onChange: (value: string) => void;
  onOpenChange: (isOpen: boolean) => void;
};

export function PeriodImageDropdown({
  capitalName,
  date,
  part,
  value,
  onChange,
  onOpenChange
}: PeriodImageDropdownProps) {
  const [isOpen, setIsOpen] = useState(false);
  const containerRef = useRef<HTMLDivElement>(null);
  const selectedOption = getPeriodImageOption(value, part);
  const options = getPeriodImageOptions(part);

  function updateOpenState(nextOpen: boolean) {
    setIsOpen(nextOpen);
    onOpenChange(nextOpen);
  }

  useEffect(() => {
    if (!isOpen) {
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
  }, [isOpen]);

  return (
    <div ref={containerRef} className="period-dropdown-shell">
      <button
        className="period-dropdown-trigger"
        type="button"
        aria-expanded={isOpen}
        aria-haspopup="menu"
        aria-label={`${PART_LABELS[part]} de ${capitalName} em ${date}`}
        onClick={() => {
          const nextOpen = !isOpen;
          updateOpenState(nextOpen);
        }}
      >
        {selectedOption ? (
          <Image
            className="period-icon-image"
            src={selectedOption.image}
            alt={selectedOption.label}
            title={selectedOption.label}
            width={44}
            height={44}
          />
        ) : (
          <span className="period-icon-fallback">{PERIOD_FALLBACK_LABEL}</span>
        )}
      </button>

      {isOpen ? (
        <div className="period-dropdown-menu" role="menu" aria-label={`Opcoes de ${PART_LABELS[part]}`}>
          {options.map((option) => {
            const isSelected = selectedOption?.code === option.code;

            return (
              <button
                key={option.code}
                className={`period-dropdown-option${isSelected ? " is-selected" : ""}`}
                type="button"
                role="menuitemradio"
                aria-checked={isSelected}
                title={option.label}
                onClick={() => {
                  onChange(option.code);
                  updateOpenState(false);
                }}
              >
                <Image className="period-icon-image" src={option.image} alt={option.label} width={40} height={40} />
                <span className="period-dropdown-filename">{formatDropdownFilename(option.filename)}</span>
                <span className="sr-only">{option.label}</span>
              </button>
            );
          })}

          <button
            className={`period-dropdown-option period-dropdown-option-empty${!selectedOption ? " is-selected" : ""}`}
            type="button"
            role="menuitemradio"
            aria-checked={!selectedOption}
            onClick={() => {
              onChange("");
              updateOpenState(false);
            }}
          >
            <span className="period-icon-fallback">{PERIOD_FALLBACK_LABEL}</span>
          </button>
        </div>
      ) : null}
    </div>
  );
}
