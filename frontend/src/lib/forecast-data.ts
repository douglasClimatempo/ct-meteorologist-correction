import { requiresPositiveRainForPeriodValue } from "@/lib/forecast-periods";

export type NumericValue = number | { value?: number };

type IconValue = {
  name?: string;
};

type PeriodCondition = {
  value?: number;
  id?: number;
  resource?: string;
  icon?: IconValue;
};

type PrecipitationEntry = {
  date: string;
  dawn?: NumericValue;
  morning?: NumericValue;
  afternoon?: NumericValue;
  night?: NumericValue;
};

type TemperaturePeriod = {
  value?: number;
  min?: NumericValue;
  max?: NumericValue;
};

type TemperatureEntry = {
  date: string;
  min?: NumericValue;
  max?: NumericValue;
  average?: NumericValue;
  range?: NumericValue;
  dawn?: TemperaturePeriod;
  morning?: TemperaturePeriod;
  afternoon?: TemperaturePeriod;
  night?: TemperaturePeriod;
};

type IconEntry = {
  date: string;
  icon?: IconValue;
  dawn?: PeriodCondition;
  morning?: PeriodCondition;
  afternoon?: PeriodCondition;
  night?: PeriodCondition;
};

export type CapitalForecast = {
  capital: string;
  utcOffset: number;
  coordinates: {
    latitude: number;
    longitude: number;
  };
  precipitation: {
    data: PrecipitationEntry[];
  };
  temperature: {
    data: TemperatureEntry[];
  };
  icon: {
    data: IconEntry[];
  };
};

export type WeatherBatchPayload = {
  period: {
    start_date: string;
    final_date: string;
  };
  capitals: CapitalForecast[];
  errors: Array<{
    capital: string;
    message: string;
  }>;
};

export type ForecastExportResponse = {
  status: "saved";
  file_name: string;
  file_path: string;
  gcs_uri: string;
  saved_at: string;
  cities_count: number;
};

export const PARTS = ["dawn", "morning", "afternoon", "night"] as const;
export const PART_LABELS = {
  dawn: "Madrugada",
  morning: "Manha",
  afternoon: "Tarde",
  night: "Noite"
} as const;
export const TMIN_INVERTED_PERIODS = ["Tarde", "Noite"] as const;
export const NUMERIC_FIELDS = [
  { key: "tmin", label: "TMIN", maxDigits: 2, minValue: undefined },
  { key: "tmax", label: "TMAX", maxDigits: 2, minValue: undefined },
  { key: "rain", label: "Chuva", maxDigits: 3, minValue: 0 }
] as const;

export type EditableRow = {
  date: string;
  tmin: string;
  tmax: string;
  rain: string;
  dawn: string;
  morning: string;
  afternoon: string;
  night: string;
  minima_invertida: "" | TminInvertedPeriod;
};

export type PeriodPart = (typeof PARTS)[number];
export type TminInvertedPeriod = (typeof TMIN_INVERTED_PERIODS)[number];
export type NumericEditableField = (typeof NUMERIC_FIELDS)[number]["key"];
export type EditableField = Exclude<keyof EditableRow, "date">;
export type EditableRowsByCapital = Record<string, EditableRow[]>;

export type ForecastValidationSnapshot = {
  period: {
    start_date: string;
    final_date: string;
  };
  capitals: Array<{
    capital: string;
    utcOffset: number;
    coordinates: {
      latitude: number;
      longitude: number;
    };
    rows: EditableRow[];
  }>;
};

type TemperatureMetricKey = "min" | "max";

export type EditableRowValidationIssue =
  | {
      type: "max_digits";
      date: string;
      field: NumericEditableField;
      label: (typeof NUMERIC_FIELDS)[number]["label"];
      maxDigits: number;
    }
  | {
      type: "min_value";
      date: string;
      field: NumericEditableField;
      label: (typeof NUMERIC_FIELDS)[number]["label"];
      minValue: number;
    }
  | {
      type: "positive_rain_required";
      date: string;
    }
  | {
      type: "temperature_order";
      date: string;
};

export const FORECAST_VALIDATION_SNAPSHOT_STORAGE_KEY = "forecast-validation-snapshot";

const NUMERIC_FIELD_BY_KEY = Object.fromEntries(NUMERIC_FIELDS.map((field) => [field.key, field])) as Record<
  NumericEditableField,
  (typeof NUMERIC_FIELDS)[number]
>;
const LEGACY_TMIN_INVERTED_SELECTIONS_STORAGE_KEY = "forecast-tmin-inverted-selections";
const LEGACY_TMIN_INVERTED_LABELS = {
  afternoon: "Tarde",
  night: "Noite"
} as const;

