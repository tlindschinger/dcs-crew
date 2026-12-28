DCSCrew v1.00: the Navigator voice set, atc_* and ref_* clips are shared with the UH-1H and live in
Scripts\DCSCrew\Common\Sounds\ (included in the DCSCrew zip, no separate download). This folder keeps the
Mosquito's own volume copies (vol80/60/40/20), which are looked up before Common\Sounds\volNN.
Sounds are looked up here first, then in Common\Sounds\. The notes below are from MosquitoCrew.
------------------------------------------------------------------------------------------------
Copy the Navigator .ogg files into this folder (MosquitoCrew_voice_algenib.zip has the full set, including the
.cue files and the vol80/vol60/vol40/vol20 copies used by the volume setting - unzip it into Saved Games\DCS\).
Optional: greeting.ogg plays when you enter a Mosquito.
v0.32: the six reference-altitude callouts (ref_*.ogg and their volNN copies) come with the mod zip.

atc_*.ogg (v0.34): radar-vector controller (female, Gemini TTS voice "gacrux"), with
vol80/60/40/20 copies. Played as pieces: atc_vectors, runway digits, atc_qfe, digits,
atc_millibars, atc_turn_left/right or atc_fly_heading, heading digits, atc_intercept,
atc_descend, atc_climb, atc_final + runway digits + atc_complete, atc_off.

radio_warming_up.ogg: Navigator (Gemini TTS "algenib", ww2 intercom chain, 150 ms lead-in, 0.5 s tail), "Radio is warming
up, stand-by.", with vol80/60/40/20 copies.

r1155_tuned_to.ogg (DCSCrew v1.29): Navigator (Gemini TTS "algenib", ww2 intercom chain, 150 ms lead-in, 0.06 s tail),
"R eleven fifty-five tuned to", with vol80/60/40/20 copies; followed by the Common d_* digits, decimal and kilohertz.

br_*.ogg, w_degrees.ogg (DCSCrew v1.48): Navigator (ElevenLabs "George", eleven_v4, intercom chain, -17.5 LUFS),
bomb-run track calls with vol80/60/40/20 copies: br_on_target, br_slightly_left / right ("Come slightly left /
right."), br_come_left / right + the d_* / n_* number + w_degrees ("Come left nine degrees").

t1154_tuning, br_hit_about, w_metres_from_target, br_direct_hit, br_missed_km (DCSCrew v1.49): Navigator (George,
eleven_v4, intercom chain, -17.5 LUFS) with vol copies: "Tuning the T eleven fifty-four, stand by."; the stick
impact call "Looks like we hit about" + number + "metres from the target."; "Looks like a direct hit!";
"Looks like we missed by over a kilometre."

v1.51 (Toni, 25 Dec: the Navigator / copilot too quiet in the cockpit): made louder with
tools/voice/boost_clips.sh - compressor (threshold -30 dB, ratio 4), gain to -11.5 LUFS (one-word clips +5 dB),
limiter at -1.8 dBFS; ends at about -13 LUFS (was -17.5). Vol copies remade.

v1.51 (Toni, 26 Dec): George's new / re-taken clips - bombs_away, r1155_tuning, t1154_tuning and the 16 engine limit
calls (port_ / starboard_ coolant_high, coolant_over, oil_temp_high, oil_temp_over, oil_press_low, overspeed,
overboost, combat_5min): make_clips.sh (150 ms / 0.5 s, -17.5 LUFS) then boost_clips.sh (about -12.5 LUFS).
