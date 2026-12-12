//! THROWAWAY SPIKE (see README.md): the rvt-dll Revit reader behind a local TCP port.
//!
//! One binary, one loopback listener. A request is one line of JSON with a `verb`; the reply is
//! one line of JSON, `{"ok": true, "result": …, "ms": n}` or `{"ok": false, "error": "…"}`.
//! Open documents live in memory only, by handle; nothing is written except the file an
//! `export` request names.
//!
//! A second, one-shot mode needs no port: `rvt-port convert IN.rvt OUT.json` writes the whole
//! model as one JSON document (`convert.rs`; the contract is
//! docs/notes/revit-convert-contract.md) and exits. Open BIM Studio's File > Open runs that.

mod convert;

use std::collections::{BTreeMap, HashMap};
use std::io::{BufRead, BufReader, Read, Write};
use std::net::{Ipv4Addr, TcpListener, TcpStream};
use std::path::{Component, Path, PathBuf};
use std::sync::atomic::{AtomicU64, Ordering};
use std::sync::{Arc, Mutex, OnceLock};
use std::time::Instant;

use rvt_model::{FieldValue, ObjectView};
use rvt_read::Document;
use serde_json::{json, Value};

const DEFAULT_PORT: u16 = 47810;
const PROTOCOL: u32 = 1;
/// The rvt-dll commit this binary is built against (Cargo.toml pins the same one).
pub(crate) const LIBRARY_REV: &str = "d055526424d6c1d8fcff9c3a72613879eaa5df1f";
/// A request line longer than this closes the connection.
const MAX_REQUEST: u64 = 1 << 20;
const MAX_DOCUMENTS: usize = 8;
const DEFAULT_LIMIT: usize = 100;
/// `batch` and `triangles` answer inline up to this many triangles; larger ones go through
/// `export`.
const MAX_INLINE_TRIANGLES: usize = 200_000;

const VERBS: &[&str] = &[
    "ping", "open", "summary", "classes", "levels", "grids", "elements", "element", "params", "typed", "triangles", "scene",
    "batch", "views", "schedules", "export", "close", "shutdown",
];
/// The typed readers of the library, by the name `typed` takes.
const TYPED: &[&str] = &[
    "levels", "walls", "floors", "ceilings", "roofs", "instances", "columns", "segments", "systems", "mep_curves", "flex",
    "railings", "rails", "stairs", "stairs_runs", "legacy_stairs", "topography", "building_pads", "wall_sweeps", "slab_edges",
    "wall_attachments", "hosted", "compound_types",
];
const EXPORT_FORMATS: &[&str] = &["rvtm", "obj", "json"];

struct Open {
    path: PathBuf,
    doc: Document,
    /// The viewer scene (all batches), meshed once on first use.
    scene: OnceLock<rvt_export::mesh::Scene>,
}

struct Server {
    docs: Mutex<HashMap<u64, Arc<Open>>>,
    next: AtomicU64,
}

type Answer = Result<Value, String>;

fn main() {
    let mut port = DEFAULT_PORT;
    let all: Vec<String> = std::env::args().skip(1).collect();
    match all.first().map(String::as_str) {
        Some("convert") => std::process::exit(convert::run(&all[1..])),
        Some("--version") => {
            println!("rvt-port {} convert-format {} rvt-dll {LIBRARY_REV}", env!("CARGO_PKG_VERSION"), convert::FORMAT_VERSION);
            return;
        }
        _ => {}
    }
    let mut args = all.into_iter();
    while let Some(a) = args.next() {
        match a.as_str() {
            "--port" => match args.next().and_then(|p| p.parse().ok()) {
                Some(p) => port = p,
                None => fail("--port needs a number (0 lets the system pick a free port)"),
            },
            "--help" | "-h" => {
                println!("usage: rvt-port [--port N]   (default {DEFAULT_PORT}; listens on 127.0.0.1 only)\n       rvt-port convert IN.rvt OUT.json\n       rvt-port --version");
                return;
            }
            other => fail(&format!("unknown argument {other:?}")),
        }
    }
    let listener = match TcpListener::bind((Ipv4Addr::LOCALHOST, port)) {
        Ok(l) => l,
        Err(e) => fail(&format!("cannot listen on 127.0.0.1:{port}: {e}")),
    };
    let bound = listener.local_addr().map(|a| a.port()).unwrap_or(port);
    // the one line a parent process waits for
    println!("rvt-port listening on 127.0.0.1:{bound}");
    let _ = std::io::stdout().flush();
    // the library reports a decoding fault as a panic in places: answered as an error, not printed
    std::panic::set_hook(Box::new(|_| {}));
    let server = Arc::new(Server { docs: Mutex::new(HashMap::new()), next: AtomicU64::new(1) });
    for stream in listener.incoming().flatten() {
        let server = server.clone();
        std::thread::spawn(move || serve(&server, stream));
    }
}

