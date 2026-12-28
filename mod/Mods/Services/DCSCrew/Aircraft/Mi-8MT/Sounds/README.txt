DCSCrew v1.08: Mi-8MTV2 crew sounds (all included; vol80/60/40/20 are the copies used by the volume setting)
Sounds are looked up here first, then in Scripts\DCSCrew\Common\Sounds\. This folder holds a full Mi-8 set,
so the Mi-8 copilot does not fall back to the Huey/Mosquito voice for numbers and word pieces.
------------------------------------------------------------------------------------------------

Copilot - Azure TTS ru-RU-DmitryNeural, reading Cyrillic respellings of the English lines (English with a
  Russian accent), intercom effect:
  greeting, fuel_low, fuel_short, fuel_calc, w_at_target ("On arrival"), w_pounds, w_kilograms, n_thousand,
  cp_500/300/200/100/50, cp_20 ("Twenty", metric radar-altitude call), cp_sinkrate, cp_lowrotor, cp_rotor_high, cp_pedal_right ("Right pedal."), cp_pedal_left,
  cp_egt_high_left/right, cp_n1_high_left/right, cp_engine_low_left/right, cp_hovering_at, cp_hovering,
  ref_200/500/1000_above/below, ref_100m/300m_above/below ("One hundred metres above"), taking_fire, we_hit, Turn Left/Right for Track,
  bandit_1-12 (+ _high/_low), d_0-9, n_10-19, n_20-90, n_hundred,
  w_and, w_point, w_epr, w_percent, w_psi, w_steer, w_range, w_kilometre(s), w_mile(s), w_fuel,
  w_endurance, w_hour(s), w_minute(s), w_minute(s)_to_run
Flight engineer - Azure TTS ru-RU-Lev:MAI-Voice-2.1, Cyrillic respellings, -3 dB before the effect:
  fe_drift_left/right/forward/back, fe_wheels_down,
  fe_fuel_270 ("Fuel, two hundred seventy litres." - 270 L fuel warning light, v1.20)
ATC - copied unchanged from Aircraft\UH-1H\Sounds (Azure en-GB-AdaMultilingualNeural):
  atc_vectors_pad, atc_final_pad

Effect: the same WW2 intercom chain as the other DCSCrew voices (voice_set_algenib/tts/ww2_fx2.sh).
  Lead-in/tail: 150 ms / 0.25 s for phrases; 20 ms / 0.25 s for cp_500..50, cp_20, n_thousand, w_pounds, w_kilograms,
  w_at_target; 20 ms / 0.06 s for number and word pieces; greeting 350 ms / 0.4 s.
  Levels about -15.3 to -18.5 LUFS (cp_n1_high_left -19.1), close to the UH-1H range.
vol80/60/40/20: linear 0.8/0.6/0.4/0.2 copies (Vorbis q5).
DCSCrew v1.29: copilot (Dmitry, Cyrillic respellings, same chain, ZERO60) radio read-back pieces: radio_tuned_to
  ("Radio tuned to", 150 ms / 0.06 s), adf_tuned_to ("A D F tuned to", 150 ms / 0.06 s), decimal (20 ms / 0.06 s),
  kilohertz (20 ms / 0.25 s), with vol80/60/40/20 copies. Spoken with d_0-9: "Radio tuned to one two four decimal five zero".
v1.47 (Toni, 22 Dec): NEW CREW VOICES - ElevenLabs, model eleven_multilingual_v2 (keeps the Russian accent; eleven_v4
  lost it). Copilot "Alexey - Podcast with Russian accent" (voice sb6hIJZu1Cu9UKHIMUdc), 129 clips from
  tools/voice/mi8/lines_mi8_copilot.txt - replaces the Azure Dmitry clips and adds the Mi-8's own copies of the shared
  clips (numbers, word pieces, bandit, reference altitude, radio read-back). Flight engineer "Lev Professional EN"
  (voice c4SXHtM2HtgFXyqxb5Yp), the 6 fe_* clips from lines_mi8_engineer.txt - replaces the Azure Lev clips.
  atc_*_pad unchanged (ATC voice). Chain: make_clips.sh + intercom_chain.sh, TARGET_LUFS=-17.5 MAX_BOOST_DB=12
  (fe_drift_back, cp_pedal_right, we_hit also COMPRESS=1); lead-in / tail as the Gazelle (Ryan) set, plus w_point
  20 ms / 0.06 s, w_epr / w_psi 20 ms / 0.25 s, cp_hovering / cp_hovering_at / cp_lowrotor 150 ms / 0.06 s.

v1.51 (Toni, 25 Dec: the Navigator / copilot too quiet in the cockpit): made louder with
tools/voice/boost_clips.sh - compressor (threshold -30 dB, ratio 4), gain to -11.5 LUFS (one-word clips +5 dB),
limiter at -1.8 dBFS; ends at about -13 LUFS (was -17.5). Vol copies remade.
