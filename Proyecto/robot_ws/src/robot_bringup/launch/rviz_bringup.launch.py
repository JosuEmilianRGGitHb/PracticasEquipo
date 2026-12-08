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
  Configura e inicia la visualizacion del robot RRR en RViz,
  incluyendo una interfaz para modificar manualmente sus juntas.
  """

  # Localiza el paquete que contiene el URDF y la configuracion de RViz.
  description_path = get_package_share_directory(
    "robot_description"
  )

  # Construye las rutas a la descripcion del robot y a la configuracion
  # que RViz utilizara al iniciar.
  urdf_path = description_path + "/urdf/robot_rrr.urdf"
  rviz_path = description_path + "/rviz/rviz.conf.rviz"

  # Procesa el archivo URDF mediante Xacro. El resultado se prepara
  # como una cadena de texto para el parametro robot_description.
  urdf_xacro = Command(["xacro ", urdf_path])
  # Crea un diccionario de parámetros que contiene la descripción
  # URDF del robot como texto
  urdf_param = {
    "robot_description":
      ParameterValue(urdf_xacro, value_type=str)
  }

  # ==================== NODOS ====================

  # Nodo de RViz: abre la herramienta de visualizacion y carga
  # el archivo de configuracion especificado mediante el argumento -d.
  rviz_node = Node(
    package="rviz2",
    executable="rviz2",
    arguments=["-d", rviz_path]
  )

  # Robot State Publisher: recibe la descripcion del robot y publica
  # las transformaciones entre los eslabones a partir de los estados
  # de las juntas.
  robot_description_node = Node(
    package="robot_state_publisher",
    executable="robot_state_publisher",
    parameters=[urdf_param]
  )

  # Joint State Publisher GUI:  Interfaz que permite modificar manualmente 
  # los ángulos de las juntas y publicarlos mediante el tópico /joint_states.
  joint_publisher_node = Node(
    package="joint_state_publisher_gui",
    executable="joint_state_publisher_gui"
  )

  # Agrupa los tres nodos para iniciarlos con un solo comando.
  launch_description = LaunchDescription([
    rviz_node,
    robot_description_node,
    joint_publisher_node
  ])
  
# Devuelve las acciones que ejecutará el sistema launch de ROS2
  return launch_description
