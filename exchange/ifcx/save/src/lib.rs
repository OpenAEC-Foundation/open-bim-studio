// SPDX-License-Identifier: MPL-2.0
//! Adapter for the OpenAEC save library. Studio supplies its own projections.
//! The opened and current bytes are always passed intact to ifcx-save.
use serde_json::{json, Value};

const PREFIX: &str = "https://github.com/OpenAEC-Foundation/ifcx-schema/releases/download/v";
type Prepared = Result<Option<(String, String)>, String>;

fn parse(text: &str) -> Result<Value, String> {
    let v: Value =
        serde_json::from_str(text.trim_start_matches('\u{feff}')).map_err(|e| e.to_string())?;
    if !v["data"].is_array() || !v["header"].is_object() {
        return Err("Missing IFCX header or data".into());
    }
    Ok(v)
}

// A second export of the same model can have a different file id and
// two new timestamps. Do not treat generated values as simultaneous edits.
fn align_export_fields(base: &mut Value, ours: &Value) {
    for key in ["timestamp", "id"] {
        base["header"][key] = ours["header"][key].clone();
    }
    let pointer = "/attributes/openaec::project::metadata/modifiedAt";
    for node in base["data"].as_array_mut().unwrap() {
        if node.pointer(pointer).is_none() {
            continue;
        }
        if let Some(value) = ours["data"]
            .as_array()
            .unwrap()
            .iter()
            .find(|other| other["path"] == node["path"])
            .and_then(|other| other.pointer(pointer))
        {
            *node.pointer_mut(pointer).unwrap() = value.clone();
        }
    }
}

fn schema_uri(model: &Value) -> Result<Option<&str>, String> {
    let mut found = None;
    for entry in model["imports"].as_array().into_iter().flatten() {
        if let Some(uri) = entry["uri"].as_str().filter(|s| s.starts_with(PREFIX)) {
            if found.is_some() || !uri.ends_with("/openaec.ifcx") {
                return Err("Ambiguous OpenAEC schema import".into());
            }
            found = Some(uri);
        }
    }
    Ok(found)
}

fn prepare(opened: &str, mut base: Value, mut ours: Value, current: &str, copy: bool) -> Prepared {
    let timestamp = base["header"]["timestamp"].take();
    align_export_fields(&mut base, &ours);
    if base == ours {
        return Ok(None);
    }
    // A real edit does update header.timestamp. ifcx-save explicitly
    // treats that field as the time of the last successful save.
    base["header"]["timestamp"] = timestamp;
    let source = parse(opened)?;
    let disk = parse(current)?;
    let old = schema_uri(&source)?;
    let new = schema_uri(&ours)?.ok_or("Missing Studio schema import")?;
    let version = ours["header"]["openaecSchema"]
        .as_str()
        .filter(|value| !value.is_empty())
        .ok_or("Missing header.openaecSchema")?;
    if new != format!("{PREFIX}{version}/openaec.ifcx") {
        return Err("header.openaecSchema does not match the OpenAEC schema import".into());
    }
    let disk_schema = schema_uri(&disk)?;
    if disk_schema != old && disk_schema != Some(new) {
        return Err("Another application changed the schema import".into());
    }
    // Only migrate Studio's schema reference. Leave every unrelated import
    // to the library, including ones the Studio writer does not emit.
    if old != Some(new) {
        if source["imports"]
            .as_array()
            .into_iter()
            .flatten()
            .any(|entry| {
                old.is_some()
                    && entry["uri"].as_str() == old
                    && entry.as_object().is_some_and(|o| o.len() > 1)
            })
        {
            return Err("Cannot migrate an annotated schema import without loss".into());
        }
        let target = new.to_owned();
        base["imports"] = Value::Array(old.into_iter().map(|uri| json!({"uri":uri})).collect());
        ours["imports"] = json!([{"uri":target}]);
    }
    base["header"]["openaecSchema"] = source["header"]["openaecSchema"].clone();
    let local = ifcx_save::save(opened, &base, &ours).map_err(|e| e.to_string())?;
    let output = if copy || opened == current {
        local.clone()
    } else {
        ifcx_save::save_onto(current, opened, &base, &ours, &[]).map_err(|e| e.to_string())?
    };
    let written = parse(&output)?;
    if written["header"]["openaecSchema"] != ours["header"]["openaecSchema"]
        || schema_uri(&written)? != schema_uri(&ours)?
    {
        return Err("Failed to synchronise the OpenAEC schema".into());
    }
    // The local snapshot must exclude concurrent edits not seen in Studio.
    Ok(Some((output, local)))
}

