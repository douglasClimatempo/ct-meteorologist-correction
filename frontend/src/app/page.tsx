import { CapitalsForecastBoard } from "@/components/capitals-forecast-board";

export default function HomePage() {
  return (
    <div className="forecast-page">
      <section className="forecast-hero forecast-hero-banner" aria-hidden="true" />

      <CapitalsForecastBoard />
    </div>
  );
}
