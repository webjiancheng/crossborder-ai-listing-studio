import { PlaceholderStatusCard } from "./components/PlaceholderStatusCard";
import { ArchitecturePage } from "./pages/ArchitecturePage";

export default function App() {
  return (
    <main style={{ fontFamily: "sans-serif", padding: "24px" }}>
      <ArchitecturePage />
      <PlaceholderStatusCard />
    </main>
  );
}
