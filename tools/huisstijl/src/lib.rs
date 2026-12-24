// SPDX-License-Identifier: MPL-2.0

// The active choice belongs to the desktop user. The editor reads one
// immutable snapshot per session. No credentials enter this interface.
use serde_yaml::Value;
use std::{
    fs,
    io::Read,
    path::{Component, Path},
    sync::OnceLock,
};

#[derive(Default)]
struct Style {
    color: i64,
    logo: Vec<u8>,
    font: Vec<u8>,
    name: String,
}

fn asset(root: &Path, file: &str, limit: u64) -> Option<Vec<u8>> {
    if !Path::new(file)
        .components()
        .all(|c| matches!(c, Component::Normal(_)))
        || file.contains(':')
    {
        return None;
    }
    let path = root.join(file).canonicalize().ok()?;
    if !path.starts_with(root) || !path.is_file() {
        return None;
    }
    let mut bytes = Vec::new();
    fs::File::open(path)
        .ok()?
        .take(limit + 1)
        .read_to_end(&mut bytes)
        .ok()?;
    (bytes.len() as u64 <= limit).then_some(bytes)
}

fn font_name(bytes: &[u8]) -> Option<String> {
    use ttf_parser::{name_id, Face, Permissions};
    let face = Face::parse(bytes, 0).ok()?;
    if matches!(face.permissions(), None | Some(Permissions::Restricted))
        || !face.is_subsetting_allowed()
        || !face.is_outline_embedding_allowed()
        || face.tables().glyf.is_none()
        || face.is_variable()
        || bytes.starts_with(b"ttcf")
    {
        return None;
    }
    face.names()
        .into_iter()
        .filter(|n| n.name_id == name_id::POST_SCRIPT_NAME)
        .filter_map(|n| n.to_string())
        .find(|s| {
            !s.is_empty()
                && s.len() <= 63
                && s.bytes()
                    .all(|c| c.is_ascii_alphanumeric() || b"-_.".contains(&c))
        })
}

impl Style {
    fn read(root: &Path) -> Self {
        Self::load(root).unwrap_or_default()
    }
    fn load(root: &Path) -> Option<Self> {
        let selected = openaec_huisstijl::active(root)?;
        let dir = selected.dir.canonicalize().ok()?;
        let brand: Value = serde_yaml::from_slice(&asset(&dir, "brand.yaml", 1024 * 1024)?).ok()?;
        let mut style = Self {
            color: selected
                .summary
                .color("primary")
                .and_then(|v| v.strip_prefix('#'))
                .filter(|v| v.len() == 6)
                .and_then(|v| i64::from_str_radix(v, 16).ok())
                .filter(|v| *v >= 0)
                .unwrap_or_default(),
            ..Self::default()
        };
        for variant in ["main", "main_hires", "symbol", "dark", "tagline"] {
            if let Some(data) = brand["logos"][variant]
                .as_str()
                .and_then(|v| asset(&dir, v, 2 * 1024 * 1024))
            {
                if data.starts_with(b"\x89PNG\r\n\x1a\n")
                    && data.len() >= 24
                    && [16, 20].iter().all(|i| {
                        (1..=4096)
                            .contains(&u32::from_be_bytes(data[*i..*i + 4].try_into().unwrap()))
                    })
                {
                    style.logo = data;
                    break;
                }
            }
        }
        if let Some(path) = brand["fonts"]["body"]
            .as_str()
            .and_then(|f| brand["font_files"][f].as_str())
        {
            if let Some(data) = asset(&dir, path, 16 * 1024 * 1024) {
                if let Some(name) = font_name(&data) {
                    style.font = data;
                    style.name = name
                }
            }
        }
        Some(style)
    }
}

/// Read the frame colour (0), PNG bytes (1), font (2) or PDF name (3).
/// # Safety
/// A non-null buffer must be writable for the supplied capacity.
#[no_mangle]
pub unsafe extern "C" fn obs_style_v1(slot: i64, buf: *mut u8, cap: i64) -> i64 {
    static ACTIVE: OnceLock<Style> = OnceLock::new();
    let style = ACTIVE.get_or_init(|| {
        std::panic::catch_unwind(|| Style::read(&openaec_huisstijl::default_root()))
            .unwrap_or_default()
    });
    let data: &[u8] = match slot {
        0 => return style.color,
        1 => &style.logo,
        2 => &style.font,
        3 => style.name.as_bytes(),
        _ => return 0,
    };
    if !buf.is_null() {
        if cap < data.len() as i64 {
            return 0;
        }
        unsafe { std::ptr::copy_nonoverlapping(data.as_ptr(), buf, data.len()) }
    }
    data.len() as i64
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::fs;

    #[test]
    fn cached_trade_name_without_account_details() {
        let root = std::env::temp_dir().join(format!("studio-tenant-{}", std::process::id()));
        fs::create_dir(&root).unwrap();
        let source = openaec_huisstijl::Source::new("example.invalid", "unused");
        let fixture = serde_yaml::from_str(
            r##"{
            "schema": "huisstijl/1",
            "merk": {"naam":"Example", "slug":"test"},
            "handelsnaam":{"naam":"Example"},
            "kleuren":{"primary":{"hex":"#15689a"}}
        }"##,
        )
        .unwrap();
        let cached = openaec_huisstijl::install(&source, &fixture, &root).unwrap();
        openaec_huisstijl::set_active(&root, &cached).unwrap();
        let style = Style::read(&root);
        assert_eq!(style.color, 0x15689a);
        assert!(style.logo.is_empty() && style.font.is_empty());
        fs::remove_dir_all(root).unwrap();
    }

    #[test]
    fn shared_folder_is_read_only_and_an_absent_choice_uses_defaults() {
        let root = std::env::temp_dir().join(format!("studio-style-{}", std::process::id()));
        let folder = root.join("company");
        fs::create_dir(&root).unwrap();
        fs::create_dir(&folder).unwrap();
        let data = "brand:\n  name: Test\ncolors:\n  primary: '#126acF'\nlogos:\n  main: '../outside.png'\n";
        fs::write(folder.join("brand.yaml"), data).unwrap();
        fs::write(root.join("outside.png"), b"outside").unwrap();
        assert_eq!(Style::read(&root).color, 0);
        openaec_huisstijl::open_folder(&root, &folder).unwrap();
        let choice = fs::read(root.join("actief.json")).unwrap();
        let style = Style::read(&root);
        assert_eq!(style.color, 0x126acf);
        assert!(style.logo.is_empty());
        assert!(asset(&folder.canonicalize().unwrap(), "../outside.png", 256).is_none());
        assert_eq!(fs::read(root.join("actief.json")).unwrap(), choice);
        fs::write(folder.join("brand.yaml"), "broken: [").unwrap();
        assert_eq!(Style::read(&root).color, 0);
        fs::remove_dir_all(root).unwrap();
    }
}
