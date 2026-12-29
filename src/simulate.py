"""Simulate one hybrid-vehicle mission and write telemetry, ground truth and a ROS 2 bag.

Inputs : config/mission_<id>.json   (phases, battery, faults; see docs/simulation_spec.md)
         config/sensor_noise.json   (noise levels from notebooks/01_sensor_noise.ipynb)
Outputs: data/processed/<id>/
           truth.parquet          true state at 50 Hz (position, velocity, mode, power)
           imu.parquet            /imu         50 Hz
           gps.parquet            /gps/fix      5 Hz (F1 gap included)
           battery.parquet        /battery     10 Hz
           mode.parquet           /vehicle/mode on change
           faults_truth.csv       injected faults: for evaluation only, never read by the detector
           bag/                   ROS 2 bag with the four topics

Usage:
    python src/simulate.py                       # mission M1
    python src/simulate.py --mission config/mission_m2.json
    python src/simulate.py --no-bag              # skip the ROS bag (faster)

Simplifications (documented in the report):
- The vehicle stays level (no pitch/roll), so the body frame only rotates with heading (yaw).
- Speed and climb change linearly within each phase; velocities are smoothed over 2 s so
  accelerations at phase boundaries stay realistic instead of becoming instant jumps.
- Power per phase is constant; battery voltage follows V = V_open(charge) - I * R.
"""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pymap3d

IMU_HZ = 50


def build_truth(mission, g):
    """True trajectory at IMU rate from the phase list."""
    dt = 1 / IMU_HZ
    rows = []
    t0 = 0.0
    for ph in mission["phases"]:
        n = int(round(ph["duration_s"] * IMU_HZ))
        f = np.arange(n) / n                       # 0..1 progress through the phase
        rows.append(pd.DataFrame({
            "t": t0 + np.arange(n) * dt,
            "phase": ph["name"], "mode": ph["mode"],
            "speed_cmd": ph["speed"][0] + (ph["speed"][1] - ph["speed"][0]) * f,
            "bearing": ph["bearing"][0] + (ph["bearing"][1] - ph["bearing"][0]) * f,
            "climb_cmd": ph["climb_m_s"],
            "power_true": float(ph["power_w"]),
        }))
        t0 += n * dt
    tr = pd.concat(rows, ignore_index=True)

    # Velocity in ENU (bearing: 0 = north, 90 = east), smoothed over 2 s
    b = np.radians(tr.bearing)
    smooth = lambda s: s.rolling(2 * IMU_HZ, center=True, min_periods=1).mean()
    tr["ve"] = smooth(tr.speed_cmd * np.sin(b))
    tr["vn"] = smooth(tr.speed_cmd * np.cos(b))
    tr["vu"] = smooth(tr.climb_cmd)

    # Position = integral of velocity
    tr["e"] = np.cumsum(tr.ve) * dt
    tr["n"] = np.cumsum(tr.vn) * dt
    climb_u = np.cumsum(tr.vu) * dt

    # Gentle wave motion on water (gives water mode its own vertical signature).
    # The envelope fades the motion in and out over 2 s so height never jumps.
    v = mission["vehicle"]
    envelope = smooth(tr["mode"].eq("water").astype(float))
    bob = envelope * v["water_bob_amplitude_m"] * np.sin(2 * np.pi * tr.t / v["water_bob_period_s"])
    tr["u"] = climb_u + bob

    # Acceleration in ENU (derivative of the smooth velocity actually followed)
    tr["ae"] = np.gradient(tr.ve, dt)
    tr["an"] = np.gradient(tr.vn, dt)
    tr["au"] = np.gradient(tr.vu, dt) + np.gradient(np.gradient(bob, dt), dt)

    # Heading as a maths angle (0 = east, counter-clockwise) and yaw rate
    tr["yaw"] = np.unwrap(np.radians(90 - tr.bearing))
    tr["yaw_rate"] = np.gradient(tr.yaw, dt)
    tr["speed"] = np.hypot(tr.ve, tr.vn)
    tr["g"] = g
    return tr


