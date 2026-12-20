# Requirements: Hybrid Vehicle Navigation Telemetry

*Phase 1: problem framing and user requirements. Draft v0.1, Week 1.*

## 1. Problem
A hybrid vehicle that drives, moves on water and flies produces thousands of sensor readings
per minute from GPS, IMU and battery. After a mission, engineers need to know: where was it,
in which mode, what went wrong, and what each mode cost in energy. Raw logs can't answer
that quickly. This dashboard replays the mission with linked 3D and time-series views.

## 2. Target users
**Primary: test engineer**
- Tunes mode switches (e.g. water → air takeoff) between test runs
- Needs transition durations, energy per mode, and how the path looked in 3D

**Secondary: field technician**
- Diagnoses sensor faults after a mission
- Needs to find when and where a sensor failed and which one

## 3. User stories
| ID | As a... | I want to... | So that... | Priority |
|---|---|---|---|---|
| US1 | engineer | replay the mission as a 3D path coloured by mode | I understand what happened where | Must |
| US2 | engineer | see a mode timeline with each switch's duration | I can tune slow transitions | Must |
| US3 | engineer | compare energy used per mode (total and per km) | I know which mode is costly | Must |
| US4 | technician | see sensor graphs with fault markers | I find when a sensor failed | Must |
| US5 | technician | drag one time slider that moves the 3D marker and all charts together | I connect a fault to a place and mode | Must |
| US6 | technician | compare GPS-derived and IMU-derived motion | I tell real movement from sensor glitches | Should |
| US7 | engineer | see uncertainty (GPS error, fault confidence) | I don't over-trust noisy readings | Should |
| US8 | engineer | load and compare different missions | I see if a tuning change helped | Could |

## 4. Questions the tool must answer → planned view
| # | Question | View |
|---|---|---|
| Q1 | Where was the vehicle, and in which mode? | Three.js 3D path, coloured by mode |
| Q2 | When did faults happen, and in which sensor? | Stacked Plotly time series + fault markers |
| Q3 | Which mode costs the most energy? | Energy bar chart (total + per km), bars from zero |
| Q4 | How smooth were the transitions? | Gantt-style mode timeline |
| Q5 | How reliable are the readings? | GPS error band / ellipses, fault confidence |

## 5. Signals (first draft; finalised in `simulation_spec.md`)
| Signal | Rate | Unit |
|---|---|---|
| GPS lat/lon/alt + accuracy | 5–10 Hz | deg, m |
| IMU accel (x,y,z) | 50–200 Hz | m/s² |
| IMU gyro (x,y,z) | 50–200 Hz | rad/s |
| Battery voltage, current | 10 Hz | V, A |
| Mode flag | on change | ground / water / air |

## 6. Non-functional requirements
- **Performance:** 30-min mission at 50 Hz (~90k rows per sensor) scrubs smoothly.
- **Accessibility:** Okabe–Ito colours for the 3 modes; faults use distinct shapes, not just colour.
- **Reproducibility:** one command regenerates missions (fixed seeds) and launches the dashboard.
- **Usability:** tested with at least 5 users (tasks + SUS questionnaire).

## 7. Out of scope
- Real-time control or live telemetry streaming
- Real vehicle hardware or any real operational/classified data
- Autopilot / control-algorithm design

## 8. Ethics
All mission data is synthetic. Open datasets (EuRoC MAV, KITTI) are used only to calibrate
realistic sensor noise. No classified or sensitive operational data is used.

## 9. Open questions (answer by end of Week 1)
- [ ] Final mission profile (segments, distances, speeds) → `simulation_spec.md`
- [ ] Which faults to inject, and how many missions to simulate?
- [ ] Dash + embedded Three.js, or a pure JS front end?
- [ ] Who are our 5 usability-test users?
