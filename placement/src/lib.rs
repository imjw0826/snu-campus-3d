mod ground;
mod regions;
mod routes;
mod solids;

use wasm_bindgen::prelude::*;

struct Outline<'a> {
    points: &'a [f64],
    radius: f64,
    bounds: [f64; 4],
}

// Each record starts with point count and clearance (metres), then x,z pairs.
// Keep slices of the input so the index needs only one allocation per layer.
fn outlines(mut data: &[f64]) -> Vec<Outline<'_>> {
    let mut result = Vec::new();
    while data.len() >= 2 {
        let count = data[0] as usize;
        let radius = data[1];
        data = &data[2..];
        if count > data.len() / 2 {
            break;
        }
        let (points, rest) = data.split_at(count * 2);
        data = rest;
        if count < 2 {
            continue;
        }
        let mut bounds = [points[0], points[1], points[0], points[1]];
        for p in points.chunks_exact(2) {
            bounds[0] = bounds[0].min(p[0]);
            bounds[1] = bounds[1].min(p[1]);
            bounds[2] = bounds[2].max(p[0]);
            bounds[3] = bounds[3].max(p[1]);
        }
        result.push(Outline {
            points,
            radius,
            bounds,
        });
    }
    result
}

impl Outline<'_> {
    fn blocks(&self, x: f64, z: f64, polygon: bool) -> bool {
        let [left, top, right, bottom] = self.bounds;
        let r = self.radius;
        if x < left - r || x > right + r || z < top - r || z > bottom + r {
            return false;
        }
        let mut inside = false;
        let mut a = &self.points[self.points.len() - 2..];
        for (i, b) in self.points.chunks_exact(2).enumerate() {
            let dx = b[0] - a[0];
            let dz = b[1] - a[1];
            if polygon && (a[1] > z) != (b[1] > z) && x < a[0] + dx * (z - a[1]) / dz {
                inside = !inside;
            }
            // Map footprints include the closing point. Roads are open.
            if i > 0 && r > 0.0 {
                let len2 = dx * dx + dz * dz;
                let t = if len2 == 0.0 {
                    0.0
                } else {
                    (((x - a[0]) * dx + (z - a[1]) * dz) / len2).clamp(0.0, 1.0)
                };
                let ex = x - a[0] - t * dx;
                let ez = z - a[1] - t * dz;
                if ex * ex + ez * ez < r * r {
                    return true;
                }
            }
            a = b;
        }
        inside
    }
}

#[wasm_bindgen]
pub fn place_trees(
    candidates: &[f64],
    campus: &[f64],
    buildings: &[f64],
    roads: &[f64],
    limit: usize,
) -> Vec<f64> {
    let boundaries = outlines(campus);
    let footprints = outlines(buildings);
    let paths = outlines(roads);
    let mut accepted: Vec<f64> = Vec::new();
    for p in candidates.chunks_exact(2) {
        if accepted.len() / 2 >= limit {
            break;
        }
        let (x, z) = (p[0], p[1]);
        if !boundaries.iter().any(|o| o.blocks(x, z, true))
            || footprints.iter().any(|o| o.blocks(x, z, true))
            || paths.iter().any(|o| o.blocks(x, z, false))
            || accepted
                .chunks_exact(2)
                .any(|q| (x - q[0]).powi(2) + (z - q[1]).powi(2) < 121.0)
        {
            continue;
        }
        accepted.extend_from_slice(p);
    }
    accepted
}
