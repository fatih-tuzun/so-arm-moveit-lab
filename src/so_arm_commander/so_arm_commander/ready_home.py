#!/usr/bin/env python3


from control_msgs.action import FollowJointTrajectory, GripperCommand
from geometry_msgs.msg import Pose
from moveit.planning import MoveItPy
from moveit_msgs.msg import CollisionObject
import rclpy
from rclpy.action import ActionClient
from rclpy.logging import get_logger
from rclpy.parameter import Parameter
from shape_msgs.msg import SolidPrimitive
OBSTACLE_ID = 'obstacle_box'


def is_valid_state(robot, group_name, state_name, logger):
    """Return True if state_name is a named state of group_name."""
    try:
        group = robot.get_planning_component(group_name)
    except RuntimeError as e:
        logger.error(f'Failed to get planning component for {group_name}: {e}')
        return False

    if state_name not in group.named_target_states:
        logger.error(f'State {state_name} not found in named states for {group_name}')
        return False
    logger.info(f'Named states for {group_name}: {group.named_target_states}')
    return True


def add_obstacle(robot, logger, position, size):
    """
    Add a box collision object to the MoveItPy planning scene.

    Return True on success, False otherwise.
    """
    if len(position) != 3 or len(size) != 3:
        logger.error(f'Invalid position or size for obstacle: position={position}, size={size}')
        return False
    if any(x <= 0 for x in size):
        logger.error(f'Invalid size for obstacle (must be positive): {size}')
        return False
    # 1. Create the box shape (SolidPrimitive)
    box = SolidPrimitive()
    box.type = SolidPrimitive.BOX
    box.dimensions = size
    # 2. Create its pose (Pose) from position
    box_pose = Pose()
    box_pose.position.x = position[0]
    box_pose.position.y = position[1]
    box_pose.position.z = position[2]
    box_pose.orientation.w = 1.0
    collision_object = CollisionObject()
    collision_object.id = OBSTACLE_ID
    collision_object.primitives.append(box)
    collision_object.primitive_poses.append(box_pose)
    collision_object.operation = CollisionObject.ADD
    psm = robot.get_planning_scene_monitor()
    with psm.read_write() as scene:
        collision_object.header.frame_id = scene.planning_frame
        scene.apply_collision_object(collision_object)
        scene.current_state.update()
    logger.info(f'Added obstacle box at position {position} with size {size}')
    return True


def remove_obstacle(robot, logger, object_id):
    """
    Remove a collision object from the MoveItPy planning scene.

    Return True on success, False otherwise.
    """
    if not object_id:
        logger.error('Object ID must not be empty for removal')
        return False
    collision_object = CollisionObject()
    collision_object.id = object_id
    collision_object.operation = CollisionObject.REMOVE
    psm = robot.get_planning_scene_monitor()
    with psm.read_write() as scene:
        if not scene.knows_frame_transform(object_id):
            logger.error(f'Cannot remove object with ID {object_id}: not found in the scene.')
            return False
        scene.apply_collision_object(collision_object)
        scene.current_state.update()
    logger.info(f'Removed collision object with ID: {object_id}')
    return True


def plan_with_retry(group, group_name, state_name, logger, max_attempts):
    """
    Plan up to max_attempts times; the planner is random, so a retry can succeed.

    Return the plan result, or None if every attempt fails.
    """
    for attempt in range(1, max_attempts + 1):
        group.set_start_state_to_current_state()
        group.set_goal_state(configuration_name=state_name)
        plan_result = group.plan()
        if plan_result:
            logger.info(f'Planning succeeded for {group_name} '
                        f'to {state_name} on attempt {attempt}')
            return plan_result
        else:
            logger.warning(f'Planning failed for {group_name} '
                           f'to {state_name} on attempt {attempt}')
    logger.error(f'Exceeded maximum attempts ({max_attempts}) '
                 f'for planning {group_name} to {state_name}')
    return None


