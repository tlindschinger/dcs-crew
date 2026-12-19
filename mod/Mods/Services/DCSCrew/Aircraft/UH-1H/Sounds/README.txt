DCSCrew v1.00: clips reused from MosquitoCrew (d_*, n_*, w_*, bandit_*, taking_fire, ref_*, atc_*, Turn
Left/Right for Track) are in Scripts\DCSCrew\Common\Sounds\ (with the vol copies only the UH-1H had);
this folder keeps the UH-1H-only clips and the UH-1H volume copies that differ from the Mosquito's.
DCSCrew v1.09: Common\Sounds\volNN also has copies of the atc_* and ref_* clips (taken from this folder's
  volNN) so the Mi-8 gets them too; the copies here and in the Mosquito folder are still looked up first.
Sounds are looked up here first, then in Common\Sounds\. The notes below are from HueyCrew.
------------------------------------------------------------------------------------------------
HueyCrew v0.01 sounds (all included; vol80/60/40/20 are the copies used by the volume setting)

Copilot - Gemini TTS "algenib" (same voice as the MosquitoCrew navigator), intercom effect:
  reused from MosquitoCrew: Turn Left/Right for Track, d_0-9, n_10-90, n_hundred, w_* word pieces,
    bandit_*, taking_fire, ref_* (reference altitude)
  new: greeting, fuel_low, fuel_short, fuel_calc, w_at_target ("On arrival"), w_pounds, n_thousand,
    cp_500/300/200/100/50, cp_sinkrate, cp_torque, cp_egt_high, cp_n1_high, cp_rotor_high,
    cp_lowrotor_305/300/295/290/285, cp_lowrotor, cp_engine_low
Crew chief - Gemini TTS "orus": cc_drift_left/right/forward/back, cc_skids_down
ATC - Azure en-GB-AdaMultilingualNeural: atc_* from MosquitoCrew v0.40, new atc_vectors_pad
  ("Vectors for a three mile final, landing direction") and atc_final_pad ("Three miles final, landing direction")
DCSCrew v1.09: w_kilograms (Gemini "algenib", same treatment as w_pounds) for the metric units setting.
DCSCrew v1.09: cp_20 ("Twenty", algenib, as cp_50) for the metric radar-altitude calls; ref_100m/300m_above/below
  ("One hundred metres above" etc., algenib, as the ref_* clips) for metric reference altitude, in Common\Sounds\.
DCSCrew v1.11: cp_pedal_right, cp_pedal_left for the sideslip calls (v1.13: "Right pedal please, Boss." / "Left pedal please, Boss."; v1.11: "Right pedal." / "Left pedal.") (algenib, as cp_n1_high:
  150 ms lead-in, 0.5 s tail); also copied to Aircraft\OH-6A\Sounds.
DCSCrew v1.23: atc_millimetres ("millimetres.", Azure en-GB-AdaMultilingualNeural, trimmed at -35 dB, ww2_fx2.sh lead 20 ms,
  tail 0.25 s, as atc_millibars) for the QFE in mmHg, in Common\Sounds\ with vol80/60/40/20 copies (x0.8/0.6/0.4/0.2).
DCSCrew v1.29: radio read-back pieces in Common\Sounds\ (Gemini "algenib", ww2 chain): radio_tuned_to, adf_tuned_to
  (150 ms / 0.06 s), decimal (20 ms / 0.06 s), kilohertz (20 ms / 0.25 s), + vol80/60/40/20; with d_0-9:
  "Radio tuned to one two four decimal five zero", "ADF tuned to three nine five kilohertz".
