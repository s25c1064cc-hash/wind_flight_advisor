# SPDX-FileCopyrightText: 2026 Kenshin Taniguchi
# SPDX-License-Identifier: BSD-3-Clause

"""ROS 2 node that evaluates wind components and density altitude."""

import math

import rclpy
from rclpy.node import Node
from std_msgs.msg import Float64, String


def compute_wind_components(
    wind_speed: float,
    wind_dir_deg: float,
    runway_heading_deg: float,
) -> tuple[float, float]:
    """Compute headwind and absolute crosswind components [m/s]."""
    speed = max(0.0, wind_speed)
    rel_rad = math.radians(wind_dir_deg - runway_heading_deg)
    headwind = speed * math.cos(rel_rad)
    crosswind = abs(speed * math.sin(rel_rad))
    return headwind, crosswind


def compute_density_altitude(temp_c: float, pressure_hpa: float) -> float:
    """Compute approximate density altitude [m] from ISA standard atmosphere."""
    if pressure_hpa <= 0.0:
        raise ValueError('pressure_hpa must be positive')
    pressure_alt_m = (1.0 - (pressure_hpa / 1013.25) ** 0.190263) * 44330.77
    isa_temp_c = 15.0 - 0.0065 * pressure_alt_m
    return pressure_alt_m + 36.6 * (temp_c - isa_temp_c)


def judge_flight_status(
    wind_speed: float,
    crosswind: float,
    headwind: float,
) -> str:
    """Classify flight suitability for a light/human-powered aircraft."""
    if wind_speed >= 5.0 or crosswind >= 3.0 or headwind < -1.5:
        return f'NO-GO (wind={wind_speed:.2f} m/s, cross={crosswind:.2f} m/s)'
    if wind_speed >= 3.0 or crosswind >= 1.5 or headwind < 0.0:
        return f'CAUTION (wind={wind_speed:.2f} m/s, cross={crosswind:.2f} m/s)'
    return f'GO (wind={wind_speed:.2f} m/s, head={headwind:.2f} m/s)'


class WindAdvisorNode(Node):
    """Subscribe weather data and publish flight advice."""

    def __init__(self) -> None:
        super().__init__('wind_advisor')
        self.declare_parameter('runway_heading_deg', 0.0)

        self._wind_speed = 0.0
        self._wind_dir_deg = 0.0
        self._temp_c = 15.0
        self._pressure_hpa = 1013.25

        self.create_subscription(Float64, '/wind/speed', self._cb_speed, 10)
        self.create_subscription(Float64, '/wind/direction', self._cb_dir, 10)
        self.create_subscription(Float64, '/env/temperature', self._cb_temp, 10)
        self.create_subscription(Float64, '/env/pressure', self._cb_press, 10)

        self._pub_head = self.create_publisher(Float64, '/flight/headwind', 10)
        self._pub_cross = self.create_publisher(Float64, '/flight/crosswind', 10)
        self._pub_da = self.create_publisher(
            Float64, '/flight/density_altitude', 10
        )
        self._pub_advice = self.create_publisher(String, '/flight/advice', 10)

        self.create_timer(1.0, self._publish_advice)

    def _cb_speed(self, msg: Float64) -> None:
        self._wind_speed = max(0.0, float(msg.data))

    def _cb_dir(self, msg: Float64) -> None:
        self._wind_dir_deg = float(msg.data) % 360.0

    def _cb_temp(self, msg: Float64) -> None:
        self._temp_c = float(msg.data)

    def _cb_press(self, msg: Float64) -> None:
        if msg.data > 0.0:
            self._pressure_hpa = float(msg.data)

    def _publish_advice(self) -> None:
        heading = float(self.get_parameter('runway_heading_deg').value)
        headwind, crosswind = compute_wind_components(
            self._wind_speed, self._wind_dir_deg, heading
        )
        da_m = compute_density_altitude(self._temp_c, self._pressure_hpa)
        status = judge_flight_status(self._wind_speed, crosswind, headwind)

        self._pub_head.publish(Float64(data=headwind))
        self._pub_cross.publish(Float64(data=crosswind))
        self._pub_da.publish(Float64(data=da_m))
        self._pub_advice.publish(String(data=status))


def main(args=None) -> None:
    """Entry point for the wind_advisor node."""
    rclpy.init(args=args)
    node = WindAdvisorNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()