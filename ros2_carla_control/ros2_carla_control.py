import rclpy
from rclpy.node import Node

from std_msgs.msg import String,Float32,Int32

import carla
from carla_msgs.msg import CarlaEgoVehicleControl
from carla_msgs.msg import CarlaEgoVehicleStatus
import math
import pygame
import time
import numpy as np
from dataclasses import dataclass
cur_speed = 0 

class CarlaControl(Node):
    def __init__(self):
        super().__init__('carla_control')
        pygame.init()
        screen = pygame.display.set_mode((500, 500))
        pygame.display.set_caption("Joystick for CARLA")
        pygame.joystick.init()
        self.joysticks = {}
        self.accel_button = False
        self.break_button = False
        self.accel_input = 0.0
        self.break_input = 0.0
        self.steer_input = 0.0
        self.reverse_input = False
        self.timer = self.create_timer(0.01, self.joystick_timer_callback)
        self.control_publisher_ = self.create_publisher(CarlaEgoVehicleControl, '/carla/hero/vehicle_control_cmd',10)
        self.accel_timer = self.create_timer(0.5, self.control_timer_call_back)
        self.subscription = self.create_subscription(
            CarlaEgoVehicleStatus,
            '/carla/hero/vehicle_status',
            self.stat_callback,
            10)
    def control_timer_call_back(self):
        msg = CarlaEgoVehicleControl()
        msg.throttle = self.accel_input
        msg.steer = self.steer_input
        msg.brake = self.break_input
        msg.hand_brake = False
        msg.reverse = self.reverse_input
        msg.gear = 0
        msg.manual_gear_shift = False
        self.control_publisher_.publish(msg)
    def joystick_timer_callback(self):
        for event in pygame.event.get():
            #self.get_logger().info(f"Event detected: {event}")
            if event.type == pygame.JOYDEVICEADDED:
                joy = pygame.joystick.Joystick(event.device_index)
                self.joysticks[joy.get_instance_id()] = joy
                self.get_logger().info(f"Joystick {joy.get_name()} 연결됨")
            if event.type == pygame.JOYBUTTONDOWN:
                #self.get_logger().info(f"Button {event.button} 눌림")
                if event.button == 3:
                    self.accel_button = True
                    self.accel_start_time = time.time()
                    for joy in self.joysticks.values():
                        joy.rumble(0.5, 0.5, 500)
                if event.button == 7:
                    self.reverse_input = not self.reverse_input
                    for joy in self.joysticks.values():
                        joy.rumble(0.5, 0.5, 500)
                if event.button == 0:
                    self.break_button = True
                    self.break_start_time = time.time()
                    for joy in self.joysticks.values():
                        joy.rumble(0.5, 0.5, 500)
            if event.type == pygame.JOYAXISMOTION:
                if event.axis == 0:
                    self.steer_input = event.value / 4
            if event.type == pygame.JOYBUTTONUP:
                if event.button == 3:
                    self.accel_button = False
                    self.accel_input = 0.0
                if event.button == 0:
                    self.break_button = False
                    self.break_input = 0.0
        if self.accel_button:
            duration = time.time() - self.accel_start_time
            self.accel_input = (np.clip(math.exp(duration*3),-1,10)) * 0.1
            self.get_logger().info(f"가속값: {self.accel_input:.4f}")
        if self.break_button:
            duration = time.time() - self.break_start_time
            self.break_input = (np.clip(math.exp(duration*3),-1,10)) * 0.1
            self.get_logger().info(f"가속값: {self.break_input:.4f}")
    def stat_callback(self,msg):
        Euclidean = self.linear_to_Euclidean(msg.acceleration.linear.x, msg.acceleration.linear.y,msg.acceleration.linear.z)
    def linear_to_Euclidean(self,x,y,z):
        Euclidean = math.sqrt(x**2 + y**2+ z**2)
        return Euclidean

def main(args=None):
    rclpy.init(args=args)
    carla_control = CarlaControl()
    rclpy.spin(carla_control)
    carla_control.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()