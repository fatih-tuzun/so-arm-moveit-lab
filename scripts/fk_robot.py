"""
Planar forward kinematics of the SO-ARM100, side view (shoulder_pan = 0).

Link lengths and zero-pose angles come from the URDF joint positions.
Checked against `ros2 run tf2_ros tf2_echo base gripper`.
"""


import math

# Position of the shoulder_lift joint in cm (forward, up)
START = (7.6, 11.9)


def gripper_position(lift_rad, elbow_rad, wrist_rad):
    """Return the (forward, up) position of the gripper joint in cm."""
    forward, up = START

    # 1. Upper arm: 11.6 cm
    angle = math.radians(179.2)-lift_rad
    forward += 11.6 * math.cos(angle)
    up += 11.6 * math.sin(angle)

    # 2. Lower arm: 13.5 cm
    angle = math.radians(15.3) - (elbow_rad + lift_rad)
    forward += 13.5 * math.cos(angle)
    up += 13.5 * math.sin(angle)

    # 3. Wrist: 6.0 cm
    angle = math.radians(-19.6) - (wrist_rad + elbow_rad + lift_rad)
    forward += 6.0 * math.cos(angle)
    up += 6.0 * math.sin(angle)

    return forward, up


# Zero-pose link angles measured with tf2_echo (deg)
print(math.degrees(math.atan2(12.1 - 11.9, -4.0 - 7.6)))
print(math.degrees(math.atan2(15.6 - 12.1, 9.0 - (-4.0))))
print(math.degrees(math.atan2(13.6-15.6, 14.7-9)))
print(gripper_position(0.262, -0.262, -1.920))  # 'home' position
print(gripper_position(0.733, -1.274, 0.524))  # 'ready' position
