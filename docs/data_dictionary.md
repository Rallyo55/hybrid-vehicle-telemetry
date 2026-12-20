# Data Dictionary: Hybrid Vehicle Navigation Telemetry

*Fill this in as the simulator is built (Weeks 3–5).*

## ROS topics
| Topic | Message type | Rate | Fields used |
|---|---|---|---|
| /gps/fix | sensor_msgs/NavSatFix | TODO Hz | latitude, longitude, altitude, position_covariance |
| /imu | sensor_msgs/Imu | TODO Hz | linear_acceleration, angular_velocity |
| /battery | sensor_msgs/BatteryState | TODO Hz | voltage, current |
| /mode | std_msgs/String | on change | data (ground / water / air) |

## Flat table (Parquet export)
| Column | Type | Unit | Frame | Description |
|---|---|---|---|---|
| t | float | s | — | Time since mission start |
| x, y, z | float | m | local ENU | Position relative to start point |
| lat, lon, alt | float | deg, deg, m | WGS84 | GPS position |
| gps_acc | float | m | — | Horizontal accuracy (uncertainty) |
| ax, ay, az | float | m/s² | body | Accelerometer |
| gx, gy, gz | float | rad/s | body | Gyroscope |
| volt, curr | float | V, A | — | Battery |
| power | float | W | — | volt × curr |
| mode | category | — | — | ground / water / air |
| fault_id | str | — | — | Ground-truth fault active at t (empty if none) |
