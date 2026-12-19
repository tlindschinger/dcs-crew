DCSCrew v1.10: OH-6A copilot sounds (vol80/60/40/20 are the copies used by the volume setting)
Copied from Aircraft\UH-1H\Sounds (with vol copies): atc_*_pad, cp_500..20, cp_hovering_at, cp_lowrotor, cp_n1_high,
  cp_rotor_high, cp_sinkrate, cp_torque, fuel_*, greeting, n_thousand, w_at_target, w_kilograms, w_pounds, w_psi.
Sounds are looked up here first, then in Scripts\DCSCrew\Common\Sounds\.
------------------------------------------------------------------------------------------------
Copilot - Gemini TTS "algenib" (same voice as the UH-1H copilot and the MosquitoCrew navigator), intercom effect
  (voice_set_algenib/tts/ww2_fx2.sh, 150 ms lead-in, 0.5 s tail as the UH-1H cc_* clips):
  cp_drift_left/right/forward/back ("Drifting left." etc.), cp_skids_down ("Skids down."), cp_tot_high ("T O T high."),
  v1.11: cp_pedal_right, cp_pedal_left (v1.13: "Right pedal please, Boss." / "Left pedal please, Boss."; v1.11: "Right pedal." / "Left pedal.") (same files as Aircraft\UH-1H\Sounds),
  cp_i_have_control ("I have control."), cp_you_have_control ("You have control.") for the autopilot,
  cp_n2_low ("N two low.") - v1.12,
  cp_level_first ("Level it out a bit first, then I'll take it.") - autopilot refusal,
  cp_too_slow ("Get me above forty knots first.") - autopilot refusal
  - same wording as the UH-1H crew chief's cc_drift_* / cc_skids_down
vol80/60/40/20: linear 0.8/0.6/0.4/0.2 copies (Vorbis q5).
DCSCrew v1.29: radio read-back pieces in Common\Sounds\ (Gemini "algenib", ww2 chain): radio_tuned_to, adf_tuned_to
  (150 ms / 0.06 s), decimal (20 ms / 0.06 s), kilohertz (20 ms / 0.25 s), + vol80/60/40/20; with d_0-9:
  "Radio tuned to one two four decimal five zero", "ADF tuned to three nine five kilohertz".