fn fail(message: &str) -> ! {
    eprintln!("rvt-port: {message}");
    std::process::exit(2);
}

/// One connection: requests answered in order until the peer closes.
fn serve(server: &Server, stream: TcpStream) {
    let Ok(mut out) = stream.try_clone() else { return };
    let mut reader = BufReader::new(stream);
    loop {
        let mut line = Vec::new();
        match reader.by_ref().take(MAX_REQUEST + 1).read_until(b'\n', &mut line) {
            Ok(0) | Err(_) => return,
            Ok(_) => {}
        }
        if line.len() as u64 > MAX_REQUEST {
            let _ = reply(&mut out, &json!({"ok": false, "error": "request line too long"}));
            return;
        }
        let text = String::from_utf8_lossy(&line);
        let text = text.trim();
        if text.is_empty() {
            continue;
        }
        let started = Instant::now();
        let request: Value = match serde_json::from_str(text) {
            Ok(v) => v,
            Err(e) => {
                if reply(&mut out, &json!({"ok": false, "error": format!("request is not JSON: {e}")})).is_err() {
                    return;
                }
                continue;
            }
        };
        let verb = request.get("verb").and_then(Value::as_str).unwrap_or_default().to_string();
        let answer = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| answer(server, &verb, &request)))
            .unwrap_or_else(|_| Err("the reader failed on this request (internal error)".into()));
        let mut message = match answer {
            Ok(result) => json!({"ok": true, "result": result}),
            Err(error) => json!({"ok": false, "error": error}),
        };
        message["ms"] = json!(started.elapsed().as_millis() as u64);
        // a client may number its requests; the number comes back unchanged
        if let Some(tag) = request.get("tag") {
            message["tag"] = tag.clone();
        }
        if reply(&mut out, &message).is_err() {
            return;
        }
        if verb == "shutdown" && message["ok"] == true {
            std::process::exit(0);
        }
    }
}

fn reply(out: &mut TcpStream, message: &Value) -> std::io::Result<()> {
    let mut text = message.to_string();
    text.push('\n');
    out.write_all(text.as_bytes())?;
    out.flush()
}

fn to_value<T: serde::Serialize>(value: T) -> Answer {
    serde_json::to_value(value).map_err(|e| e.to_string())
}

fn text<'a>(request: &'a Value, name: &str) -> Result<&'a str, String> {
    request.get(name).and_then(Value::as_str).ok_or_else(|| format!("the request needs a string \"{name}\""))
}

fn number(request: &Value, name: &str) -> Result<u64, String> {
    request.get(name).and_then(Value::as_u64).ok_or_else(|| format!("the request needs a non-negative integer \"{name}\""))
}

fn flag(request: &Value, name: &str) -> bool {
    request.get(name).and_then(Value::as_bool).unwrap_or(false)
}

/// `offset` and `limit` of a listing (limit 0 = everything).
fn page(request: &Value) -> (usize, usize) {
    let offset = request.get("offset").and_then(Value::as_u64).unwrap_or(0) as usize;
    let limit = request.get("limit").and_then(Value::as_u64).map_or(DEFAULT_LIMIT, |n| n as usize);
    (offset, if limit == 0 { usize::MAX } else { limit })
}

/// A page of a JSON array with its total.
fn paged(all: Value, request: &Value) -> Value {
    let (offset, limit) = page(request);
    match all {
        Value::Array(items) => {
            let total = items.len();
            let items: Vec<Value> = items.into_iter().skip(offset).take(limit).collect();
            json!({"total": total, "offset": offset, "items": items})
        }
        other => other,
    }
}

/// An absolute path without `..`, as every path of the protocol must be.
fn absolute(path: &str) -> Result<PathBuf, String> {
    let p = Path::new(path);
    if !p.is_absolute() {
        return Err(format!("path {path:?} is not absolute"));
    }
    if p.components().any(|c| matches!(c, Component::ParentDir)) {
        return Err(format!("path {path:?} contains \"..\""));
    }
    Ok(p.to_path_buf())
}

