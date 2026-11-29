// formatIds.js
// Usage : node formatIds.js src/data/tous.geojson src/data/tous_ids.geojson
import fs from "fs";

const entree = process.argv[2] || "src/data/tous.geojson";
const sortie = process.argv[3] || entree; // par défaut, écrase le fichier

const geo = JSON.parse(fs.readFileSync(entree, "utf-8"));

if (geo.features.length > 9999) {
  console.error("Plus de 9999 points : 4 chiffres ne suffisent pas.");
  process.exit(1);
}

geo.features.forEach((feature, index) => {
  // padStart ajoute des zéros devant : 1 -> "0001"
  feature.properties.id = String(index + 1).padStart(4, "0");
});

fs.writeFileSync(sortie, JSON.stringify(geo));
console.log(`${geo.features.length} id reformatés -> ${sortie}`);