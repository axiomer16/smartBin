import MapView from "../components/MapView";

export default function CartePage() {
  return (
    <div>
      <h2>Carte</h2>
      {/* 70vh = 70% de la hauteur de l'écran : la carte est grande */}
      <div style={{ height: "70vh" }}>
        <MapView />
      </div>
    </div>
  );
}