impl Server {
    fn open(&self, request: &Value) -> Result<Arc<Open>, String> {
        let handle = number(request, "handle")?;
        self.docs.lock().map_err(|_| "server state is poisoned")?.get(&handle).cloned().ok_or_else(|| format!("no open document with handle {handle}"))
    }
}

fn answer(server: &Server, verb: &str, request: &Value) -> Answer {
    match verb {
        "ping" => Ok(json!({
            "name": "rvt-port", "protocol": PROTOCOL, "library_rev": LIBRARY_REV,
            "verbs": VERBS, "typed": TYPED, "export_formats": EXPORT_FORMATS,
        })),
        "open" => {
            let path = absolute(text(request, "path")?)?;
            if !path.is_file() {
                return Err(format!("{} is not a file", path.display()));
            }
            if server.docs.lock().map_err(|_| "server state is poisoned")?.len() >= MAX_DOCUMENTS {
                return Err(format!("{MAX_DOCUMENTS} documents are open already; close one first"));
            }
            let doc = Document::open(&path).map_err(|e| format!("cannot read {}: {e}", path.display()))?;
            let open = Arc::new(Open { path, doc, scene: OnceLock::new() });
            let handle = server.next.fetch_add(1, Ordering::Relaxed);
            let summary = summary(&open);
            server.docs.lock().map_err(|_| "server state is poisoned")?.insert(handle, open);
            Ok(json!({"handle": handle, "summary": summary}))
        }
        "close" => {
            let handle = number(request, "handle")?;
            match server.docs.lock().map_err(|_| "server state is poisoned")?.remove(&handle) {
                Some(_) => Ok(json!({"closed": handle})),
                None => Err(format!("no open document with handle {handle}")),
            }
        }
        "shutdown" => Ok(json!({"stopping": true})),
        "" => Err("the request has no \"verb\"".into()),
        _ if VERBS.contains(&verb) => query(server.open(request)?.as_ref(), verb, request),
        other => Err(format!("unknown verb {other:?} ({})", VERBS.join(", "))),
    }
}

/// The verbs on one open document.
fn query(open: &Open, verb: &str, request: &Value) -> Answer {
    let doc = &open.doc;
    match verb {
        "summary" => Ok(summary(open)),
        "classes" => {
            doc.object_store().ok_or_else(no_objects)?;
            to_value(doc.classes())
        }
        "levels" => to_value(doc.levels()),
        "grids" => {
            doc.object_store().ok_or_else(no_objects)?;
            Ok(Value::Array(grids(doc)))
        }
        "elements" => elements(doc, request),
        "element" => {
            let id = number(request, "id")?;
            let info = doc.element(id);
            let object = if request.get("object").and_then(Value::as_bool).unwrap_or(true) { doc.object(id) } else { None };
            if info.is_none() && object.is_none() && class_of(doc, id).is_none() {
                return Err(format!("no element {id}"));
            }
            Ok(json!({"id": id, "info": info, "class": class_of(doc, id), "object": object}))
        }
        "params" => {
            let id = number(request, "id")?;
            doc.object_store().ok_or_else(no_objects)?;
            let o = doc.object(id).ok_or_else(|| format!("no object record for element {id}"))?;
            Ok(json!({"id": id, "class": o.class, "unit": "Revit internal (feet, square feet, radians)", "params": params(doc, &o)}))
        }
        "typed" => {
            let kind = text(request, "kind")?;
            Ok(paged(typed(doc, kind)?, request))
        }
        "triangles" => {
            let id = number(request, "id")?;
            let sg = doc.saved_graphics().ok_or("the file has no readable saved graphics (the library reads them for Revit 2023 and later); use \"scene\" and \"batch\"")?;
            let tris = rvt_export::saved::SavedMesher::new(sg)
                .element(id)
                .or_else(|| rvt_export::rebar::element(sg, id))
                .ok_or_else(|| format!("element {id} has no saved graphics"))?;
            if tris.len() > MAX_INLINE_TRIANGLES {
                return Err(format!("{} triangles; more than {MAX_INLINE_TRIANGLES} are not answered inline", tris.len()));
            }
            // nine numbers per triangle: model coordinates in feet, Z up, as the library gives them
            let flat: Vec<f64> = tris.iter().flatten().flatten().copied().collect();
            Ok(json!({"id": id, "unit": "ft", "up": "z", "count": tris.len(), "triangles": flat}))
        }
        "scene" => {
            let scene = scene(open);
            let batches: Vec<Value> = scene
                .batches
                .iter()
                .map(|b| json!({"name": b.name, "color": b.color, "vertices": b.positions.len() / 3, "triangles": b.indices.len() / 3, "elements": b.elements.len()}))
                .collect();
            Ok(json!({
                "unit": "m", "up": "y", "note": "view coordinates: (x, z, -y) of the model in metres",
                "bounds_min": scene.bounds_min, "bounds_max": scene.bounds_max, "levels": scene.levels, "batches": batches,
            }))
        }
        "batch" => {
            let name = text(request, "name")?;
            let scene = scene(open);
            let b = scene.batches.iter().find(|b| b.name == name).ok_or_else(|| format!("the scene has no batch {name:?}"))?;
            if b.indices.len() / 3 > MAX_INLINE_TRIANGLES {
                return Err(format!("{} triangles; more than {MAX_INLINE_TRIANGLES} are not answered inline, use \"export\"", b.indices.len() / 3));
            }
            let elements: Vec<Value> = b.elements.iter().map(|&(id, first, count)| json!({"id": id, "first_index": first, "index_count": count})).collect();
            Ok(json!({
                "name": b.name, "unit": "m", "up": "y", "color": b.color,
                "positions": b.positions, "normals": b.normals, "indices": b.indices, "elements": elements,
            }))
        }
        "views" => {
            doc.object_store().ok_or_else(no_objects)?;
            let views = if flag(request, "all") { rvt_export::views::all_views(doc) } else { rvt_export::views::views(doc) };
            Ok(paged(to_value(views)?, request))
        }
        "schedules" => {
            doc.object_store().ok_or_else(no_objects)?;
            let mut all = to_value(rvt_export::schedules::schedules(doc))?;
            // the rows on request only: they are the bulk
            if !flag(request, "rows") {
                for s in all.as_array_mut().into_iter().flatten() {
                    let n = s["rows"].as_array().map_or(0, Vec::len);
                    s["row_count"] = json!(n);
                    s.as_object_mut().map(|o| o.remove("rows"));
                }
            }
            Ok(paged(all, request))
        }
        "export" => export(open, request),
        _ => Err(format!("unknown verb {verb:?}")),
    }
}

