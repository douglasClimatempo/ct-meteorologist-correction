"use client";

import { useEffect } from "react";

type AppErrorProps = {
  error: Error & { digest?: string };
  reset: () => void;
};

export default function AppError({ error, reset }: AppErrorProps) {
  useEffect(() => {
    console.error("Unhandled application error", error);
  }, [error]);

  return (
    <section className="forecast-page">
      <div className="panel">
        <p className="eyebrow">Erro de Aplicacao</p>
        <h1>O frontend encontrou um erro ao renderizar esta pagina.</h1>
        <p className="lead">{error.message || "Erro sem mensagem fornecida pelo runtime."}</p>
        {error.digest ? <p className="lead">Digest: {error.digest}</p> : null}
        {error.stack ? (
          <pre className="code-panel" style={{ whiteSpace: "pre-wrap", overflowX: "auto" }}>
            {error.stack}
          </pre>
        ) : null}
        <div className="cta-row">
          <button className="button button-primary" type="button" onClick={reset}>
            Tentar novamente
          </button>
        </div>
      </div>
    </section>
  );
}
