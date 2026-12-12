//! THROWAWAY SPIKE (see README.md): the one-shot mode `rvt-port convert IN.rvt OUT.json`.
//!
//! Writes the whole model as one JSON document, format `rvt-convert` version 1
//! (docs/notes/revit-convert-contract.md in the Open BIM Studio repository), and exits: 0 when
//! the file was written, 1 with one line on standard error otherwise. The output is written
//! beside its final name and renamed into place, so a reader never sees half a file.
//!
//! Everything is as the library gives it: lengths in feet, angles in radians, model axes with
//! Z up. Meshes come from the library's viewer scene (metres, Y up, single precision) and are
//! turned back to feet and Z up here, so that one unit holds for the whole document.

use std::collections::{BTreeMap, HashMap};
use std::path::Path;

use rvt_read::Document;
use serde_json::{json, Map, Value};

pub const FORMAT_VERSION: u32 = 1;
const METRES_PER_FOOT: f64 = 0.3048;

/// The typed readers whose records the document carries unchanged, by member name.
const KINDS: &[&str] = &[
    "levels", "compound_types", "walls", "floors", "ceilings", "roofs", "columns", "instances", "hosted", "stairs", "stairs_runs",
    "railings", "segments", "systems",
];

pub fn run(args: &[String]) -> i32 {
    let [input, output] = args else {
        eprintln!("rvt-port: usage: rvt-port convert IN.rvt OUT.json");
        return 2;
    };
    // the library reports a decoding fault as a panic in places: one line, not a backtrace
    std::panic::set_hook(Box::new(|_| {}));
    let done = std::panic::catch_unwind(|| convert(Path::new(input), Path::new(output)));
    match done {
        Ok(Ok(())) => 0,
        Ok(Err(message)) => {
            eprintln!("rvt-port: {message}");
            1
        }
        Err(_) => {
            eprintln!("rvt-port: the reader failed on {input} (internal error)");
            1
        }
    }
}

fn convert(input: &Path, output: &Path) -> Result<(), String> {
    if !input.is_file() {
        return Err(format!("{} is not a file", input.display()));
    }
    if output.is_dir() {
        return Err(format!("{} is a directory", output.display()));
    }
    let doc = Document::open(input).map_err(|e| format!("cannot read {}: {e}", input.display()))?;
    let text = document(&doc, input)?.to_string();
    let mut part = output.as_os_str().to_owned();
    part.push(".part");
    let part = Path::new(&part);
    std::fs::write(part, text.as_bytes()).map_err(|e| format!("cannot write {}: {e}", part.display()))?;
    std::fs::rename(part, output).map_err(|e| format!("cannot write {}: {e}", output.display()))
}

/// The whole document of the contract.
fn document(doc: &Document, input: &Path) -> Result<Value, String> {
    let info = doc.info();
    let has_objects = doc.object_store().is_some();
    let mut model = Map::new();
    model.insert("format".into(), json!("rvt-convert"));
    model.insert("version".into(), json!(FORMAT_VERSION));
    model.insert(
        "reader".into(),
        json!({"name": "rvt-port", "version": env!("CARGO_PKG_VERSION"), "library": "rvt-dll", "library_rev": crate::LIBRARY_REV}),
    );
    model.insert(
        "source".into(),
        json!({
            "file": input.file_name().map(|n| n.to_string_lossy().into_owned()),
            "revit_version": info.version, "bits": info.bits, "element_count": info.element_count,
            "has_object_records": has_objects,
        }),
    );
    model.insert("units".into(), json!({"length": "ft", "angle": "rad"}));
    for kind in KINDS {
        model.insert((*kind).into(), crate::typed(doc, kind)?);
    }
    model.insert("grids".into(), Value::Array(if has_objects { grids(doc) } else { Vec::new() }));
    model.insert("materials".into(), Value::Array(materials(doc, &model)));
    // no reader for these in the library yet: the members exist so that an importer written
    // against the contract needs no change when they are filled
    model.insert("beams".into(), json!([]));
    model.insert("rooms".into(), json!([]));
    let (elements, loose) = drawn(doc);
    let seen: std::collections::HashSet<u64> = elements.iter().filter_map(|e| e["id"].as_u64()).collect();
    model.insert("elements".into(), Value::Array(elements));
    model.insert("loose_meshes".into(), Value::Array(loose));
    // what the file holds beyond the drawn elements, per category id, so that an import report
    // can say what was left out
    let mut undrawn: BTreeMap<i32, usize> = BTreeMap::new();
    for e in doc.elements().filter(|e| !seen.contains(&e.id)) {
        *undrawn.entry(e.category).or_default() += 1;
    }
    let undrawn: Vec<Value> = undrawn.into_iter().map(|(category, count)| json!({"category": category, "count": count})).collect();
    model.insert("undrawn".into(), Value::Array(undrawn));
    Ok(Value::Object(model))
}

