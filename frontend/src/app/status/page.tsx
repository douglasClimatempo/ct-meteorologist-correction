import Link from "next/link";

export default function StatusPage() {
  return (
    <section className="forecast-page">
      <div className="panel">
        <p className="eyebrow">Status</p>
        <h1>Esta interface nao exibe mais o painel de backend.</h1>
        <p className="lead">
          Os containers de monitoramento visual e a navegacao de documentacao foram removidos do frontend. O fluxo
          principal segue concentrado no painel de capitais.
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