fn no_objects() -> String {
    "the file has no readable object records (the library reads them for Revit 2023 and later)".into()
}

fn class_of(doc: &Document, id: u64) -> Option<String> {
    doc.object_store()?.class_of(id).map(str::to_string)
}

fn scene(open: &Open) -> &rvt_export::mesh::Scene {
    open.scene.get_or_init(|| rvt_export::mesh::scene(&open.doc))
}

/// Document facts, the elements per category and per schema class, and the levels.
fn summary(open: &Open) -> Value {
    let doc = &open.doc;
    let mut categories: BTreeMap<i32, usize> = BTreeMap::new();
    for e in doc.elements() {
        *categories.entry(e.category).or_default() += 1;
    }
    let mut categories: Vec<(i32, usize)> = categories.into_iter().collect();
    categories.sort_by(|a, b| b.1.cmp(&a.1).then(a.0.cmp(&b.0)));
    let categories: Vec<Value> = categories.into_iter().map(|(category, count)| json!({"category": category, "count": count})).collect();
    let info = doc.info();
    let levels: Vec<Value> = doc.levels().iter().map(|l| json!({"id": l.id, "name": l.name, "elevation_ft": l.elevation})).collect();
    json!({
        "path": open.path.display().to_string(),
        "version": info.version, "bits": info.bits, "element_count": info.element_count,
        "has_object_records": doc.object_store().is_some(),
        "class_count": doc.classes().len(),
        "levels": levels,
        "categories": categories,
    })
}

