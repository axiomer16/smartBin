import { useEffect, useRef } from "react";
// Composants de la carte fournis par react-leaflet
// useMap permet d'accéder à la carte pour la zoomer
import { MapContainer, TileLayer, CircleMarker, Popup, useMap } from "react-leaflet";

// Lit les paramètres de l'URL (ex : /carte?conteneur=0042)
import { useSearchParams } from "react-router-dom";

// Nos données de test
import { conteneurs } from "../data/mockData";

// Choisit la couleur du point selon le taux de remplissage
function couleur(taux) {
  if (taux >= 80) return "red"; // presque plein : urgent
  if (taux >= 50) return "orange"; // à surveiller
  return "green"; // pas de souci
}

// Un cercle de conteneur.
// Si "selectionne" est vrai : la carte zoome dessus et ouvre sa bulle
function Cercle({ c, selectionne }) {
  const map = useMap(); // accès à la carte
  const ref = useRef(null); // accès au cercle pour ouvrir sa bulle

  useEffect(() => {
    if (selectionne) {
      map.setView([c.lat, c.lng], 16); // zoom sur le conteneur
      // petit délai pour que le cercle soit bien affiché avant d'ouvrir la bulle
      const t = setTimeout(() => ref.current?.openPopup(), 300);
      return () => clearTimeout(t);
    }
  }, [selectionne, c, map]);

  return (
    <CircleMarker
      ref={ref}
      center={[c.lat, c.lng]} // position du conteneur
      radius={10} // taille du cercle
      pathOptions={{ color: couleur(c.remplissage) }}
    >
      {/* Bulle qui s'ouvre au clic sur le cercle */}
      <Popup>
        Conteneur {c.id}
        <br /> {c.adresse} , {c.quartier} <br />
        Remplissage : {c.remplissage}%
      </Popup>
    </CircleMarker>
  );
}

// hauteur = paramètre (props) pour pouvoir changer la taille de la carte
export default function MapView({ hauteur = "100%" }) {
  // Récupère l'id dans l'URL : /carte?conteneur=0042 -> "0042"
  const [params] = useSearchParams();
  const idSelectionne = params.get("conteneur"); // texte, plus de Number()

  return (
    <MapContainer
      center={[48.8566, 2.3522]} // point central de la carte [latitude, longitude]
      zoom={12} // niveau de zoom
      style={{ height: hauteur, width: "100%" }} // la carte DOIT avoir une hauteur
    >
      {/* Le fond de carte (images OpenStreetMap) */}
      <TileLayer
        attribution="&copy; OpenStreetMap"
        url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
      />

      {/* Un cercle coloré pour chaque conteneur */}
      {conteneurs.map((c) => (
        <Cercle
          key={c.id}
          c={c}
          selectionne={String(c.id) === idSelectionne}
        />
      ))}
    </MapContainer>
  );
}