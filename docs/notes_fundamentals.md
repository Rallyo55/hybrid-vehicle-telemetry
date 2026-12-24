# Fundamentals Notes – Hybrid Vehicle Navigation Telemetry

**Project:** Hybrid Vehicle Navigation Telemetry
**Domain:** Defense (synthetic data only)
**Duration:** 14–16 weeks · **Written:** Week 1, Days 3–4

**Objective:** Visualize a ground-water-air vehicle's path, mode switches and sensor health during missions using simulated telemetry, IMU and GPS data.

---

## 1. IMU (Inertial Measurement Unit)

### 1. What does an accelerometer measure?
- An accelerometer measures **specific force**: the vehicle's acceleration *minus* gravity, along three axes (X, Y, Z).
- Its unit is metres per second squared (m/s²).
- It helps track changes in the vehicle's velocity during ground, water and air movement.

### 2. Why does it show approximately 9.81 m/s² when stationary?
- Earth's gravitational acceleration is approximately 9.81 m/s².
- A stationary sensor is not accelerating, but the surface it rests on pushes it upward against gravity. The accelerometer senses this push as +9.81 m/s².
- So a level, stationary IMU reads about (0, 0, +9.81) m/s², not zero.
- If the vehicle tilts, the 9.81 is split across the axes, which is how an IMU can estimate tilt.
- **For my simulator:** the simulated accelerometer must include this gravity term, or the data will look unrealistic.

### 3. What does a gyroscope measure?
- A gyroscope measures angular velocity (rotation rate) around three axes: X, Y and Z.
- Its unit is radians per second (rad/s).
- It detects vehicle rotation: turning (yaw), pitching and rolling. A stationary gyroscope reads about (0, 0, 0) plus noise.

### 4. What is the difference between noise, bias and drift?

| Term | Meaning | Example in my data |
|---|---|---|
| Noise | Random, fast variation around the true value | Small jitter on every IMU sample |
| Bias | A constant offset added to every reading | Accelerometer always reads +0.02 m/s² too high |
| Bias drift | The bias itself changes slowly over time | Offset grows from 0 to 0.3 m/s² over 6 minutes |
| Integration drift | Position/orientation error that grows when IMU readings are integrated over time, because small errors add up | Dead-reckoned path slowly wanders away from the GPS path |

### 5. How does this affect my simulator / fault F2?
- **Noise:** every simulated IMU sample gets random noise, with levels calibrated from the EuRoC dataset (Days 5–6).
- **Fault F2 = IMU bias drift** (see `simulation_spec.md`): during the air segment, the accelerometer bias grows by about +0.05 m/s² per minute.
- F2 is hard to see in raw readings because it is slow. It shows up as a **growing disagreement between IMU-derived motion and GPS-derived motion**, which is the consistency check in my fault detector.
- On the dashboard, F2 appears as a fault marker on the IMU time-series chart and a translucent fault region on the 3D path.
- The goal is not to test a navigation algorithm (out of scope) but to check whether **my detector and dashboard make the fault easy to find**.

---

## 2. GPS and ENU Coordinates

### 1. What is ENU?
ENU stands for East, North and Up.

- **East (E):** distance east of a reference point, in metres.
- **North (N):** distance north of the reference point, in metres.
- **Up (U):** height above the reference point, in metres.

It is a local Cartesian coordinate system. ROS uses the same convention for world frames (REP-103: x = east, y = north, z = up).

### 2. Why do I convert latitude, longitude and altitude to ENU?
- GPS gives geographic coordinates in degrees (latitude, longitude) and metres (altitude).
- Degrees are awkward for local movement: one degree of longitude is a different distance at different latitudes.
- ENU turns them into X, Y, Z distances in metres from a **reference point: the mission start position**.
- This makes distance, speed, direction and energy-per-km calculations simple.
- Three.js needs positions in metres, so the 3D path is drawn from ENU coordinates.
- ENU treats the Earth as flat around the reference point. That is accurate for a mission of a few km like mine.
- Tool: `pymap3d.geodetic2enu()` (already tested in `src/check_env.py`).

### 3. What does GPS accuracy / covariance mean?
- **GPS accuracy:** how close the reported position is expected to be to the true position.
- **Covariance:** the uncertainty of the position measurement. In the ROS `NavSatFix` message, `position_covariance` holds variances in m²; the square root gives the standard deviation in metres.
- Low covariance means a more reliable position; high covariance means greater uncertainty.
- Consumer GPS is typically accurate to a few metres horizontally and is less accurate vertically.
- For my vehicle, GPS accuracy can change with mode and conditions. Fault F1 (**GPS dropout** in the water segment) means there are no fixes at all for 20 seconds.

### 4. How will I show GPS uncertainty in the dashboard?
- Show the vehicle's current position as a marker on the 3D path.
- **Stretch goal:** draw an uncertainty band or ellipse around the path, wider where GPS accuracy is worse.
- Show the GPS accuracy value in metres in the sensor panel.
- During a GPS dropout (F1), show the path as a dashed or faded segment so missing data is never drawn as if it were measured.
- Mode colours (ground / water / air) are handled by the path colour (see `layout_v2.md`); uncertainty uses width or transparency, so the two encodings don't clash.