def move_to_named_state(robot, group_name, state_name, logger, max_attempts):
    """
    Plan and execute a motion of group_name to the SRDF state state_name.

    Return True on success, False otherwise.
    """
    if not is_valid_state(robot, group_name, state_name, logger):
        return False
    group = robot.get_planning_component(group_name)
    plan_result = plan_with_retry(group, group_name, state_name, logger, max_attempts=max_attempts)
    if plan_result is None:
        logger.error(f'Planning failed for {group_name} to {state_name}')
        return False
    result = robot.execute(plan_result.trajectory, controllers=[])
    if not result:
        logger.error(f'Execution failed for {group_name} to {state_name}, result: {result.status}')
        return False
    logger.info(f'Successfully moved {group_name} to {state_name}')
    return True


def wait_for_controller_servers(node, logger, timeout_sec):
    """
    Wait until the arm and gripper controller action servers are available.

    Return True if all servers are available, False if any times out.
    """
    controllers = [
        ('/arm_controller/follow_joint_trajectory', FollowJointTrajectory),
        ('/gripper_controller/gripper_cmd', GripperCommand),
    ]
    for action_name, action_type in controllers:
        action_client = ActionClient(node, action_type, action_name)
        if not action_client.wait_for_server(timeout_sec=timeout_sec):
            logger.error(f'Server not available for {action_name}')
            return False

        logger.info(f'Controller server available for {action_name}')
    logger.info('All controller servers are available')
    return True


def run_sequence(robot, logger, sequence, max_attempts):
    """Move through the named states in order; stop at the first failure."""
    steps_list = []
    for item in sequence:
        sequence_item = item.split(':')
        if len(sequence_item) != 2:
            logger.error(f'Invalid sequence item: {item}')
            return
        group_name, state_name = sequence_item
        if not is_valid_state(robot, group_name, state_name, logger):
            return
        steps_list.append((group_name, state_name))
        logger.info(f'Named states added for {group_name}: {state_name}')
    for group_name, state_name in steps_list:
        if not move_to_named_state(robot, group_name, state_name, logger, max_attempts):
            logger.error(f'Failed to move {group_name} to {state_name}')
            break
    else:
        logger.info('Successfully moved through all named states')


def main(args=None):
    rclpy.init(args=args)
    logger = get_logger('ready_home')
    logger.info('ready home started')
    try:
        robot = MoveItPy(node_name='ready_home')
    except RuntimeError as e:
        logger.error(f'Failed to start MoveIt (is the demo running?): {e}')
        rclpy.shutdown()
        return
    node = rclpy.create_node('ready_home_server_check')
    try:
        node.declare_parameter('server_timeout_sec', Parameter.Type.DOUBLE)
        timeout_sec = node.get_parameter('server_timeout_sec').value
        node.declare_parameter('sequence', Parameter.Type.STRING_ARRAY)
        sequence = node.get_parameter('sequence').value
        node.declare_parameter('obstacle_position', Parameter.Type.DOUBLE_ARRAY)
        obstacle_position = node.get_parameter('obstacle_position').value
        node.declare_parameter('obstacle_size', Parameter.Type.DOUBLE_ARRAY)
        obstacle_size = node.get_parameter('obstacle_size').value
        node.declare_parameter('max_attempts', Parameter.Type.INTEGER)
        max_attempts = node.get_parameter('max_attempts').value
        logger.info(f'Obstacle position: {obstacle_position}, size: {obstacle_size}')
        if wait_for_controller_servers(node, logger, timeout_sec=timeout_sec):
            if add_obstacle(robot, logger, obstacle_position, obstacle_size):
                run_sequence(robot, logger, sequence, max_attempts)
                if remove_obstacle(robot, logger, OBSTACLE_ID):
                    run_sequence(robot, logger, sequence, max_attempts)
                else:
                    logger.error('Failed to remove obstacle; aborting sequence')
            else:
                logger.error('Failed to add obstacle; aborting sequence')
        else:
            logger.error('One or more controller servers not available; aborting sequence')
    finally:
        logger.info('shutting down')
        robot.shutdown()
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
