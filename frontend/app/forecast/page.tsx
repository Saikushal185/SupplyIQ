import { ForecastPageClient } from "@/components/pages/ForecastPageClient";

export default function ForecastPage() {
  return (
    <>
      <a className="inline-block underline mb-4" href="/forecast/evaluation">
        Review historical forecasts and monitoring replay
      </a>
      <ForecastPageClient />
    </>
  );
}
