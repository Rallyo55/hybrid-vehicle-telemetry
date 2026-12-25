\# Progress log



\## Week 1 (20–25 Dec 2026)

\*\*Done\*\*

\- Repo, environment (ROS bag write/read tested) and solo work plan set up

\- Requirements with solo scope; two-page layout v2 (mission list + replay) from PX4 Flight Review and Foxglove

\- Fundamentals notes (IMU, ENU, ROS); final topic list: /imu, /gps/fix, /battery, /vehicle/mode

\- Notebook 01: sensor noise models from EuRoC ADIS16448 values → config/sensor\_noise.json

\- Found that GPS speed from consecutive fixes is biased (\~16 m/s vs true 3 m/s); 5 s baseline gives 3.04 ± 0.53 m/s

\- Final simulation spec: M1 timeline (647 s, \~116 Wh), power per mode, 4 core faults with expected signatures



\*\*Decisions\*\*

\- Fault ground truth kept in a separate file, never in the bag (honest evaluation)

\- F2 detection will compare IMU-derived speed with 5 s-baseline GPS speed

\- F3 (stuck value) moved to stretch mission M2



\*\*Next (Week 2)\*\*

\- src/simulate.py: spec → ROS 2 bag + Parquet + faults\_truth.csv

