# Data Dictionary: Hybrid Vehicle Navigation Telemetry

*Fill this in as the simulator is built (Weeks 3–5).*

## ROS topics (core, decided Week 1 Day 4)

|Topic|Message type|Rate|Fields used|
|-|-|-|-|
|/imu|sensor\_msgs/Imu|50 Hz|linear\_acceleration, angular\_velocity|
|/gps/fix|sensor\_msgs/NavSatFix|5 Hz|latitude, longitude, altitude, status, position\_covariance|
|/battery|sensor\_msgs/BatteryState|10 Hz|voltage, current|
|/vehicle/mode|std\_msgs/String|on change|data (ground / water / air / transition)|

Energy and velocity are computed in analysis, not published.

## Fault ground truth (separate file, never inside the bag)

`data/processed/<mission>\_faults\_truth.csv`, used only to evaluate the detector (precision/recall).

|Column|Type|Unit|Description|
|-|-|-|-|
|fault\_id|str|—|F1–F5 (see `simulation\_spec.md`)|
|fault\_type|str|—|gps\_dropout, imu\_bias\_drift, stuck\_value, battery\_sag, slow\_mode\_switch|
|sensor|str|—|gps, imu, battery, mode|
|t\_start, t\_end|float|s|Active interval since mission start|
|parameters|str|—|e.g. "+0.05 m/s² per min"|

## Flat table (Parquet export)

|Column|Type|Unit|Frame|Description|
|-|-|-|-|-|
|t|float|s|—|Time since mission start|
|x, y, z|float|m|local ENU|Position relative to start point|
|lat, lon, alt|float|deg, deg, m|WGS84|GPS position|
|gps\_acc|float|m|—|Horizontal accuracy (uncertainty)|
|ax, ay, az|float|m/s²|body|Accelerometer|
|gx, gy, gz|float|rad/s|body|Gyroscope|
|volt, curr|float|V, A|—|Battery|
|power|float|W|—|volt × curr|
|mode|category|—|—|ground / water / air|
|fault\_id|str|—|—|Ground-truth fault active at t (empty if none). Evaluation copy only: the detector never reads this column|



