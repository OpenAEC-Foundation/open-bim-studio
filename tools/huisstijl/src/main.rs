// SPDX-License-Identifier: MPL-2.0
use openaec_huisstijl::{clear_active, default_root, open_folder};
fn main() -> Result<(), String> {
    let args: Vec<_> = std::env::args_os().skip(1).collect();
    let root = default_root();
    match args.as_slice() {
        [flag, folder] if flag == "--folder" => {
            open_folder(&root, folder.as_ref())?;
            Ok(())
        }
        [flag] if flag == "--clear" => clear_active(&root),
        _ => Err("Usage: studio-style --folder <directory> | --clear".into()),
    }
}
