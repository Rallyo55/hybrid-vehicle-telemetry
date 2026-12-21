# Layout v2: Hybrid Vehicle Telemetry Dashboard

*Design decision record, Week 1 Day 2 (21 Dec 2026).*
Inspiration screenshots: `docs/sketches/inspirations/`

## Design principle
**Pick a mission, then replay it with one shared clock.** A mission list (like PX4 Flight Review's
log browser) leads into a replay view where the 3D path, sensor charts and mode strip all follow
one time slider (like Foxglove's playback). Dark theme throughout so coloured modes and fault
markers stand out.

## Page 1: Mission list
```
┌────────────────────────────────────────────────────────────────────┐
│ Hybrid Vehicle Telemetry                                  Missions │
├────┬───────────┬──────────┬──────────┬────────────────┬────────────┤
│ #  │ Path      │ Mission  │ Duration │ Modes          │ Faults     │
├────┼───────────┼──────────┼──────────┼────────────────┼────────────┤
│ 1  │ [thumb]   │ M1 seed42│ 6m 40s   │ ground→water→  │ 4 (GPS,IMU,│
│    │           │          │          │ air→ground     │ batt, mode)│
│ 2  │ [thumb]   │ M2 seed7 │ 5m 55s   │ ...            │ 2          │
└────┴───────────┴──────────┴──────────┴────────────────┴────────────┘
   click a row → opens Page 2 for that mission
```

## Page 2: Mission replay
```
┌──────────┬──────────────────────────────┬─────────────────────────────┐
│ SECTIONS │                              │ altitude ~~~~╱‾‾‾‾╲~~~      │
│ Overview │     3D PATH (dark scene)     │ speed    ~~~~~~~~~~~        │
│ 3D view  │  line coloured by mode       │ IMU      ~~~✕~~~~~~~        │
│ Sensors  │  translucent boxes = fault   │ battery  ‾‾‾‾╲__▼__         │
│ Energy   │  zones                       │ (background tint = mode)    │
│          │  ● vehicle at slider time    │ │ ← vertical time cursor    │
│ Settings │                              │                             │
├──────────┴──────────────────────────────┴─────────────────────────────┤
│ MODE STRIP  ███ground███▓▓water▓▓░░░░░air░░░░░███ground███            │
│ TIME SLIDER ─────────────────●────────────────  ▶ play  1x            │
├───────────────────────────────────────────────────────────────────────┤
│ ENERGY PER MODE (bars from zero)   ground ██  water ███  air ███████  │
│ TRANSITIONS   ground→water 9.8 s   water→air 31.2 s ⚠ slow           │
└───────────────────────────────────────────────────────────────────────┘
```

## Design rationale
| Element | Inspired by | Why |
|---|---|---|
| Mission list table with path thumbnail, duration, modes | PX4 Flight Review log browser (`px4_browse.png`) | Engineers compare runs; a summary row per mission shows which one to open |
| Dark 3D scene, bright path line | Foxglove 3D panel (`foxglove_3d.png`) | Coloured mode segments and markers stand out against a dark background |
| Translucent boxes over the path | Foxglove 3D panel (coloured bounding boxes) | Mark where in space a fault was active without hiding the path |
| Left section list | Foxglove docs navigation (`foxglove_nav.png`) | Quick jump between views; always visible, low clutter |
| Background tint = mode on sensor charts | PX4 Flight Review mode-coloured plots | Connects every sensor reading to the mode it happened in |
| Vertical time cursor on all charts | Foxglove Plot panel playback bar | One clock across all views is the core of fault diagnosis |
| Mode strip + play button | Foxglove playback bar / State Transitions panel | Shows mode durations at a glance; play animates the mission |
| Transition times with warning | Requirements US2 (mode-switch tuning) | Directly answers "which switch was too slow?" |

## Implementation mapping (Plotly Dash + Three.js)
| Design element | Implementation | Status |
|---|---|---|
| Mission list | `dash_table.DataTable` with small Plotly path thumbnails | Core (1 mission), stretch (3 missions) |
| Page navigation | Dash multi-page app or `dcc.Tabs` | Core |
| 3D path coloured by mode | Three.js line segments embedded in Dash (custom component or iframe) | Core |
| Fault boxes in 3D | Three.js translucent `BoxGeometry` | Stretch |
| Stacked sensor charts, shared x-axis | Plotly `make_subplots(shared_xaxes=True)` | Core |
| Mode background tint | Plotly `add_vrect` per mode segment | Core |
| Time cursor + slider | `dcc.Slider` → callback moves Plotly `add_vline` and 3D marker | Core |
| Play button | `dcc.Interval` stepping the slider | Stretch |
| Energy bars | Plotly bar chart, y from zero | Core |

## Colour plan (validate in Week 12)
- Modes (Okabe–Ito): ground = orange `#E69F00`, water = blue `#0072B2`, air = bluish green `#009E73` (avoids two similar blues)
- Faults: red-family marker with distinct shapes (✕ IMU, ▼ battery, ◆ GPS, ■ mode switch)
- Background tints on charts at ~15% opacity of the mode colour
- Check with a colour-blindness simulator (Chrome DevTools → Rendering → Emulate vision deficiencies)