// The editor fetches two UTF-8 strings on the same thread, before its next
// save. No allocator-owned pointer crosses the compiler/runtime boundary.
thread_local! {
    static OUTPUT: std::cell::RefCell<[String; 2]> = std::cell::RefCell::default();
}

#[repr(C)]
pub struct Text {
    bytes: *const u8,
    size: i64,
}

/// # Safety
/// Caller supplies four readable byte ranges for the duration of this call.
#[no_mangle]
pub unsafe extern "C" fn obs_prepare_v1(inputs: *const Text, copy: i64) -> i64 {
    let result = std::panic::catch_unwind(|| -> Prepared {
        let inputs = std::slice::from_raw_parts(inputs, 4);
        let text = |i: usize| {
            let item = &inputs[i];
            if item.size <= 0 || item.bytes.is_null() {
                return Err("Missing IFCX contents".to_string());
            }
            std::str::from_utf8(std::slice::from_raw_parts(item.bytes, item.size as usize))
                .map_err(|e| e.to_string())
        };
        prepare(
            text(0)?,
            parse(text(1)?)?,
            parse(text(2)?)?,
            text(3)?,
            copy != 0,
        )
    })
    .unwrap_or_else(|_| Err("IFCX save failed".into()));
    let (status, data) = match result {
        Err(error) => (-1, [error, String::new()]),
        Ok(None) => (0, Default::default()),
        Ok(Some((disk, own))) => (1, [disk, own]),
    };
    OUTPUT.with(|output| output.replace(data));
    status
}

/// # Safety
/// For a nonzero capacity, destination must be writable for that many bytes.
#[no_mangle]
pub unsafe extern "C" fn obs_take_v1(index: i64, dest: *mut u8, capacity: i64) -> i64 {
    OUTPUT.with(|output| {
        let mut data = output.borrow_mut();
        let Some(value) = data.get_mut(index as usize) else {
            return -1;
        };
        let size = value.len() as i64;
        if capacity == 0 {
            return size;
        }
        if dest.is_null() || size != capacity {
            return -1;
        }
        std::ptr::copy_nonoverlapping(value.as_ptr(), dest, value.len());
        *value = String::new();
        size
    })
}

#[cfg(test)]
mod tests {
    mod peers;

    use super::*;
    use serde_json::json;

