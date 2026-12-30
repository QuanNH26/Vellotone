//! Text of `config\Vellotone\vellotone.txt`, the only Equalizer APO file the app writes while it runs. Equalizer APO reloads it by itself.
//! Every device that has sound modes on gets its own block, so plugging in other headphones needs no rewrite.

use crate::modes::find;

pub struct Target<'a> {
    pub guid: &'a str,
    pub profile: &'a str,
    pub tone: &'a str,
}

/// 7.1: the virtual cable that apps play to, and the two impulse response files (44.1 and 48 kHz, 14 channels).
pub struct Surround<'a> {
    pub cable: &'a str,
    pub hrir44: &'a str,
    pub hrir48: &'a str,
    pub gain_db: f32,
}

/// The plug-in made by `app/link`.
pub const LINK: &str = "VellotoneLink.dll";
/// Compressors and limiter of LSP Plugins, made by `app/lsp`.
pub const LSP: &str = "VellotoneLSP.dll";
/// The leveler made by `lab/soundmode/native`.
const LEVELER: &str = "MemLeveler.dll";
/// Everything the configuration may load. The helper puts these into Equalizer APO's plug-in folder.
pub const PLUGINS: [&str; 3] = [LEVELER, LSP, LINK];
const SURROUND: &str = include_str!("surround71.txt");

fn block(out: &mut String, guid: &str, lines: impl IntoIterator<Item = String>) {
    out.push_str(&format!("If: sizeof(regexSearch(\"{guid}\", tolower(deviceGuid))) > 0\n"));
    for l in lines {
        out.push_str("  ");
        out.push_str(&l);
        out.push('\n');
    }
    out.push_str("EndIf:\n");
}

/// `targets` is empty while sound modes are off or the original sound is being compared.
/// `link`: the virtual cable, whenever it is ready. What it plays is handed to the app there, with or without 7.1.
pub fn config(targets: &[Target], surround: Option<&Surround>, link: Option<&str>, vst_dir: &str) -> String {
    let mut out = String::from("# Written by Vellotone. Changes made here are lost; use the app.\n");
    for t in targets {
        let guid = t.guid.to_lowercase();
        if !is_guid(&guid) { continue }
        let m = find(t.profile, t.tone);
        out.push_str(&format!("# {} {}\n", m.profile, m.tone));
        block(&mut out, &guid, std::iter::once("Channel: L R".to_string()).chain(m.lines(vst_dir)));
    }
    if let Some(s) = surround.filter(|s| is_guid(&s.cable.to_lowercase())) {
        out.push_str("# 7.1 surround\n");
        block(&mut out, &s.cable.to_lowercase(), SURROUND.lines().map(str::trim_end).filter(|l| !l.is_empty() && !l.trim_start().starts_with('#')).map(|l| {
            l.replace("sur_dolby_movie_48.wav", s.hrir48).replace("sur_dolby_movie_44.wav", s.hrir44)
                .replace("Preamp: 12 dB", &format!("Preamp: {} dB", s.gain_db))
                .replace("C:\\Program Files\\EqualizerAPO\\config\\VST", vst_dir)
        }));
    }
    // by name: "all" would include the channels the surround part adds for itself
    if let Some(g) = link.map(str::to_lowercase).filter(|g| is_guid(g)) {
        out.push_str("# to the app, which plays it on the headphones\n");
        block(&mut out, &g, ["Channel: L R C SUB RL RR SL SR".to_string(), format!("VSTPlugin: Library \"{vst_dir}\\{LINK}\"")]);
    }
    out
}

/// The plug-ins that a configuration written by `config` loads.
pub fn plugins_in(text: &str) -> Vec<&'static str> { PLUGINS.into_iter().filter(|p| text.contains(&format!("\\{p}\""))).collect() }

/// What to write while some of these plug-ins are `missing` (after an update, before permission is given). `hold`: nothing, so that the
/// configuration of the earlier version keeps playing. Else the text without them: what the user changed takes effect, just more simply.
pub fn playable(text: &str, missing: &[&str], hold: bool) -> Option<String> {
    if missing.is_empty() { return Some(text.into()) }
    if hold { return None }
    let mut missing = missing.to_vec();
    if missing.contains(&LSP) { missing.push(LEVELER) }      // it makes quiet sound louder and relies on the limiter behind it
    Some(text.lines().filter(|l| !missing.iter().any(|p| l.contains(&format!("\\{p}\"")))).map(|l| format!("{l}\n")).collect())
}

