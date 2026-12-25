# Simulation Spec (final v1, Week 1 Day 7)

Mission M1 is the core mission (solo scope: 1 mission, 4 injected faults). Mission M2 (stretch) adds fault F3.
All power, battery and transition values are **modelling assumptions** for a small (~8 kg) hybrid
ground–water–air vehicle; they are chosen to be plausible and internally consistent, not taken from a real vehicle.

## Vehicle and battery (assumptions)
| Item | Value | Note |
|---|---|---|
| Battery | 6S LiPo, 22.2 V nominal (25.2 V full), 10 Ah ≈ 222 Wh | common for multirotor-class vehicles |
| Internal resistance | 0.02 Ω | gives natural voltage sag under high current |
| Voltage model | V = V_open(state of charge) − I × R_internal | |

## Mission profile and power draw
| Segment | Mode | Distance | Speed | Altitude | Power draw | Current at 22.2 V |
|---|---|---|---|---|---|---|
| 1 | Ground | 500 m | 3 m/s | 0 m | 150 W | ~7 A |
| 2 | Water (surface) | 300 m | 1.5 m/s | 0 m | 300 W | ~14 A |
| 3 | Air (cruise) | 1000 m | 12 m/s | 80 m | 1600 W | ~72 A |
| 4 | Ground | 200 m | 3 m/s | 0 m | 150 W | ~7 A |

## Transitions
| Transition | Normal duration | What happens | Power draw |
|---|---|---|---|
| T1 ground → water | 10 s | slows from 3 to 1.5 m/s while entering the water | 200 W |
| T2 water → air (takeoff) | 35 s | rotor spin-up and climb to 80 m (~2.5 m/s vertical) | 2000 W |
| T3 air → ground (landing) | 40 s | descend 80 m at 2 m/s and touch down | 1200 W |

Start and stop: 5 s each at 40 W (accelerate from / brake to standstill).

## Mission M1 timeline (with faults)
| Phase | Start (s) | End (s) | Duration (s) | Energy (Wh) |
|---|---|---|---|---|
| Start / accelerate | 0 | 5 | 5 | 0.1 |
| S1 Ground | 5 | 172 | 167 | 6.9 |
| T1 Ground → water | 172 | 182 | 10 | 0.6 |
| S2 Water | 182 | 382 | 200 | 16.7 |
| T2 Water → air (**F5: 70 s instead of 35 s**) | 382 | 452 | 70 | 38.9 |
| S3 Air cruise | 452 | 535 | 83 | 37.0 |
| T3 Air → ground | 535 | 575 | 40 | 13.3 |
| S4 Ground | 575 | 642 | 67 | 2.8 |
| Stop | 642 | 647 | 5 | 0.1 |
| **Total** | | | **647 s (~10.8 min)** | **~116 Wh (~52% of battery)** |

The air phase (takeoff + cruise + landing) uses ~89 Wh, about 77% of mission energy in ~30% of the time.
This is the main "energy per mode" insight the dashboard should show.

## Sensor noise (from notebooks/01_sensor_noise.ipynb, saved in config/sensor_noise.json)
| Sensor | Noise (per sample) | Bias model | Source |
|---|---|---|---|
| Accelerometer (50 Hz) | 0.0141 m/s² | random walk 3.0e-3 m/s³/√Hz | EuRoC ADIS16448 |
| Gyroscope (50 Hz) | 0.0012 rad/s | random walk 1.94e-5 rad/s²/√Hz | EuRoC ADIS16448 |
| GPS horizontal (5 Hz) | 2.5 m | — | consumer GNSS assumption |
| GPS vertical (5 Hz) | 5.0 m | — | consumer GNSS assumption |

## Fault plan (ground truth → `<mission>_faults_truth.csv`)
Each core fault targets a different signal, so the dashboard is tested on every sensor panel.

| ID | Fault | Mission | Segment | Start (s) | End (s) | Duration (s) | Parameters | Expected signature |
|---|---|---|---|---|---|---|---|---|
| F1 | GPS dropout | M1 | S2 water | 250 | 270 | 20 | no fixes published | gap in `/gps/fix`; path drawn dashed |
| F2 | IMU bias drift | M1 | S3 air + T3 | 460 | 575 | 115 | accel x bias +0.05 m/s² per min | IMU-derived speed drifts from GPS speed (5 s baseline); ~5 m/s apart by end |
| F4 | Battery voltage sag | M1 | T2 takeoff | 385 | 415 | 30 | extra −2.0 V on top of normal I×R sag | voltage drops below the I×R model prediction at the same current |
| F5 | Slow mode switch | M1 | T2 takeoff | 382 | 452 | 70 | water→air takes 2× normal (70 s vs 35 s) | long transition block in mode strip; extra ~19 Wh |
| F3 | Stuck sensor value | M2 (stretch) | S1 ground | 100 | 130 | 30 | gyro z frozen at last value | flat line with zero noise in gyro z |

Faults do not overlap except F4 inside F5 (both during takeoff, on different signals). This is deliberate:
it tests whether the dashboard can show two simultaneous faults clearly.

## Reproducibility
- Random seed: `42` for M1 (record every seed used per mission)
- Reference point (ENU origin): lat 16.49, lon 80.50, alt 0 m (`config/sensor_noise.json`)
- Outputs per mission: ROS 2 bag, Parquet table, `<mission>_faults_truth.csv`
