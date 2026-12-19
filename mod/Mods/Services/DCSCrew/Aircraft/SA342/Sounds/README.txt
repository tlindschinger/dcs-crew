DCSCrew Gazelle project: SA342 Gazelle copilot sounds (vol80/60/40/20 are the copies used by the volume setting)
Copied unchanged from Aircraft\OH-6A\Sounds (same copilot voice, Gemini TTS "algenib", intercom effect; the
words are the same): atc_*_pad, cp_500..20, cp_drift_left/right/forward/back, cp_hovering_at, cp_skids_down,
cp_sinkrate, cp_torque, cp_lowrotor, cp_rotor_high, cp_pedal_left/right, cp_i_have_control ("I have control."),
cp_you_have_control ("You have control.") for the hover hold, cp_level_first ("Level it out a bit first, then
I'll take it.") for a hover-hold / Level Flt refusal, cp_too_slow ("Get me above forty knots first.", v1.32: the
Level Flt 40 kt refusal, knots with crewLevelMinEngageKt 40 only), fuel_*, greeting, n_thousand, w_at_target, w_kilograms, w_pounds.
Not copied (the words don't fit the Gazelle): cp_n1_high ("N one high" - the Gazelle's is NG: text only),
cp_tot_high ("T O T high" - the Gazelle's is T4: text only), cp_n2_low (no N2 gauge), w_psi, we_hit (v1.36: "We're hit" works through the mission bridge, text only - the OH-6A has no we_hit clip either).
v1.32 new clips (same copilot voice and chain as the OH-6A: Gemini TTS "algenib", voice_set_algenib/tts/ww2_fx2.sh,
150 ms lead-in, 0.5 s tail; vol80/60/40/20 copies linear 0.8/0.6/0.4/0.2, Vorbis q5):
  cp_magbrake_off.ogg  "Turning off the magnetic brake."  (played after cp_i_have_control at an engage that switched FMAG off)
  cp_magbrake_on.ogg   "Magnetic brake is back on."       (played after cp_you_have_control when the handback, or a decline
                                                           after the probe, switched it back on)
v1.33 hover clips (Toni, 15 Dec; same voice, chain, lead-in/tail and vol copies as cp_magbrake_off/on):
  cp_turning_left.ogg   "Turning left."
  cp_turning_right.ogg  "Turning right."
  cp_moving_up.ogg      "Moving up."
  cp_moving_down.ogg    "Moving down."
  cp_hands_off.ogg      "Boss, I have control. Hands off the controls please."
  cp_low_limit_5ft.ogg  "Five feet is as low as I go. You land it."
  cp_low_limit.ogg      "That's as low as I go. You land it."  (generic: metric display or a changed limit)
v1.35 NADIR to Current clips (Nav\SA342Nadir.lua; same voice, chain, lead-in/tail and vol copies):
  cp_nadir_set.ogg         "NADIR waypoint nine set."  (no numbers; the text has the point and coordinates)
  cp_nadir_not_aligned.ogg "NADIR not aligned."
  cp_nadir_off.ogg         "The NADIR is off."  (mode ARRET or brightness at OFF)
  cp_no_current_point.ogg  "No current point. Select a direct-to marker, direct-to waypoint or divert first."
  cp_nadir_check.ogg       "NADIR entry doesn't match. Check it."  (the readback differs from the point)
v1.37 clip (Toni; same voice, chain, lead-in/tail and vol copies):
  cp_stabilize_please.ogg  "Stabilize it for me please, Boss."  (hover request declined: steady it first)
New Gazelle phrases are text only for now (a French accent was not easy: ASSUMED the OH-6A voice is fine).
Sounds are looked up here first, then in Mods\Services\DCSCrew\Common\Sounds\.
