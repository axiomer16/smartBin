// On importe le fichier GeoJSON (Vite sait lire le .geojson/.json)
import fusion from "./tous_ids.geojson?raw";

// ?raw donne du texte : on le transforme en objet JavaScript
const geo = JSON.parse(fusion);

// Remplissage simulé (stable) : même id => même pourcentage à chaque chargement
// À SUPPRIMER quand tes capteurs IoT donneront la vraie valeur
function remplissageSimule(id) {
  return (Number(id) * 37) % 100;
}
/*
export const conteneurs = [
  { id: 1, quartier: "Centre", lat: 48.8566, lng: 2.3522, remplissage: 85 },
  { id: 2, quartier: "Nord", lat: 48.8700, lng: 2.3600, remplissage: 40 },
  { id: 3, quartier: "Sud", lat: 48.8400, lng: 2.3400, remplissage: 92 },
  { id: 4, quartier: "Est", lat: 48.8550, lng: 2.3800, remplissage: 15 },
  { id: 5, quartier: "Ouest", lat: 48.8580, lng: 2.3200, remplissage: 60 },
];*/

// On transforme chaque "feature" du GeoJSON en objet conteneur simple
export const conteneurs = geo.features.map((f) => ({
  id: f.properties.id,
  adresse: f.properties.adr,
  quartier: f.properties.arrdt,
  lat: f.geometry.coordinates[1], // le GeoJSON donne [lng, lat] : on inverse
  lng: f.geometry.coordinates[0],
  remplissage: remplissageSimule(f.properties.id),
}));

export const camions = [
  { id: 1, nom: "Camion A", statut: "En service" },
  { id: 2, nom: "Camion B", statut: "Disponible" },
  { id: 3, nom: "Camion C", statut: "En maintenance" },
];

export const equipe = [
  { id: 1, nom: "Karim Benali", email: "karim@smartwaste.fr", role: "eboueur", id_camion: 3 },
  { id: 2, nom: "Julie Martin", email: "julie@smartwaste.fr", role: "eboueur", id_camion: 2},
];

export const tournees = [
  {
    id: 1,
    nom: "Tournée Centre",
    etat: "En cours",
    debut: "2026-11-28 08:00",
    fin: "2026-11-28 12:00",
    eboueur: "Karim Benali",
    id_camion: 3,
    arrets: [1, 2, 3],
  },
  {
    id: 2,
    nom: "Tournée Ouest",
    etat: "Prévue",
    debut: "2026-11-29 08:00",
    fin: "2026-11-29 11:30",
    eboueur: "Julie Martin",
    id_camion: 2,
    arrets: [5, 4],
  },
  {
    id: 3,
    nom: "Tournée Sud",
    etat: "Terminée",
    debut: "2026-11-27 08:00",
    fin: "2026-11-27 11:00",
    eboueur: "Karim Benali",
    id_camion: 3,
    arrets: [3],
  },
];