    fn sample() -> (String, Value, Value) {
        let base = json!({"header":{"openaecSchema":"2026.52.1","timestamp":"today","id":"original"},
            "imports":[{"uri":format!("{PREFIX}2026.52.1/openaec.ifcx")}],
            "data":[{"path":"p","attributes":{"wall":{"height":3},"openaec::project::metadata":{"modifiedAt":"today"}}}]});
        let mut ours = base.clone();
        ours["header"]["timestamp"] = json!("tomorrow");
        ours["header"]["id"] = json!("new path");
        ours["data"][0]["attributes"]["openaec::project::metadata"]["modifiedAt"] =
            json!("tomorrow");
        let opened = base.to_string().replace("2026.52.1", "2026.52.0").replacen(
            '{',
            "{\"foreign\":0.12345678901234567890123,",
            1,
        );
        (opened, base, ours)
    }
    #[test]
    fn unchanged_old_file_stays_byte_exact() {
        let (opened, base, ours) = sample();
        assert_eq!(prepare(&opened, base, ours, &opened, false).unwrap(), None);
    }
    #[test]
    fn changed_file_keeps_foreign_fields_and_upgrade_is_paired() {
        let (opened, base, mut ours) = sample();
        ours["data"][0]["attributes"]["wall"]["height"] = json!(4);
        let current = opened.replace("\"foreign\":", "\"extra\":1.50,\"foreign\":");
        let (disk, next) = prepare(&opened, base, ours, &current, false)
            .unwrap()
            .unwrap();
        assert!(disk.contains("0.12345678901234567890123") && disk.contains("1.50"));
        assert!(!next.contains("extra"));
        assert_eq!(disk.matches("2026.52.1").count(), 2);
        assert!(!disk.contains("2026.52.0"));
        assert_eq!(
            parse(&disk).unwrap()["data"][0]["attributes"]["wall"]["height"],
            4
        );
    }
    #[test]
    fn simultaneous_edits_are_refused() {
        let (opened, base, mut ours) = sample();
        ours["data"][0]["attributes"]["wall"]["height"] = json!(4);
        let other = opened.replace("\"height\":3", "\"height\":5");
        assert!(prepare(&opened, base, ours, &other, false)
            .unwrap_err()
            .contains("wall"));
    }
    #[test]
    fn concurrent_export_clocks_do_not_create_conflicts() {
        let (opened, base, mut ours) = sample();
        ours["data"][0]["attributes"]["wall"]["height"] = json!(4);
        let current = opened
            .replace("original", "colleague")
            .replace("today", "noon");
        let (disk, _) = prepare(&opened, base, ours, &current, false)
            .unwrap()
            .unwrap();
        assert_eq!(parse(&disk).unwrap()["header"]["id"], "colleague");
    }
    #[test]
    fn migrate_unversioned_without_dropping_other_imports() {
        let (_, base, mut ours) = sample();
        let mut old = base.clone();
        old["imports"] = json!([{"uri":"https://example.org/a.ifcx","integrity":"keep"}]);
        old["header"]
            .as_object_mut()
            .unwrap()
            .remove("openaecSchema");
        let opened = old.to_string();
        ours["data"][0]["attributes"]["wall"]["height"] = json!(4);
        let (disk, _) = prepare(&opened, base, ours, &opened, false)
            .unwrap()
            .unwrap();
        assert!(disk.contains("keep"));
        assert_eq!(disk.matches("2026.52.1").count(), 2);
    }

    #[test]
    fn inconsistent_export_version_is_rejected_before_save_or_copy() {
        let (opened, base, mut ours) = sample();
        ours["data"][0]["attributes"]["wall"]["height"] = json!(4);
        for bad in [json!("2026.52.0"), json!(""), Value::Null] {
            ours["header"]["openaecSchema"] = bad;
            for copy in [false, true] {
                assert!(prepare(&opened, base.clone(), ours.clone(), &opened, copy)
                    .unwrap_err()
                    .contains("header.openaecSchema"));
            }
        }
    }

    #[test]
    fn second_edit_keeps_remote_fields_and_still_detects_a_clash() {
        let (opened, base, mut ours) = sample();
        let other = opened.replace("\"foreign\":", "\"office\":1.50,\"foreign\":");
        ours["data"][0]["attributes"]["wall"]["height"] = json!(4);
        let (saved, snapshot) = prepare(&opened, base, ours.clone(), &other, false)
            .unwrap()
            .unwrap();
        let mut next = ours.clone();
        next["data"][0]["attributes"]["wall"]["height"] = json!(5);
        let (again, _) = prepare(&snapshot, ours.clone(), next.clone(), &saved, false)
            .unwrap()
            .unwrap();
        assert!(again.contains("1.50"));
        assert!(again.contains("0.12345678901234567890123"));
        assert_eq!(
            parse(&again).unwrap()["data"][0]["attributes"]["wall"]["height"],
            5
        );
        let mut colleague = ours.clone();
        colleague["data"][0]["attributes"]["wall"]["height"] = json!(6);
        let (competing, _) = prepare(&saved, ours.clone(), colleague, &saved, false)
            .unwrap()
            .unwrap();
        assert_ne!(saved, competing);
        assert!(prepare(&snapshot, ours, next, &competing, false)
            .unwrap_err()
            .contains("wall"));
    }
}
