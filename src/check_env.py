"""Day 1 check: confirms libraries are installed and ROS bag writing works.

Run:  python src/check_env.py
"""
import importlib
import sys
import tempfile
from pathlib import Path

PACKAGES = ["numpy", "pandas", "pyarrow", "scipy", "sklearn",
            "rosbags", "plotly", "dash", "pymap3d"]

print(f"Python {sys.version.split()[0]}")
failed = []
for name in PACKAGES:
    try:
        mod = importlib.import_module(name)
        print(f"  OK    {name:<9} {getattr(mod, '__version__', '')}")
    except Exception as e:  # noqa: BLE001
        print(f"  FAIL  {name:<9} {e}")
        failed.append(name)

if failed:
    print(f"\nMissing: {', '.join(failed)}  ->  pip install {' '.join(failed)}")
    sys.exit(1)

# Smoke test 1: GPS (lat/lon/alt) -> local x/y/z metres
import pymap3d

x, y, z = pymap3d.geodetic2enu(16.50, 80.51, 10, 16.49, 80.50, 0)  # sample points near Amaravati
print(f"\nGPS->local OK: east {x:.0f} m, north {y:.0f} m, up {z:.0f} m")

# Smoke test 2: write and read back a tiny ROS 2 bag with 3 IMU messages
from rosbags.rosbag2 import Reader, Writer
from rosbags.typesys import Stores, get_typestore

ts = get_typestore(Stores.ROS2_HUMBLE)
Imu = ts.types["sensor_msgs/msg/Imu"]
Header = ts.types["std_msgs/msg/Header"]
Time = ts.types["builtin_interfaces/msg/Time"]
Quat = ts.types["geometry_msgs/msg/Quaternion"]
Vec3 = ts.types["geometry_msgs/msg/Vector3"]
import numpy as np

with tempfile.TemporaryDirectory() as tmp:
    bag = Path(tmp) / "test_bag"
    with Writer(bag, version=8) as w:
        conn = w.add_connection("/imu", Imu.__msgtype__, typestore=ts)
        for i in range(3):
            t_ns = i * 20_000_000  # 50 Hz
            msg = Imu(
                header=Header(stamp=Time(sec=0, nanosec=t_ns), frame_id="base_link"),
                orientation=Quat(x=0.0, y=0.0, z=0.0, w=1.0),
                orientation_covariance=np.zeros(9),
                angular_velocity=Vec3(x=0.0, y=0.0, z=0.01 * i),
                angular_velocity_covariance=np.zeros(9),
                linear_acceleration=Vec3(x=0.1, y=0.0, z=9.81),
                linear_acceleration_covariance=np.zeros(9),
            )
            w.write(conn, t_ns, ts.serialize_cdr(msg, Imu.__msgtype__))
    with Reader(bag) as r:
        n = sum(1 for _ in r.messages())
    print(f"ROS bag OK: wrote and read back {n} IMU messages")

print("Environment ready.")