type LegacyTminInvertedSelections = Record<string, keyof typeof LEGACY_TMIN_INVERTED_LABELS>;

export function formatShortDate(rawDate: string) {
  return new Intl.DateTimeFormat("pt-BR", {
    day: "2-digit",
    month: "2-digit"
  }).format(new Date(`${rawDate}T00:00:00`));
}

export function formatUtcOffset(utcOffset: number) {
  return utcOffset >= 0 ? `UTC+${utcOffset}` : `UTC${utcOffset}`;
}

function readNumericValue(block: unknown): number | null {
  if (typeof block === "number") {
    return block;
  }

  if (!block || typeof block !== "object" || !("value" in block)) {
    return null;
  }

  const value = block.value;
  return typeof value === "number" ? value : null;
}

function formatEditableNumber(value: number | null): string {
  return value === null ? "" : String(Math.round(value));
}

export function isNumericField(field: EditableField): field is NumericEditableField {
  return NUMERIC_FIELDS.some((numericField) => numericField.key === field);
}

export function requiresPositiveRainForRow(row: EditableRow): boolean {
  return PARTS.some((part) => requiresPositiveRainForPeriodValue(row[part], part));
}

export function normalizeIntegerInput(field: NumericEditableField, rawValue: string): string | null {
  if (!rawValue.trim()) {
    return "";
  }

  const parsedValue = Number(rawValue);
  if (!Number.isFinite(parsedValue)) {
    return null;
  }

  const roundedValue = Math.round(parsedValue);
  const minValue = NUMERIC_FIELD_BY_KEY[field].minValue;
  if (minValue !== undefined && roundedValue < minValue) {
    return null;
  }

  if (countDigits(roundedValue) > NUMERIC_FIELD_BY_KEY[field].maxDigits) {
    return null;
  }

  return String(roundedValue);
}

function countDigits(value: number): number {
  return Math.abs(value).toString().replace(/\D/g, "").length;
}

function readEditableNumber(rawValue: string): number | null {
  if (!rawValue.trim()) {
    return null;
  }

  const parsedValue = Number(rawValue);
  return Number.isFinite(parsedValue) ? parsedValue : null;
}

function readNestedTemperatureMetric(block: TemperaturePeriod | undefined, metric: TemperatureMetricKey): number | null {
  return readNumericValue(block?.[metric]);
}

function readTemperatureMetric(entry: TemperatureEntry, metric: TemperatureMetricKey): number | null {
  const directMetric = readNumericValue(entry[metric]);
  if (directMetric !== null) {
    return directMetric;
  }

  const periodMetrics: number[] = [];
  for (const part of PARTS) {
    const periodMetric = readNestedTemperatureMetric(entry[part], metric);
    if (periodMetric !== null) {
      periodMetrics.push(periodMetric);
    }
  }

  if (periodMetrics.length === 0) {
    return null;
  }

  return metric === "min" ? Math.min(...periodMetrics) : Math.max(...periodMetrics);
}

function readDailyPrecipitation(entry: PrecipitationEntry | undefined): number | null {
  if (!entry) {
    return null;
  }

  let hasValue = false;
  const total = PARTS.reduce((sum, part) => {
    const value = readNumericValue(entry[part]);
    if (value !== null) {
      hasValue = true;
    }
    return sum + (value ?? 0);
  }, 0);

  return hasValue ? total : null;
}

function readPeriodConditionValue(iconEntry: IconEntry | undefined, part: PeriodPart): string {
  return iconEntry?.[part]?.resource ?? iconEntry?.[part]?.icon?.name ?? iconEntry?.icon?.name ?? "";
}

export function buildEditableRows(capital: CapitalForecast) {
  const precipitationByDate = new Map(capital.precipitation.data.map((item) => [item.date, item]));
  const iconByDate = new Map(capital.icon.data.map((item) => [item.date, item]));

  return capital.temperature.data.map<EditableRow>((temperatureEntry) => {
    const precipitationEntry = precipitationByDate.get(temperatureEntry.date);
    const iconEntry = iconByDate.get(temperatureEntry.date);

    return {
      date: temperatureEntry.date,
      tmin: formatEditableNumber(readTemperatureMetric(temperatureEntry, "min")),
      tmax: formatEditableNumber(readTemperatureMetric(temperatureEntry, "max")),
      rain: formatEditableNumber(readDailyPrecipitation(precipitationEntry)),
      dawn: readPeriodConditionValue(iconEntry, "dawn"),
      morning: readPeriodConditionValue(iconEntry, "morning"),
      afternoon: readPeriodConditionValue(iconEntry, "afternoon"),
      night: readPeriodConditionValue(iconEntry, "night"),
      minima_invertida: ""
    };
  });
}