def simulate_imu(tr, noise, faults, rng):
    dt = 1 / IMU_HZ
    n = len(tr)
    c, s = np.cos(tr.yaw), np.sin(tr.yaw)
    # Specific force in the body frame (x forward, y left, z up): level vehicle, yaw only
    fx = tr.ae * c + tr.an * s
    fy = -tr.ae * s + tr.an * c
    fz = tr.au + tr.g

    imu = noise["imu"]
    a_sig, g_sig = imu["accel_sigma_per_sample"], imu["gyro_sigma_per_sample"]
    # Slowly wandering biases (random walk), from the EuRoC random-walk densities
    a_bias = np.cumsum(rng.normal(0, imu["accel_random_walk"] * np.sqrt(dt), (n, 3)), axis=0)
    g_bias = np.cumsum(rng.normal(0, imu["gyro_random_walk"] * np.sqrt(dt), (n, 3)), axis=0)

    out = pd.DataFrame({
        "t": tr.t,
        "ax": fx + a_bias[:, 0] + rng.normal(0, a_sig, n),
        "ay": fy + a_bias[:, 1] + rng.normal(0, a_sig, n),
        "az": fz + a_bias[:, 2] + rng.normal(0, a_sig, n),
        "gx": g_bias[:, 0] + rng.normal(0, g_sig, n),
        "gy": g_bias[:, 1] + rng.normal(0, g_sig, n),
        "gz": tr.yaw_rate + g_bias[:, 2] + rng.normal(0, g_sig, n),
    })
    for f in faults:
        win = out.t.between(f["t_start"], f["t_end"], inclusive="left")
        if f["fault_type"] == "imu_bias_drift":
            out.loc[win, "ax"] += f["rate_per_min"] * (out.loc[win, "t"] - f["t_start"]) / 60
        elif f["fault_type"] == "stuck_value":            # M2 stretch fault (gyro z frozen)
            first = out.index[win][0]
            out.loc[win, "gz"] = out.loc[first - 1, "gz"]
    return out


def simulate_gps(tr, noise, faults, rng):
    gps_cfg, ref = noise["gps"], noise["reference_point"]
    step = IMU_HZ // gps_cfg["rate_hz"]
    s = tr.iloc[::step].reset_index(drop=True)
    sh, sv = gps_cfg["sigma_horizontal_m"], gps_cfg["sigma_vertical_m"]
    e = s.e + rng.normal(0, sh / np.sqrt(2), len(s))
    n = s.n + rng.normal(0, sh / np.sqrt(2), len(s))
    u = s.u + rng.normal(0, sv, len(s))
    lat, lon, alt = pymap3d.enu2geodetic(e, n, u, ref["lat"], ref["lon"], ref["alt"])
    out = pd.DataFrame({"t": s.t, "lat": lat, "lon": lon, "alt": alt,
                        "var_e": sh ** 2 / 2, "var_n": sh ** 2 / 2, "var_u": sv ** 2})
    for f in faults:
        if f["fault_type"] == "gps_dropout":
            out = out[~out.t.between(f["t_start"], f["t_end"], inclusive="left")]
    return out.reset_index(drop=True)


def simulate_battery(tr, vehicle, faults, rng):
    step = IMU_HZ // 10
    s = tr.iloc[::step].reset_index(drop=True)
    dt = step / IMU_HZ
    cap_j = vehicle["battery_capacity_wh"] * 3600
    used_j = np.cumsum(s.power_true) * dt
    soc = np.clip(1 - used_j / cap_j, 0, 1)
    cells, r = vehicle["battery_cells"], vehicle["internal_resistance_ohm"]
    v_open = cells * (vehicle["cell_v_empty"] + (vehicle["cell_v_full"] - vehicle["cell_v_empty"]) * soc)
    # Solve P = V * I with V = V_open - I * R
    current = (v_open - np.sqrt(v_open ** 2 - 4 * r * s.power_true)) / (2 * r)
    voltage = v_open - current * r
    out = pd.DataFrame({"t": s.t,
                        "voltage": voltage + rng.normal(0, 0.02, len(s)),
                        "current": current + rng.normal(0, 0.1, len(s)),
                        "percentage": soc})
    for f in faults:
        if f["fault_type"] == "battery_sag":
            win = out.t.between(f["t_start"], f["t_end"], inclusive="left")
            out.loc[win, "voltage"] -= f["volt_drop"]
    return out


def mode_changes(tr):
    changed = tr["mode"].ne(tr["mode"].shift())
    return tr.loc[changed, ["t", "mode"]].reset_index(drop=True)


