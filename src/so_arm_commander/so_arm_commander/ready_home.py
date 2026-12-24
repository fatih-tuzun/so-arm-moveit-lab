#!/usr/bin/env python3

import time

from moveit.planning import MoveItPy
import rclpy
from rclpy.logging import get_logger


def move_to_named_state(robot, group_name, state_name, logger):
    """
    Plan and execute a motion of group_name to the SRDF state state_name.

    Return True on success, False otherwise.
    """
    group = robot.get_planning_component(group_name)
    if state_name not in group.named_target_states:
        logger.error(f'State {state_name} not found in named states for {group_name}')
        return False
    logger.info(f'Named states for {group_name}: {group.named_target_states}')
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


def main(args=None):
    rclpy.init(args=args)
    logger = get_logger('ready_home')
    logger.info('ready home started')
    robot = MoveItPy(node_name='ready_home')
    time.sleep(1.0)  # wait for controller action servers to be discovered
    sequence = [
        ('arm', 'ready'),
        ('gripper', 'open'),
        ('gripper', 'closed'),
        ('arm', 'home'),
    ]
    for group_name, state_name in sequence:
        if not move_to_named_state(robot, group_name, state_name, logger):
            logger.error(f'Failed to move {group_name} to {state_name}')
            break
    else:
        logger.info('Successfully moved through all named states')

    robot.shutdown()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
