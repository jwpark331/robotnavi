"""매핑: Gazebo + slam_toolbox(online async) + 정해진 경로 주행 → 지도 저장 후 종료.

    ros2 launch cliff_demo mapping.launch.py map_path:=<저장 경로(확장자 없이)>
"""
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, EmitEvent, IncludeLaunchDescription, RegisterEventHandler
from launch.event_handlers import OnProcessExit
from launch.events import Shutdown
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    pkg = get_package_share_directory("cliff_demo")
    slam_cfg = os.path.join(get_package_share_directory("slam_toolbox"), "config", "mapper_params_online_async.yaml")
    builder = Node(package="cliff_demo", executable="map_builder", output="screen",
                   parameters=[{"use_sim_time": True, "map_path": LaunchConfiguration("map_path")}])
    return LaunchDescription([
        DeclareLaunchArgument("map_path", default_value=os.path.join(pkg, "maps", "city_hall")),
        DeclareLaunchArgument("gui", default_value="false"),
        # 12-02: 월드 경로 (기본 = 지금까지와 같은 city_hall.world). v8 새 월드(aws1.world) 매핑용
        DeclareLaunchArgument("world", default_value=os.path.join(pkg, "worlds", "city_hall.world")),
        IncludeLaunchDescription(PythonLaunchDescriptionSource(os.path.join(pkg, "launch", "sim.launch.py")),
                                 launch_arguments={"gui": LaunchConfiguration("gui"), "world": LaunchConfiguration("world")}.items()),
        Node(package="slam_toolbox", executable="async_slam_toolbox_node", name="slam_toolbox", output="log",
             parameters=[slam_cfg, {"use_sim_time": True, "max_laser_range": 8.0, "map_update_interval": 1.0,
                                    "minimum_travel_distance": 0.2, "minimum_travel_heading": 0.2,
                                    # 12-02: CLIFF_ODOM_SOURCE=1(odom = Gazebo 실제 위치)일 때는 스캔 매칭을 끈다 → 정확한 자세에 실제 라이다 점만 찍음 (90 m 경로에서 지도가 기울어진 일 뒤)
                                    "use_scan_matching": os.environ.get("CLIFF_ODOM_SOURCE", "0") != "1"}]),
        builder,
        RegisterEventHandler(OnProcessExit(target_action=builder, on_exit=[EmitEvent(event=Shutdown())])),
    ])