/// Elements by built-in category id or by schema class (subclasses included), a page at a time.
fn elements(doc: &Document, request: &Value) -> Answer {
    let (offset, limit) = page(request);
    let entry = |id: u64, info: Option<rvt_model::ElementInfo>| {
        json!({
            "id": id, "class": class_of(doc, id),
            "category": info.as_ref().map(|e| e.category), "bbox_ft": info.as_ref().and_then(|e| e.bbox),
            "view": info.as_ref().and_then(|e| e.view), "partition": info.as_ref().map(|e| e.partition.clone()), "chain": info.as_ref().map(|e| e.chain),
        })
    };
    if let Some(class) = request.get("class").and_then(Value::as_str) {
        doc.object_store().ok_or_else(no_objects)?;
        let ids = doc.object_ids_of_class(class);
        let items: Vec<Value> = ids.iter().skip(offset).take(limit).map(|&id| entry(id, doc.element(id))).collect();
        return Ok(json!({"class": class, "total": ids.len(), "offset": offset, "items": items}));
    }
    let category = request.get("category").and_then(Value::as_i64);
    let matching = |e: &rvt_model::ElementInfo| category.map_or(true, |c| e.category as i64 == c);
    let total = doc.elements().filter(|e| matching(e)).count();
    let items: Vec<Value> = doc.elements().filter(|e| matching(e)).skip(offset).take(limit).map(|e| entry(e.id, Some(e))).collect();
    Ok(json!({"category": category, "total": total, "offset": offset, "items": items}))
}

/// The library's own typed readers, as it serialises them (lengths in feet).
pub(crate) fn typed(doc: &Document, kind: &str) -> Answer {
    match kind {
        "levels" => to_value(doc.levels()),
        "walls" => to_value(doc.walls()),
        "floors" => to_value(doc.floors()),
        "ceilings" => to_value(doc.ceilings()),
        "roofs" => to_value(doc.roofs()),
        "instances" => to_value(doc.instances()),
        "columns" => to_value(doc.columns()),
        "segments" => to_value(doc.segments()),
        "systems" => to_value(doc.systems()),
        "mep_curves" => to_value(doc.mep_curves_by_chain().into_iter().flat_map(|c| c.2).collect::<Vec<_>>()),
        "flex" => to_value(doc.flex_by_chain().into_iter().flat_map(|c| c.2).collect::<Vec<_>>()),
        "railings" => to_value(doc.railings()),
        "rails" => to_value(doc.rails()),
        "stairs" => to_value(doc.stairs()),
        "stairs_runs" => to_value(doc.stairs_runs()),
        "legacy_stairs" => to_value(doc.legacy_stairs()),
        "topography" => to_value(doc.topography()),
        "building_pads" => to_value(doc.building_pads()),
        "wall_sweeps" => to_value(doc.wall_sweeps()),
        "slab_edges" => to_value(doc.slab_edges()),
        "wall_attachments" => to_value(doc.wall_attachments()),
        "hosted" => to_value(doc.hosted()),
        "compound_types" => to_value(doc.compound_types()),
        other => Err(format!("unknown kind {other:?} ({})", TYPED.join(", "))),
    }
}

/// The parameter values stored on an element: its four value sets (number, integer, text,
/// element id) by parameter id, with the caption and spec of project, shared and family
/// parameters (positive ids). Built-in parameters (negative ids) come without a name: the
/// library has no table of them. Computed values (length, area, volume) are not stored.
pub(crate) fn params(doc: &Document, o: &ObjectView) -> Vec<Value> {
    let mut out = Vec::new();
    let sets = [("m_pParamValueSetDouble", "number"), ("m_pParamValueSetInt", "integer"), ("m_pParamValueSetAString", "text"), ("m_pParamValueSetElementId", "element")];
    for (field, kind) in sets {
        let Some(list) = o.get(field).and_then(|v| o.deref(v)).and_then(|set| set.get("m_paramSet")).and_then(FieldValue::as_list) else { continue };
        for entry in list.iter().filter_map(FieldValue::as_object) {
            let (Some(id), Some(v)) = (entry.get("m_paramId").and_then(FieldValue::element), entry.get("m_value")) else { continue };
            let value = match kind {
                "number" => v.as_f64().map(|x| json!(x)),
                "integer" => v.as_i64().map(|x| json!(x)),
                "text" => v.as_str().map(|x| json!(x)),
                _ => v.element().map(|x| json!(x)),
            };
            let Some(value) = value else { continue };
            let mut row = json!({"param": id, "kind": kind, "value": value});
            if id > 0 {
                if let Some(def) = doc.object(id as u64) {
                    if let Some(caption) = def.path(&["m_pParamDef", "m_caption"]).and_then(FieldValue::as_str) {
                        row["name"] = json!(caption);
                    }
                    if let Some(spec) = def.path(&["m_pParamDef", "m_specTypeId", "m_typeId"]).and_then(FieldValue::as_str) {
                        row["spec"] = json!(spec);
                    }
                }
            }
            out.push(row);
        }
    }
    out
}

