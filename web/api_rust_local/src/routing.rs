#[derive(Debug, Clone)]
pub struct Stop {
    pub id: String,
    pub district: String,
    pub lat: f64,
    pub lon: f64,
    pub fill_percentage: f64,
}

/// Distance en km entre deux coordonnées GPS (formule de Haversine)
fn haversine_km(lat1: f64, lon1: f64, lat2: f64, lon2: f64) -> f64 {
    let r = 6371.0;
    let dlat = (lat2 - lat1).to_radians();
    let dlon = (lon2 - lon1).to_radians();
    let a = (dlat / 2.0).sin().powi(2)
        + lat1.to_radians().cos() * lat2.to_radians().cos() * (dlon / 2.0).sin().powi(2);
    2.0 * r * a.sqrt().asin()
}

/// Algorithme du plus proche voisin depuis un point de départ (dépôt)
pub fn optimize_route(start_lat: f64, start_lon: f64, mut stops: Vec<Stop>) -> (Vec<Stop>, f64) {
    let mut route = Vec::new();
    let mut current_lat = start_lat;
    let mut current_lon = start_lon;
    let mut total_km = 0.0;

    while !stops.is_empty() {
        let (best_idx, best_dist) = stops
            .iter()
            .enumerate()
            .map(|(i, s)| (i, haversine_km(current_lat, current_lon, s.lat, s.lon)))
            .min_by(|a, b| a.1.partial_cmp(&b.1).unwrap())
            .unwrap();

        let next = stops.remove(best_idx);
        total_km += best_dist;
        current_lat = next.lat;
        current_lon = next.lon;
        route.push(next);
    }

    (route, total_km)
}