export function buildDraftIndex(capitals: CapitalForecast[]): EditableRowsByCapital {
  return Object.fromEntries(capitals.map((capital) => [capital.capital, buildEditableRows(capital)]));
}

export function cloneEditableRows(rows: EditableRow[]): EditableRow[] {
  return rows.map((row) => ({ ...row }));
}

export function findFirstEditableRowValidationIssue(rows: EditableRow[]): EditableRowValidationIssue | null {
  for (const row of rows) {
    const rainValue = readEditableNumber(row.rain);
    if (requiresPositiveRainForRow(row) && !(rainValue !== null && rainValue > 0)) {
      return {
        type: "positive_rain_required",
        date: row.date
      };
    }

    for (const field of NUMERIC_FIELDS) {
      const numericValue = readEditableNumber(row[field.key]);
      if (numericValue === null) {
        continue;
      }

      if (field.minValue !== undefined && numericValue < field.minValue) {
        return {
          type: "min_value",
          date: row.date,
          field: field.key,
          label: field.label,
          minValue: field.minValue
        };
      }

      if (countDigits(Math.round(numericValue)) > field.maxDigits) {
        return {
          type: "max_digits",
          date: row.date,
          field: field.key,
          label: field.label,
          maxDigits: field.maxDigits
        };
      }
    }

    const tmin = readEditableNumber(row.tmin);
    const tmax = readEditableNumber(row.tmax);
    if (tmin !== null && tmax !== null && tmin >= tmax) {
      return {
        type: "temperature_order",
        date: row.date
      };
    }
  }

  return null;
}

export function formatEditableRowValidationIssue(capitalName: string, issue: EditableRowValidationIssue): string {
  if (issue.type === "max_digits") {
    return `${issue.label} deve ter no maximo ${issue.maxDigits} digitos em ${capitalName} no dia ${issue.date}.`;
  }

  if (issue.type === "min_value") {
    return `${issue.label} nao pode ser menor que ${issue.minValue} em ${capitalName} no dia ${issue.date}.`;
  }

  if (issue.type === "positive_rain_required") {
    return `Chuva deve ser maior que 0 em ${capitalName} no dia ${issue.date} porque a linha possui icone de chuva.`;
  }

  return `TMIN deve ser menor que TMAX em ${capitalName} no dia ${issue.date}.`;
}

export function buildValidationSnapshot(
  payload: WeatherBatchPayload,
  draftRows: EditableRowsByCapital,
  selectedCapitalNames: string[]
): ForecastValidationSnapshot {
  const selectedCapitalSet = new Set(selectedCapitalNames);

  return {
    period: payload.period,
    capitals: payload.capitals
      .filter((capital) => selectedCapitalSet.has(capital.capital))
      .map((capital) => ({
        capital: capital.capital,
        utcOffset: capital.utcOffset,
        coordinates: capital.coordinates,
        rows: cloneEditableRows(draftRows[capital.capital] ?? buildEditableRows(capital))
      }))
  };
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null;
}

function normalizeMinimaInvertida(value: unknown): EditableRow["minima_invertida"] | null {
  if (value === undefined || value === "") {
    return "";
  }

  return value === "Tarde" || value === "Noite" ? value : null;
}

function isLegacyTminInvertedSelections(value: unknown): value is LegacyTminInvertedSelections {
  if (!isRecord(value)) {
    return false;
  }

  return Object.keys(value).every(
    (key) =>
      typeof key === "string" &&
      (value[key] === "afternoon" || value[key] === "night")
  );
}

function normalizeEditableRow(value: unknown): { row: EditableRow; didMigrate: boolean } | null {
  if (!isRecord(value)) {
    return null;
  }

  const minimaInvertida = normalizeMinimaInvertida(value.minima_invertida);
  if (
    typeof value.date !== "string" ||
    typeof value.tmin !== "string" ||
    typeof value.tmax !== "string" ||
    typeof value.rain !== "string" ||
    typeof value.dawn !== "string" ||
    typeof value.morning !== "string" ||
    typeof value.afternoon !== "string" ||
    typeof value.night !== "string" ||
    minimaInvertida === null
  ) {
    return null;
  }

  return {
    row: {
      date: value.date,
      tmin: value.tmin,
      tmax: value.tmax,
      rain: value.rain,
      dawn: value.dawn,
      morning: value.morning,
      afternoon: value.afternoon,
      night: value.night,
      minima_invertida: minimaInvertida
    },
    didMigrate: value.minima_invertida !== minimaInvertida
  };
}

