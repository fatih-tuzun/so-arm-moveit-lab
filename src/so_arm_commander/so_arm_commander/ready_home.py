#!/usr/bin/env python3


from control_msgs.action import FollowJointTrajectory, GripperCommand
from moveit.planning import MoveItPy
import rclpy
from rclpy.action import ActionClient
from rclpy.logging import get_logger
from rclpy.parameter import Parameter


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


def move_to_named_state(robot, group_name, state_name, logger):
    """
    Plan and execute a motion of group_name to the SRDF state state_name.

    Return True on success, False otherwise.
    """
    if not is_valid_state(robot, group_name, state_name, logger):
        return False
    group = robot.get_planning_component(group_name)
    group.set_start_state_to_current_state()
    group.set_goal_state(configuration_name=state_name)
    plan_result = group.plan()
    if not plan_result:
        logger.error(f'Planning failed for {group_name} to {state_name}')
        return False
    logger.info(f'Planning succeeded for {group_name} to {state_name}')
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


def run_sequence(robot, logger, sequence):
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
        if not move_to_named_state(robot, group_name, state_name, logger):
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
        if wait_for_controller_servers(node, logger, timeout_sec=timeout_sec):
            run_sequence(robot, logger, sequence)
        else:
            logger.error('One or more controller servers not available; aborting sequence')
    finally:
        logger.info('shutting down')
        robot.shutdown()
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
