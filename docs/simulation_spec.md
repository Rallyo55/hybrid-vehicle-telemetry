# Simulation Spec (draft; finalise on Day 7)

## Mission profile
| Segment | Mode | Distance | Speed | Altitude | Power draw |
|---|---|---|---|---|---|
| 1 | Ground | 500 m | 3 m/s | 0 m | TODO W |
| 2 | Water | 300 m | 1.5 m/s | 0 m | TODO W |
| 3 | Air | 1000 m | 12 m/s | 80 m | TODO W |
| 4 | Ground | 200 m | 3 m/s | 0 m | TODO W |

Transitions: TODO (e.g. ground→water 10 s slowdown; water→air 15 s climb)

## Sensor noise (calibrate from EuRoC / KITTI on Days 5–6)
| Sensor | Noise std | Bias | Source |
|---|---|---|---|
| Accelerometer | TODO | TODO | EuRoC |
| Gyroscope | TODO | TODO | EuRoC |
| GPS horizontal | TODO m | — | KITTI |

## Fault plan (ground truth)
| ID | Fault | Segment | Start (s) | Duration (s) | Parameters |
|---|---|---|---|---|---|
| F1 | GPS dropout | 2 | TODO | 20 | no fixes |
| F2 | IMU bias drift | 3 | TODO | TODO | +0.05 m/s² per min |
| F3 | Stuck sensor value | TODO | TODO | TODO | value frozen |
| F4 | Battery voltage sag | 3 (takeoff) | TODO | TODO | −TODO V |
| F5 | Slow mode switch | 2→3 | TODO | TODO | 2× normal duration |

Random seed: `42` (record every seed used per mission).