/// The grids of the port's `grids` verb with the end points under the contract's names.
fn grids(doc: &Document) -> Vec<Value> {
    crate::grids(doc)
        .into_iter()
        .map(|mut g| {
            if let Some(o) = g.as_object_mut() {
                if let Some(a) = o.remove("a_ft") {
                    o.insert("a".into(), a);
                }
                if let Some(b) = o.remove("b_ft") {
                    o.insert("b".into(), b);
                }
            }
            g
        })
        .collect()
}

/// The materials the compound types' layers name: id, name and colour.
fn materials(doc: &Document, model: &Map<String, Value>) -> Vec<Value> {
    let mut ids: Vec<i64> = Vec::new();
    for t in model.get("compound_types").and_then(Value::as_array).into_iter().flatten() {
        for layer in t["layers"].as_array().into_iter().flatten() {
            if let Some(id) = layer["material"].as_i64() {
                if id > 0 && !ids.contains(&id) {
                    ids.push(id);
                }
            }
        }
    }
    ids.sort_unstable();
    let mut props = rvt_export::props::Props::new(doc);
    ids.into_iter()
        .filter_map(|id| {
            let m = props.material(id)?;
            Some(json!({"id": id, "name": m.name, "rgb": m.rgb}))
        })
        .collect()
}

/// The elements the viewer scene draws, each with its mesh, the facts of the element table,
/// the scene's properties (class, type, family, level, materials) and its stored parameters;
/// and the batches the scene draws without saying which element is where.
fn drawn(doc: &Document) -> (Vec<Value>, Vec<Value>) {
    let scene = rvt_export::mesh::scene(doc);
    let has_objects = doc.object_store().is_some();
    // view (x, z, -y) in metres back to model (x, y, z) in feet
    let point = |p: &[f32]| [p[0] as f64 / METRES_PER_FOOT, -(p[2] as f64) / METRES_PER_FOOT, p[1] as f64 / METRES_PER_FOOT];
    let mut order: Vec<u64> = Vec::new();
    let mut found: HashMap<u64, Value> = HashMap::new();
    let mut loose = Vec::new();
    for batch in &scene.batches {
        if batch.elements.is_empty() {
            if batch.indices.is_empty() {
                continue;
            }
            let points: Vec<f64> = batch.positions.chunks_exact(3).flat_map(point).collect();
            loose.push(json!({"name": batch.name, "mesh": {"points": points, "triangles": batch.indices}}));
            continue;
        }
        let props: HashMap<u64, &str> = batch.props.iter().map(|(id, text)| (*id, text.as_str())).collect();
        for &(id, first, count) in &batch.elements {
            let (first, count) = (first as usize, count as usize);
            let Some(indices) = batch.indices.get(first..first + count) else { continue };
            let entry = found.entry(id).or_insert_with(|| {
                order.push(id);
                let info = doc.element(id);
                let mut e = json!({
                    "id": id, "category_name": batch.name,
                    "category": info.as_ref().map(|i| i.category), "bbox": info.as_ref().and_then(|i| i.bbox),
                    "mesh": {"points": [], "triangles": []},
                });
                if let Some(p) = props.get(&id).and_then(|text| serde_json::from_str::<Value>(text).ok()) {
                    e["props"] = p;
                }
                if has_objects {
                    if let Some(o) = doc.object(id) {
                        e["class"] = json!(o.class);
                        e["params"] = Value::Array(crate::params(doc, &o));
                    }
                }
                e
            });
            // the element's own points, numbered from where its earlier parts ended
            let mesh = entry["mesh"].as_object_mut().expect("made above");
            let base = mesh["points"].as_array().map_or(0, Vec::len) / 3;
            let mut local: HashMap<u32, usize> = HashMap::new();
            let mut points = Vec::new();
            let mut triangles = Vec::new();
            for &i in indices {
                let Some(p) = batch.positions.get(i as usize * 3..i as usize * 3 + 3) else { continue };
                let n = *local.entry(i).or_insert_with(|| {
                    points.extend(point(p).map(|v| json!(v)));
                    base + points.len() / 3 - 1
                });
                triangles.push(json!(n));
            }
            mesh["points"].as_array_mut().expect("made above").extend(points);
            mesh["triangles"].as_array_mut().expect("made above").extend(triangles);
        }
    }
    let elements = order.into_iter().filter_map(|id| found.remove(&id)).collect();
    (elements, loose)
}