def write_bag(path, start_ns, imu, gps, bat, modes):
    from rosbags.rosbag2 import Writer
    from rosbags.typesys import Stores, get_typestore

    ts = get_typestore(Stores.ROS2_HUMBLE)
    T = ts.types
    Header, Time = T["std_msgs/msg/Header"], T["builtin_interfaces/msg/Time"]
    Imu, Quat, Vec3 = T["sensor_msgs/msg/Imu"], T["geometry_msgs/msg/Quaternion"], T["geometry_msgs/msg/Vector3"]
    Fix, FixStatus = T["sensor_msgs/msg/NavSatFix"], T["sensor_msgs/msg/NavSatStatus"]
    Bat, String = T["sensor_msgs/msg/BatteryState"], T["std_msgs/msg/String"]

    def header(t, frame):
        ns = start_ns + int(round(t * 1e9))
        return Header(stamp=Time(sec=ns // 1_000_000_000, nanosec=ns % 1_000_000_000), frame_id=frame), ns

    if path.exists():
        import shutil
        shutil.rmtree(path)
    with Writer(path, version=8) as w:
        c_imu = w.add_connection("/imu", Imu.__msgtype__, typestore=ts)
        c_gps = w.add_connection("/gps/fix", Fix.__msgtype__, typestore=ts)
        c_bat = w.add_connection("/battery", Bat.__msgtype__, typestore=ts)
        c_mode = w.add_connection("/vehicle/mode", String.__msgtype__, typestore=ts)
        msgs = []
        z9 = np.zeros(9)
        for r in imu.itertuples(index=False):
            h, ns = header(r.t, "base_link")
            msgs.append((ns, c_imu, Imu(header=h, orientation=Quat(x=0.0, y=0.0, z=0.0, w=1.0),
                orientation_covariance=np.array([-1.0] + [0.0] * 8),     # -1 = orientation not provided
                angular_velocity=Vec3(x=r.gx, y=r.gy, z=r.gz), angular_velocity_covariance=z9,
                linear_acceleration=Vec3(x=r.ax, y=r.ay, z=r.az), linear_acceleration_covariance=z9),
                Imu.__msgtype__))
        for r in gps.itertuples(index=False):
            h, ns = header(r.t, "gps")
            cov = np.array([r.var_e, 0, 0, 0, r.var_n, 0, 0, 0, r.var_u], dtype=float)
            msgs.append((ns, c_gps, Fix(header=h, status=FixStatus(status=0, service=1),
                latitude=r.lat, longitude=r.lon, altitude=r.alt,
                position_covariance=cov, position_covariance_type=2), Fix.__msgtype__))
        for r in bat.itertuples(index=False):
            h, ns = header(r.t, "battery")
            msgs.append((ns, c_bat, Bat(header=h, voltage=float(r.voltage), temperature=float("nan"),
                current=float(-r.current), charge=float("nan"), capacity=float("nan"),
                design_capacity=10.0, percentage=float(r.percentage),
                power_supply_status=2, power_supply_health=1, power_supply_technology=3, present=True,
                cell_voltage=np.array([], dtype=np.float32), cell_temperature=np.array([], dtype=np.float32),
                location="main", serial_number=""), Bat.__msgtype__))
        for r in modes.itertuples(index=False):
            h, ns = header(r.t, "")
            msgs.append((ns, c_mode, String(data=r.mode), String.__msgtype__))
        for ns, conn, msg, typ in sorted(msgs, key=lambda m: m[0]):
            w.write(conn, ns, ts.serialize_cdr(msg, typ))
    return len(msgs)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mission", type=Path, default=Path("config/mission_m1.json"))
    ap.add_argument("--noise", type=Path, default=Path("config/sensor_noise.json"))
    ap.add_argument("--out", type=Path, default=Path("data/processed"))
    ap.add_argument("--no-bag", action="store_true")
    args = ap.parse_args()

    mission = json.loads(args.mission.read_text())
    noise = json.loads(args.noise.read_text())
    rng = np.random.default_rng(mission["seed"])
    out = args.out / mission["mission_id"]
    out.mkdir(parents=True, exist_ok=True)
    faults = mission["faults"]

    tr = build_truth(mission, noise["gravity"])
    imu = simulate_imu(tr, noise, faults, rng)
    gps = simulate_gps(tr, noise, faults, rng)
    bat = simulate_battery(tr, mission["vehicle"], faults, rng)
    modes = mode_changes(tr)

    tr.drop(columns=["g"]).to_parquet(out / "truth.parquet", index=False)
    imu.to_parquet(out / "imu.parquet", index=False)
    gps.to_parquet(out / "gps.parquet", index=False)
    bat.to_parquet(out / "battery.parquet", index=False)
    modes.to_parquet(out / "mode.parquet", index=False)
    pd.DataFrame([{k: f[k] for k in ["fault_id", "fault_type", "sensor", "t_start", "t_end", "parameters"]}
                  for f in faults]).to_csv(out / "faults_truth.csv", index=False)

    # Summary to check against docs/simulation_spec.md
    dt = 1 / IMU_HZ
    print(f"Mission {mission['mission_id']}: {tr.t.iloc[-1] + dt:.1f} s, "
          f"{np.hypot(np.diff(tr.e), np.diff(tr.n)).sum():.0f} m horizontal, max altitude {tr.u.max():.1f} m")
    summ = tr.groupby("phase", sort=False).agg(start=("t", "min"), end=("t", "max"),
                                                power_w=("power_true", "first"))
    summ["end"] += dt
    summ["energy_wh"] = (summ.end - summ.start) * summ.power_w / 3600
    print(summ.round(1).to_string())
    print(f"Total energy {summ.energy_wh.sum():.1f} Wh; battery at end {bat.percentage.iloc[-1] * 100:.0f}%")
    by_mode = tr.groupby("mode").power_true.sum() * dt / 3600
    print("Energy by mode (Wh):", by_mode.round(1).to_dict())
    print(f"Messages: imu {len(imu):,}, gps {len(gps):,}, battery {len(bat):,}, mode {len(modes)}")

    if not args.no_bag:
        start_ns = int(pd.Timestamp(mission["start_time_utc"]).value)
        n = write_bag(out / "bag", start_ns, imu, gps, bat, modes)
        print(f"ROS 2 bag: {n:,} messages -> {out / 'bag'}")
    print(f"Outputs -> {out}")


if __name__ == "__main__":
    main()
