import type { StaticImageData } from "next/image";

import chuvaIsoladaModeradaIcon from "../../icons_legend/png/Chuva Isolada Moderada.png";
import chuvaIsoladaIcon from "../../icons_legend/png/Chuva Isolada.png";
import encobertoComChuvaIcon from "../../icons_legend/png/Encoberto com Chuva.png";
import encobertoChuviscoIcon from "../../icons_legend/png/Encoberto-Chuvisco.png";
import ensolaradoIcon from "../../icons_legend/png/Ensolarado.png";
import ensolaradoNightIcon from "../../icons_legend/png/EnsolaradoN.png";
import geadaIcon from "../../icons_legend/png/Geada.png";
import nevoeiroIcon from "../../icons_legend/png/Nevoeiro.png";
import nubladoIcon from "../../icons_legend/png/Nublado.png";
import nubladoNightIcon from "../../icons_legend/png/NubladoN.png";
import pancadasComTrovoadasIcon from "../../icons_legend/png/Pancadas de Chuva com trovoadas.png";
import pancadasComTrovoadasNightIcon from "../../icons_legend/png/Pancadas de Chuva com trovoadasN.png";
import poucasNuvensIcon from "../../icons_legend/png/Poucas Nuvens.png";
import poucasNuvensNightIcon from "../../icons_legend/png/Poucas NuvensN.png";
import temporalIcon from "../../icons_legend/png/Temporal.png";
import chuvaIsoladaNightIcon from "../../icons_legend/png/Chuva IsoladaN.png";
import chuvaIsoladaModeradaNightIcon from "../../icons_legend/png/Chuva Isolada ModeradaN.png";

import { type PeriodPart } from "@/lib/forecast-data";

export type ToneClass = "tone-clear" | "tone-rain" | "tone-storm" | "tone-cloud" | "tone-wind" | "tone-neutral";
export type PeriodImageOption = {
  code: string;
  label: string;
  filename: string;
  image: StaticImageData;
  tone: ToneClass;
};

type PeriodImageFamily = {
  day: PeriodImageOption;
  night?: PeriodImageOption;
};

export const PERIOD_FALLBACK_LABEL = "Sem leitura";

const PERIOD_IMAGE_FAMILIES: PeriodImageFamily[] = [
  {
    day: { code: "1", label: "Ensolarado", filename: "Ensolarado", image: ensolaradoIcon, tone: "tone-clear" },
    night: { code: "1n", label: "Enluarado", filename: "EnsolaradoN", image: ensolaradoNightIcon, tone: "tone-clear" }
  },
  {
    day: { code: "2", label: "Poucas Nuvens", filename: "Poucas Nuvens", image: poucasNuvensIcon, tone: "tone-cloud" },
    night: { code: "2n", label: "Poucas Nuvens", filename: "Poucas NuvensN", image: poucasNuvensNightIcon, tone: "tone-cloud" }
  },
  {
    day: { code: "2R", label: "Nublado", filename: "Nublado", image: nubladoIcon, tone: "tone-cloud" },
    night: { code: "2rn", label: "Nublado", filename: "NubladoN", image: nubladoNightIcon, tone: "tone-cloud" }
  },
  {
    day: {
      code: "3",
      label: "Encoberto-Chuvisco",
      filename: "Encoberto-Chuvisco",
      image: encobertoChuviscoIcon,
      tone: "tone-rain"
    }
  },
  {
    day: { code: "4", label: "Chuva Isolada", filename: "Chuva Isolada", image: chuvaIsoladaIcon, tone: "tone-rain" },
    night: { code: "4n", label: "Chuva Isolada", filename: "Chuva IsoladaN", image: chuvaIsoladaNightIcon, tone: "tone-rain" }
  },
  {
    day: {
      code: "4R",
      label: "Chuva Isolada Moderada",
      filename: "Chuva Isolada Moderada",
      image: chuvaIsoladaModeradaIcon,
      tone: "tone-rain"
    },
    night: {
      code: "4rn",
      label: "Chuva Isolada Moderada",
      filename: "Chuva Isolada ModeradaN",
      image: chuvaIsoladaModeradaNightIcon,
      tone: "tone-rain"
    }
  },
  {
    day: {
      code: "4T",
      label: "Pancadas de Chuva com trovoadas",
      filename: "Pancadas de Chuva com trovoadas",
      image: pancadasComTrovoadasIcon,
      tone: "tone-storm"
    },
    night: {
      code: "4tn",
      label: "Pancadas de Chuva com trovoadas",
      filename: "Pancadas de Chuva com trovoadasN",
      image: pancadasComTrovoadasNightIcon,
      tone: "tone-storm"
    }
  },
  {
    day: {
      code: "5",
      label: "Encoberto com Chuva",
      filename: "Encoberto com Chuva",
      image: encobertoComChuvaIcon,
      tone: "tone-rain"
    }
  },
  { day: { code: "6", label: "Temporal", filename: "Temporal", image: temporalIcon, tone: "tone-storm" } },
  { day: { code: "7", label: "Geada", filename: "Geada", image: geadaIcon, tone: "tone-neutral" } },
  { day: { code: "9", label: "Nevoeiro", filename: "Nevoeiro", image: nevoeiroIcon, tone: "tone-cloud" } }
];