/// Grids through the generic object view: name and the line of the grid's vertical plane over
/// the plane's extents (feet, model coordinates). Arc grids have no plane and are left out.
pub(crate) fn grids(doc: &Document) -> Vec<Value> {
    let mut out = Vec::new();
    for id in doc.object_ids_of_class("Grid") {
        let Some(o) = doc.object(id) else { continue };
        let name = o.get("m_text").and_then(FieldValue::as_str).unwrap_or_default().to_string();
        let mut row = json!({"id": id, "name": name});
        let line = (|| {
            let plane = o.get("m_pSurface").and_then(|v| o.deref(v)).filter(|p| p.class == "Plane")?;
            let vec3 = |name: &str| -> Option<[f64; 3]> {
                let l = plane.get(name)?.as_list()?;
                Some([l.first()?.as_f64()?, l.get(1)?.as_f64()?, l.get(2)?.as_f64()?])
            };
            let (origin, x) = (vec3("m_origin")?, vec3("m_xVec")?);
            let corners = plane.get("m_Envelope")?.as_object()?.get("m_corners")?.as_list()?;
            let u = |i: usize| corners.get(i)?.as_list()?.first()?.as_f64();
            let (u0, u1) = (u(0)?, u(1)?);
            let at = |u: f64| [origin[0] + u * x[0], origin[1] + u * x[1]];
            Some((at(u0), at(u1)))
        })();
        if let Some((a, b)) = line {
            row["a_ft"] = json!(a);
            row["b_ft"] = json!(b);
        }
        out.push(row);
    }
    out
}

/// Writes one file, at exactly the path the request names.
fn export(open: &Open, request: &Value) -> Answer {
    let format = text(request, "format")?;
    if !EXPORT_FORMATS.contains(&format) {
        return Err(match format {
            "ifc" | "step" | "dxf" | "dwg" => {
                format!("rvt-export at this revision has no {format} writer: it offers triangle meshes, views and schedules only ({})", EXPORT_FORMATS.join(", "))
            }
            other => format!("unknown format {other:?} ({})", EXPORT_FORMATS.join(", ")),
        });
    }
    let out = absolute(text(request, "out")?)?;
    if out == open.path {
        return Err("the output path is the opened file".into());
    }
    if out.is_dir() {
        return Err(format!("{} is a directory", out.display()));
    }
    if !out.parent().is_some_and(Path::is_dir) {
        return Err(format!("the folder of {} does not exist", out.display()));
    }
    let overwrite = flag(request, "overwrite");
    if !overwrite && out.symlink_metadata().is_ok() {
        return Err(format!("{} exists already (pass \"overwrite\": true)", out.display()));
    }
    let doc = &open.doc;
    let bytes: Vec<u8> = match format {
        "rvtm" => rvt_export::mesh::encode(scene(open)),
        "obj" => obj(scene(open)).into_bytes(),
        _ => {
            let mut model = serde_json::Map::new();
            model.insert("info".into(), to_value(doc.info())?);
            for kind in TYPED {
                model.insert((*kind).into(), typed(doc, kind)?);
            }
            Value::Object(model).to_string().into_bytes()
        }
    };
    let mut options = std::fs::OpenOptions::new();
    options.write(true);
    if overwrite {
        options.create(true).truncate(true);
    } else {
        options.create_new(true);
    }
    let mut file = options.open(&out).map_err(|e| format!("cannot create {}: {e}", out.display()))?;
    file.write_all(&bytes).map_err(|e| format!("cannot write {}: {e}", out.display()))?;
    Ok(json!({"format": format, "out": out.display().to_string(), "bytes": bytes.len()}))
}

/// The scene as Wavefront OBJ, one object per batch, back in model axes (metres, Z up). This
/// writer is the spike's own; the library has none.
fn obj(scene: &rvt_export::mesh::Scene) -> String {
    use std::fmt::Write as _;
    let mut s = String::from("# rvt-port spike: metres, Z up\n");
    let mut base = 1u32;
    for b in &scene.batches {
        let _ = writeln!(s, "o {}", b.name.replace(char::is_whitespace, "_"));
        for p in b.positions.chunks_exact(3) {
            // view (x, z, -y) back to model (x, y, z)
            let _ = writeln!(s, "v {} {} {}", p[0], -p[2], p[1]);
        }
        for t in b.indices.chunks_exact(3) {
            let _ = writeln!(s, "f {} {} {}", base + t[0], base + t[1], base + t[2]);
        }
        base += (b.positions.len() / 3) as u32;
    }
    s
}
