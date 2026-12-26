import DailyDashboard from "@/components/DailyDashboard";

export const viewport = { themeColor: "#102b2d", viewportFit: "cover" };

export const metadata = {
  manifest: "/manifest.webmanifest",
  applicationName: "Daily",
  appleWebApp: { capable: true, title: "Daily", statusBarStyle: "default" },
  title: "Morning Brief · daily.chebakov.me",
  description:
    "A personal daily dashboard for French vocabulary, chess, mathematics, machine learning research, history, cars, and Russian poetry.",
};

export default function HomePage() {
  return (
    <div className="page-shell daily-page-shell">
      <main className="page-main daily-main">
        <DailyDashboard />
      </main>
    </div>
  );
}