const PERIOD_IMAGE_RESOLVE_OPTIONS_BY_PART: Record<PeriodPart, PeriodImageOption[]> = {
  dawn: PERIOD_IMAGE_FAMILIES.map((family) => family.night ?? family.day),
  morning: PERIOD_IMAGE_FAMILIES.map((family) => family.day),
  afternoon: PERIOD_IMAGE_FAMILIES.map((family) => family.day),
  night: PERIOD_IMAGE_FAMILIES.map((family) => family.night ?? family.day)
};

const PERIOD_IMAGE_OPTIONS_BY_PART: Record<PeriodPart, PeriodImageOption[]> = {
  dawn: PERIOD_IMAGE_RESOLVE_OPTIONS_BY_PART.dawn,
  morning: PERIOD_IMAGE_RESOLVE_OPTIONS_BY_PART.morning,
  afternoon: PERIOD_IMAGE_RESOLVE_OPTIONS_BY_PART.afternoon.filter((option) => option.code !== "7"),
  night: PERIOD_IMAGE_RESOLVE_OPTIONS_BY_PART.night.filter((option) => option.code !== "7")
};

function normalizePeriodCode(value: string | undefined): string {
  return value?.trim().toUpperCase() ?? "";
}

const PERIOD_IMAGE_BY_CODE = new Map(
  PERIOD_IMAGE_FAMILIES.flatMap((family) => [family.day, family.night].filter((option): option is PeriodImageOption => Boolean(option))).map(
    (option) => [normalizePeriodCode(option.code), option] as const
  )
);

const POSITIVE_RAIN_KEYWORDS = ["chuva", "chuvisco", "temporal"] as const;

export function getPeriodImageOptions(part: PeriodPart): PeriodImageOption[] {
  return PERIOD_IMAGE_OPTIONS_BY_PART[part];
}

export function getPeriodImageOption(value: string | undefined, part: PeriodPart): PeriodImageOption | undefined {
  const normalizedCode = normalizePeriodCode(value);
  return normalizedCode ? PERIOD_IMAGE_BY_CODE.get(normalizedCode) : undefined;
}

export function requiresPositiveRainForPeriodValue(value: string | undefined, part: PeriodPart): boolean {
  const option = getPeriodImageOption(value, part);
  const searchableText = [option?.label, option?.filename, value]
    .filter((item): item is string => Boolean(item))
    .join(" ")
    .toLowerCase();

  return POSITIVE_RAIN_KEYWORDS.some((keyword) => searchableText.includes(keyword));
}

export function formatDropdownFilename(filename: string): string {
  if (filename === "EnsolaradoN") {
    return "Enluarado";
  }

  const displayName = filename.endsWith("N") ? filename.slice(0, -1) : filename;
  return displayName.replace(/-/g, " ");
}

export function resolveTone(rawName: string | undefined, part: PeriodPart): string {
  const mappedTone = getPeriodImageOption(rawName, part)?.tone;
  if (mappedTone) {
    return mappedTone;
  }

  const normalized = rawName?.toLowerCase().trim() ?? "";
  if (!normalized) {
    return "tone-neutral";
  }
  if (normalized.includes("storm") || normalized.includes("thunder")) {
    return "tone-storm";
  }
  if (normalized.includes("rain")) {
    return "tone-rain";
  }
  if (normalized.includes("clear") || normalized.includes("sun")) {
    return "tone-clear";
  }
  if (normalized.includes("wind")) {
    return "tone-wind";
  }
  if (normalized.includes("cloud") || normalized.includes("overcast")) {
    return "tone-cloud";
  }
  return /\d/.test(normalized) ? "tone-neutral" : "tone-cloud";
}