pub fn is_guid(s: &str) -> bool {
    s.len() == 36 && s.bytes().enumerate().all(|(i, b)| if matches!(i, 8 | 13 | 18 | 23) { b == b'-' } else { b.is_ascii_digit() || (b'a'..=b'f').contains(&b) })
}

#[cfg(test)]
mod tests {
    use super::*;
    const G: &str = "15bf11d1-a811-48d1-af75-65c106b07f8d";

    #[test]
    fn one_block_per_device() {
        let t = |tone| Target { guid: G, profile: "music", tone };
        let s = config(&[t("Warm"), t("Balanced")], None, None, "V:");
        assert_eq!(s.matches("If: sizeof").count(), 2);
        assert_eq!(s.matches("EndIf:").count(), 2);
        assert!(s.contains("Library \"V:\\VellotoneLSP.dll\""));
        assert!(!config(&[], None, None, "V:").contains("If:"));
    }

    #[test]
    fn every_plugin_ships() {
        let sur = Surround { cable: G, hrir44: "a44.wav", hrir48: "a48.wav", gain_db: 0.0 };
        assert_eq!(plugins_in(&config(&[], Some(&sur), Some(G), "V:")), [LSP, LINK]);
        for m in crate::modes::MODES {
            let s = config(&[Target { guid: G, profile: m.profile, tone: m.tone }], None, None, "V:");
            let used = s.matches("VSTPlugin: Library \"").count();
            assert_eq!(used, PLUGINS.iter().map(|p| s.matches(&format!("Library \"V:\\{p}\" ")).count()).sum::<usize>(), "{} {}", m.profile, m.tone);
        }
    }

    #[test]
    fn changes_reach_the_engine_without_a_missing_plugin() {
        const H: &str = "25bf11d1-a811-48d1-af75-65c106b07f8d";
        let t = |guid| Target { guid, profile: "music", tone: "Balanced" };
        let (both, one) = (config(&[t(G), t(H)], None, None, "V:"), config(&[t(G)], None, None, "V:"));
        assert_eq!(playable(&both, &[], false).as_deref(), Some(both.as_str()));
        assert_eq!(playable(&both, &[LSP], true), None);
        assert_eq!(plugins_in(&playable(&one, &[LEVELER], false).unwrap()), [LSP]);
        let s = playable(&one, &[LSP], false).unwrap();      // never the leveler without the limiter behind it
        assert!(s.contains(G) && !s.contains(H) && s.contains("GraphicEQ:") && plugins_in(&s).is_empty());
        assert_eq!(s.matches("If:").count(), 2 * s.matches("EndIf:").count());
        let sur = Surround { cable: G, hrir44: "a44.wav", hrir48: "a48.wav", gain_db: 0.0 };
        let s = playable(&config(&[], Some(&sur), Some(G), "V:"), &[LSP], false).unwrap();
        assert!(s.contains("Convolution: a48.wav") && plugins_in(&s) == [LINK]);
    }

    #[test]
    fn surround_uses_the_given_files() {
        let s = config(&[], Some(&Surround { cable: G, hrir44: "a44.wav", hrir48: "a48.wav", gain_db: 0.0 }), None, "V:");
        assert!(s.contains("Convolution: a48.wav") && s.contains("Convolution: a44.wav") && s.contains("Preamp: 0 dB"));
        assert!(!s.contains("sur_dolby") && !s.contains("Program Files"));
        assert_eq!(s.matches("If:").count() - s.matches("EndIf:").count(), 3);
    }

    #[test]
    fn the_cable_always_ends_in_the_link() {
        let sur = Surround { cable: G, hrir44: "a44.wav", hrir48: "a48.wav", gain_db: 0.0 };
        for s in [config(&[], None, Some(G), "V:"), config(&[], Some(&sur), Some(G), "V:")] { assert!(s.trim_end().ends_with("Channel: L R C SUB RL RR SL SR\n  VSTPlugin: Library \"V:\\VellotoneLink.dll\"\nEndIf:")) }
        assert!(!config(&[], None, Some("no guid"), "V:").contains("If:"));
    }

    #[test]
    fn text_that_is_not_a_guid_never_reaches_the_config() {
        assert!(!is_guid("15bf11d1-a811-48d1-af75-65c106b07f8\""));
        assert!(!config(&[Target { guid: "x\") > 0", profile: "music", tone: "Warm" }], None, None, "V:").contains("If:"));
    }
}
