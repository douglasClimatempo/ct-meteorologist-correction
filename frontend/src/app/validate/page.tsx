"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import { ForecastValidationBoard } from "@/components/forecast-validation-board";
import { postApiJson } from "@/lib/api";
import {
  loadValidationSnapshot,
  type ForecastExportResponse,
  type ForecastValidationSnapshot
} from "@/lib/forecast-data";

type ExportState =
  | { phase: "idle" }
  | { phase: "submitting" }
  | { phase: "success"; result: ForecastExportResponse }
  | { phase: "error"; message: string };

export default function ValidatePage() {
  const [snapshot, setSnapshot] = useState<ForecastValidationSnapshot | null | undefined>(undefined);
  const [exportState, setExportState] = useState<ExportState>({ phase: "idle" });

  useEffect(() => {
    setSnapshot(loadValidationSnapshot());
  }, []);

  async function handleExport() {
    const latestSnapshot = loadValidationSnapshot();
    if (!latestSnapshot) {
      setExportState({ phase: "error", message: "Nenhuma validacao salva para enviar." });
      return;
    }

    setExportState({ phase: "submitting" });
    try {
      const result = await postApiJson<ForecastExportResponse>("/api/v1/weather/export", latestSnapshot);
      setExportState({ phase: "success", result });
    } catch (error) {
      setExportState({
        phase: "error",
        message: error instanceof Error ? error.message : "Nao foi possivel salvar o arquivo JSON."
      });
    }
  }

  if (snapshot === undefined) {
    return (
      <section className="forecast-page">
        <div className="panel">
          <p className="eyebrow">Validacao</p>
          <h1>Carregando validacao...</h1>
        </div>
      </section>
    );
  }

  if (!snapshot) {
    return (
      <section className="forecast-page">
        <div className="panel">
          <p className="eyebrow">Validacao</p>
          <h1>Nenhuma validacao disponivel</h1>
          <p className="lead">
            Volte ao painel principal, ajuste os dados e clique em `Validar` para gerar uma versao somente leitura.
          </p>
          <div className="cta-row">
            <Link className="button button-primary" href="/">
              Voltar ao painel
            </Link>
          </div>
        </div>
      </section>
    );
  }

  return (
    <div className="forecast-page">
      <section className="forecast-hero forecast-hero-banner">
        <div className="forecast-hero-banner-content forecast-hero-banner-content-actions">
          <Link className="button button-secondary" href="/">
            Voltar para edicao
          </Link>
        </div>
      </section>

      <ForecastValidationBoard snapshot={snapshot} />

      <section className="page-action-row">
        {exportState.phase === "error" ? (
          <p className="board-action-error" role="alert">
            {exportState.message}
          </p>
        ) : null}
        {exportState.phase === "success" ? (
          <p className="board-action-success" role="status">
            {`Arquivo ${exportState.result.file_name} salvo em ${exportState.result.file_path}.`}
          </p>
        ) : null}
        <button
          className="button button-primary"
          type="button"
          disabled={exportState.phase === "submitting"}
          onClick={handleExport}
        >
          {exportState.phase === "submitting" ? "Enviando..." : "Enviar Dados"}
        </button>
      </section>
    </div>
  );
}