---

## 3. ROS Topics and Bags

### 1. What is a ROS topic?
- A ROS topic is a named communication channel through which ROS nodes exchange data.
- Publishers send messages on a topic; subscribers receive them. Publishers and subscribers don't need to know about each other.
- For example, an IMU driver node publishes on `/imu`, and a navigation node subscribes to it.

### 2. What is a ROS message?
- A ROS message is the data sent on a topic, with a fixed, typed structure.
- `sensor_msgs/Imu` contains orientation, angular velocity, linear acceleration and their covariances.
- `sensor_msgs/NavSatFix` contains latitude, longitude, altitude, a fix status and position covariance.
- Every message has a header with a timestamp, which is what lets my dashboard line all sensors up on one time axis.

### 3. What is a ROS bag?
- A ROS bag is a recording of the messages published on chosen topics, with their timestamps.
- It stores the mission's telemetry so it can be analysed or replayed later without rerunning the simulator.
- **In my project:** the simulator writes each mission to a ROS 2 bag (the realistic robotics format) **and** to a Parquet file. The analysis and dashboard read the Parquet file for speed and simplicity. Bag replay is a stretch goal that shows the pipeline would also work with real robot logs.
- Tool: the Python `rosbags` library, which reads and writes bags without installing ROS (tested in `src/check_env.py`).

### 4. What topics will my vehicle publish?

**Core topics (kept small for solo scope):**

| ROS topic | Message type | Rate | Purpose |
|---|---|---|---|
| `/imu` | `sensor_msgs/Imu` | 50 Hz | Accelerometer and gyroscope readings |
| `/gps/fix` | `sensor_msgs/NavSatFix` | 5 Hz | Latitude, longitude, altitude, covariance |
| `/battery` | `sensor_msgs/BatteryState` | 10 Hz | Voltage and current, used to compute power and energy per mode |
| `/vehicle/mode` | `std_msgs/String` | on change | Current mode: ground, water or air |

**Not stored as topics:**
- **Energy:** computed in analysis from `/battery` (power = voltage × current, summed over time).
- **Velocity:** computed from successive GPS positions.
- **Injected faults (ground truth):** stored in a **separate file** (`faults_truth.csv`), not in the bag. If the true fault labels were inside the telemetry, the detector could "cheat"; keeping them separate makes the precision/recall evaluation honest.

---

## 4. How These Concepts Fit Into My Project

| Component | Application in my project |
|---|---|
| IMU | Simulated acceleration and rotation; target of fault F2 (bias drift) |
| GPS | Simulated geographic position; target of fault F1 (dropout) |
| ENU | Converts GPS coordinates into local 3D positions in metres |
| GPS covariance | Drives the uncertainty display (stretch) |
| ROS topics and messages | Define the structure of the simulated telemetry |
| ROS bags | Realistic recording format for each mission; replay as a stretch goal |
| Fault injection | Simulated sensor failures with a separate ground-truth file for evaluation |
| Python (NumPy, pandas) | Simulator, cleaning, fault detection, energy calculations |
| Plotly Dash | Dashboard app: sensor charts, mode strip, energy bars, time slider |
| Three.js | Interactive 3D path coloured by mode |

---

## 5. Sources

1. [ROS 2 – sensor_msgs/Imu](https://docs.ros2.org/latest/api/sensor_msgs/msg/Imu.html)
2. [ROS 2 – sensor_msgs/NavSatFix](https://docs.ros2.org/latest/api/sensor_msgs/msg/NavSatFix.html)
3. [ROS 2 – Understanding Topics](https://docs.ros.org/en/rolling/Concepts/Basic/About-Topics.html)
4. [ROS 2 – Recording and Playing Back Data (rosbag2)](https://docs.ros.org/en/rolling/Tutorials/Beginner-CLI-Tools/Recording-And-Playing-Back-Data/Recording-And-Playing-Back-Data.html)
5. [ROS REP-103 – Standard Units and Coordinate Conventions](https://www.ros.org/reps/rep-0103.html)
6. [Plotly Python Documentation](https://plotly.com/python/)
7. [Three.js Documentation](https://threejs.org/docs/)
8. [Wikipedia – Inertial measurement unit](https://en.wikipedia.org/wiki/Inertial_measurement_unit)
9. [Wikipedia – Local tangent plane coordinates (ENU)](https://en.wikipedia.org/wiki/Local_tangent_plane_coordinates)10. [pymap3d documentation](https://github.com/geospace-code/pymap3d)
11. [rosbags documentation](https://ternaris.gitlab.io/rosbags/)

---

**Project takeaway:** My project combines simulated IMU, GPS and battery telemetry, recorded in a realistic ROS bag format, with an interactive 3D and time-series dashboard to show a hybrid vehicle's mission, its mode transitions and sensor uncertainty, and to make injected faults easy to find.
