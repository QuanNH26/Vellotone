//! Where things live on the PC.

use std::{path::{Path, PathBuf}, sync::Mutex, time::SystemTime};

fn env(name: &str, fallback: &str) -> PathBuf { std::env::var_os(name).map(PathBuf::from).unwrap_or_else(|| fallback.into()) }

pub fn eapo() -> PathBuf { env("ProgramW6432", r"C:\Program Files").join("EqualizerAPO") }
pub fn eapo_config() -> PathBuf { eapo().join("config") }
/// Our part of the Equalizer APO configuration. The app writes here without administrator rights.
pub fn ours() -> PathBuf { eapo_config().join("Vellotone") }
pub fn config_file() -> PathBuf { ours().join("vellotone.txt") }
/// Plug-ins stay outside `ours`, in a folder only administrators can write to: they are loaded into the audio service.
pub fn vst() -> PathBuf { eapo_config().join("VST") }
pub fn helper_dir() -> PathBuf { env("ProgramW6432", r"C:\Program Files").join("Vellotone") }
pub fn helper_exe() -> PathBuf { helper_dir().join("vellotone-helper.exe") }
/// In a folder only administrators can write to, so no other program can answer in the helper's name.
pub fn report() -> PathBuf { helper_dir().join("helper.json") }
/// Settings and activity log of this user. (The app itself is in %LOCALAPPDATA%\Vellotone.)
pub fn data() -> PathBuf { env("APPDATA", r"C:\").join("Vellotone") }

pub fn eapo_installed() -> bool { eapo().join("EqualizerAPO.dll").exists() }

/// The sound engine has this plug-in as this version of the app brings it. An update can change a plug-in without changing its name, and
/// new settings sound wrong in the old one, so the content counts. VellotoneLink.dll differs with every build: there, being there is enough.
pub fn plugin_in_place(name: &str) -> bool {
    let shipped = std::env::current_exe().map(|p| p.with_file_name("sound").join(name)).unwrap_or_default();
    up_to_date(&vst().join(name), &shipped, name == crate::render::LINK)
}
fn up_to_date(installed: &Path, shipped: &Path, any: bool) -> bool {
    static SAME: Mutex<Vec<(PathBuf, u64, SystemTime)>> = Mutex::new(vec![]);     // this is asked often, the files are read once
    let Ok(m) = std::fs::metadata(installed) else { return false };
    if any || !shipped.exists() { return true }
    let now = (installed.to_path_buf(), m.len(), m.modified().unwrap_or(SystemTime::UNIX_EPOCH));
    let mut same = SAME.lock().unwrap();
    if same.contains(&now) { return true }
    let ok = matches!((std::fs::read(installed), std::fs::read(shipped)), (Ok(a), Ok(b)) if a == b);
    if ok { same.retain(|s| s.0 != now.0); same.push(now) }
    ok
}

/// Equalizer APO reads our file (setup has run).
pub fn configured() -> bool {
    let text = std::fs::read(eapo_config().join("config.txt")).map(|b| String::from_utf8_lossy(&b).into_owned()).unwrap_or_default();
    text.lines().any(|l| l.trim().eq_ignore_ascii_case(r"Include: Vellotone\vellotone.txt")) && ours().is_dir()
}

/// 7.1 impulse responses: the user's own measurement when there is one, else the set that ships with the app.
/// Returns (44.1 kHz file, 48 kHz file, level correction in dB).
pub fn hrir() -> (String, String, f32) {
    let own = eapo_config().join("soundmode");
    let (a, b) = (own.join("sur_dolby_movie_44.wav"), own.join("sur_dolby_movie_48.wav"));
    if a.exists() && b.exists() { return (a.display().to_string(), b.display().to_string(), 12.0) }
    ("kemar_44.wav".into(), "kemar_48.wav".into(), 0.0)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_plugin_of_an_earlier_version_is_not_up_to_date() {
        let d = std::env::temp_dir().join(format!("vellotone-{}", std::process::id()));
        std::fs::create_dir_all(&d).unwrap();
        let (new, old) = (d.join("new.dll"), d.join("old.dll"));
        std::fs::write(&new, "version 2").unwrap();
        assert!(!up_to_date(&old, &new, false) && !up_to_date(&old, &new, true));
        std::fs::write(&old, "version 1").unwrap();
        assert!(!up_to_date(&old, &new, false) && up_to_date(&old, &new, true));
        std::fs::write(&old, "version 2").unwrap();
        assert!(up_to_date(&old, &new, false) && up_to_date(&old, &new, false));
        std::fs::write(&old, "version 1, again").unwrap();
        assert!(!up_to_date(&old, &new, false));
        std::fs::remove_dir_all(&d).unwrap();
    }
}