function normalizeForecastValidationSnapshot(
  value: unknown
): { snapshot: ForecastValidationSnapshot; didMigrate: boolean } | null {
  if (!isRecord(value) || !isRecord(value.period) || !Array.isArray(value.capitals)) {
    return null;
  }

  if (typeof value.period.start_date !== "string" || typeof value.period.final_date !== "string") {
    return null;
  }

  let didMigrate = false;
  const capitals = value.capitals.map((capital) => {
    if (!isRecord(capital) || !isRecord(capital.coordinates) || !Array.isArray(capital.rows)) {
      return null;
    }

    if (
      typeof capital.capital === "string" &&
      typeof capital.utcOffset === "number" &&
      typeof capital.coordinates.latitude === "number" &&
      typeof capital.coordinates.longitude === "number"
    ) {
      const rows = capital.rows.map((row) => normalizeEditableRow(row));
      if (rows.some((row) => row === null)) {
        return null;
      }

      if (rows.some((row) => row?.didMigrate)) {
        didMigrate = true;
      }

      return {
        capital: capital.capital,
        utcOffset: capital.utcOffset,
        coordinates: {
          latitude: capital.coordinates.latitude,
          longitude: capital.coordinates.longitude
        },
        rows: rows.map((row) => row!.row)
      };
    }

    return null;
  });

  if (capitals.some((capital) => capital === null)) {
    return null;
  }

  return {
    snapshot: {
      period: {
        start_date: value.period.start_date,
        final_date: value.period.final_date
      },
      capitals: capitals as ForecastValidationSnapshot["capitals"]
    },
    didMigrate
  };
}

export function saveValidationSnapshot(snapshot: ForecastValidationSnapshot) {
  if (typeof window === "undefined") {
    return;
  }

  window.sessionStorage.setItem(FORECAST_VALIDATION_SNAPSHOT_STORAGE_KEY, JSON.stringify(snapshot));
}

function buildTminInvertedSelectionKey(capitalName: string, date: string) {
  return `${capitalName}::${date}`;
}

function loadLegacyTminInvertedSelections(): Record<string, TminInvertedPeriod> {
  if (typeof window === "undefined") {
    return {};
  }

  try {
    const rawSelections = window.sessionStorage.getItem(LEGACY_TMIN_INVERTED_SELECTIONS_STORAGE_KEY);
    if (!rawSelections) {
      return {};
    }

    const parsedSelections = JSON.parse(rawSelections) as unknown;
    if (!isLegacyTminInvertedSelections(parsedSelections)) {
      return {};
    }

    return Object.fromEntries(
      Object.entries(parsedSelections).map(([key, value]) => [key, LEGACY_TMIN_INVERTED_LABELS[value]])
    );
  } catch {
    return {};
  }
}

function clearLegacyTminInvertedSelections() {
  if (typeof window === "undefined") {
    return;
  }

  window.sessionStorage.removeItem(LEGACY_TMIN_INVERTED_SELECTIONS_STORAGE_KEY);
}

function mergeLegacyTminInvertedSelections(
  snapshot: ForecastValidationSnapshot,
  legacySelections: Record<string, TminInvertedPeriod>
): { snapshot: ForecastValidationSnapshot; didMigrate: boolean } {
  let didMigrate = false;

  const capitals = snapshot.capitals.map((capital) => ({
    ...capital,
    rows: capital.rows.map((row) => {
      const legacyValue = legacySelections[buildTminInvertedSelectionKey(capital.capital, row.date)];
      if (!legacyValue || row.minima_invertida) {
        return row;
      }

      didMigrate = true;
      return {
        ...row,
        minima_invertida: legacyValue
      };
    })
  }));

  return {
    snapshot: {
      ...snapshot,
      capitals
    },
    didMigrate
  };
}

export function loadValidationSnapshot(): ForecastValidationSnapshot | null {
  if (typeof window === "undefined") {
    return null;
  }

  try {
    const rawSnapshot = window.sessionStorage.getItem(FORECAST_VALIDATION_SNAPSHOT_STORAGE_KEY);
    if (!rawSnapshot) {
      return null;
    }

    const parsedSnapshot = JSON.parse(rawSnapshot) as unknown;
    const normalizedSnapshot = normalizeForecastValidationSnapshot(parsedSnapshot);
    if (!normalizedSnapshot) {
      return null;
    }

    const legacySelections = loadLegacyTminInvertedSelections();
    const mergedSnapshot = mergeLegacyTminInvertedSelections(normalizedSnapshot.snapshot, legacySelections);

    if (normalizedSnapshot.didMigrate || mergedSnapshot.didMigrate) {
      saveValidationSnapshot(mergedSnapshot.snapshot);
    }

    if (Object.keys(legacySelections).length > 0) {
      clearLegacyTminInvertedSelections();
    }

    return mergedSnapshot.snapshot;
  } catch {
    return null;
  }
}
