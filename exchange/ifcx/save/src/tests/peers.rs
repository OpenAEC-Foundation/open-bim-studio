// SPDX-License-Identifier: MPL-2.0
//! Simulate two editors saving against the same starting revision.
use super::*;

fn peer_data() -> (String, Value) {
    let (_, mut model, _) = sample();
    model["data"].as_array_mut().unwrap().push(json!({
        "path":"wall-existing","attributes":{"wall":{"height":8}}
    }));
    let opened = model
        .to_string()
        .replacen('{', "{\"extra\":1.2300000000000000000001,", 1);
    (opened, model)
}

#[test]
fn unrelated_walls_converge_in_both_save_orders() {
    let (original, base) = peer_data();
    for first in [0usize, 1] {
        let mut left = base.clone();
        let mut right = base.clone();
        left["data"][first]["attributes"]["wall"]["height"] = json!(4 + first);
        right["data"][1 - first]["attributes"]["wall"]["height"] = json!(4 + (1 - first));
        let (now, _) = prepare(&original, base.clone(), left, &original, false)
            .unwrap()
            .unwrap();
        let (out, _) = prepare(&original, base.clone(), right, &now, false)
            .unwrap()
            .unwrap();
        let data = parse(&out).unwrap();
        assert_eq!(data["data"][0]["attributes"]["wall"]["height"], 4);
        assert_eq!(data["data"][1]["attributes"]["wall"]["height"], 5);
        assert!(out.contains("1.2300000000000000000001"));
    }
}

#[test]
fn deleting_while_editing_cannot_silently_win() {
    let (original, base) = peer_data();
    let mut left = base.clone();
    let mut right = base.clone();
    left["data"].as_array_mut().unwrap().remove(1);
    right["data"][1]["attributes"]["wall"]["height"] = json!(6);
    for (one, two) in [(&left, &right), (&right, &left)] {
        let (now, _) = prepare(&original, base.clone(), one.clone(), &original, false)
            .unwrap()
            .unwrap();
        let reason = prepare(&original, base.clone(), two.clone(), &now, false).unwrap_err();
        assert!(reason.contains("wall-existing"), "{reason}");
    }
}

#[test]
fn same_new_path_is_not_shared_identity() {
    let (original, base) = peer_data();
    let mut left = base.clone();
    let mut right = base.clone();
    for (doc, h) in [(&mut left, 3), (&mut right, 8)] {
        doc["data"]
            .as_array_mut()
            .unwrap()
            .push(json!({"path":"wall-added","attributes":{"wall":{"height":h}}}));
    }
    let (now, _) = prepare(&original, base.clone(), left, &original, false)
        .unwrap()
        .unwrap();
    let reason = prepare(&original, base.clone(), right, &now, false).unwrap_err();
    assert!(reason.contains("wall-added"), "{reason}");
}
