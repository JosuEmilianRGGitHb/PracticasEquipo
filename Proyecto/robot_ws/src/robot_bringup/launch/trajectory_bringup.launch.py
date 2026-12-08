#!/usr/bin/env python3

# LaunchDescription agrupa las acciones que se ejecutaran al iniciar
# este archivo launch.
from launch import LaunchDescription

# Node permite declarar los nodos de ROS 2 que se desean iniciar.
from launch_ros.actions import Node

# Obtiene la ruta de instalacion de un paquete de ROS 2.
from ament_index_python import get_package_share_directory

# Command permite ejecutar Xacro para procesar la descripcion del robot.
from launch.substitutions import Command

# Define explicitamente el tipo del parametro que recibira el nodo.
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
  """
  Configura e inicia los nodos necesarios para gener trayectorias,
  Configura e inicia los nodos necesarios para calcular trayectorias,
  publicar referencias articulares y visualizar el robot RRR.
  """

  # Localiza el paquete que contiene el URDF y la configuracion de RViz.
  description_path = get_package_share_directory(
    "robot_description"
  )

  # Construye las rutas del archivo URDF que describe el robot
  # y del archivo que contiene la configuración visual de RViz
  urdf_path = description_path + "/urdf/robot_rrr.urdf"
  rviz_path = description_path + "/rviz/rviz.conf.rviz"

  # Procesa el archivo URDF mediante Xacro y prepara el resultado
  # como una cadena de texto para el parametro robot_description.
  urdf_xacro = Command(["xacro ", urdf_path])
  urdf_param = {
    "robot_description":
      ParameterValue(urdf_xacro, value_type=str)
  }

  # ==================== NODOS ====================
  # Nodo de RViz: abre la visualizacion del robot y carga
  # la configuracion indicada en rviz_path.
  rviz_node = Node(
    package="rviz2",
    executable="rviz2",
    arguments=["-d", rviz_path]
  )

  # Robot State Publisher: recibe el modelo URDF y publica las
  # transformaciones entre los eslabones a partir de los estados
  # articulares disponibles.
  robot_description_node = Node(
    package="robot_state_publisher",
    executable="robot_state_publisher",
    parameters=[urdf_param]
  )

  # Nodo de cinematica: ejecuta trajectory_publisher del paquete
  # robot_kinematics, que calcula trayectorias y publica referencias
  # articulares para el resto del sistema.
  kinematics_node = Node(
    package="robot_kinematics",
    executable="trajectory_publisher"
  )

  # Nodo de hardware: inicia el ejecutable robot_hardware el cual
  # simula el movimiento de las juntas. Su comportamiento
  # concreto depende de la implementacion de ese nodo.
  hardware_node = Node(
    package="robot_hardware",
    executable="robot_hardware"
  )

  # Agrupa los cuatro nodos para iniciarlos con un solo comando.
  launch_description = LaunchDescription([
    rviz_node,
    robot_description_node,
    kinematics_node,
    hardware_node
  ])

# Devuelve las acciones que ejecutará ROS2.
  return launch_description
