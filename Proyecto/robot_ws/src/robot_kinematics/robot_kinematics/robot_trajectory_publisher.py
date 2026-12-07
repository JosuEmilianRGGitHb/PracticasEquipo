#!/usr/bin/env python3
"""
Nodo ROS 2 que recibe objetivos cartesianos y publica trayectorias articulares.

Utiliza la clase Robot del módulo Kinematics para calcular las posiciones de
las juntas y publica las muestras en el tópico /joint_states_goals.
"""
import rclpy
from rclpy.node import Node
from robot_kinematics.Kinematics import Robot
from geometry_msgs.msg import Twist, PointStamped
from sensor_msgs.msg import JointState


class PublicadorTrayectoria(Node):
    """Recibe objetivos del efector final y publica posiciones articulares."""

    def __init__(self):
        """Inicializa el nodo, el modelo del robot y sus comunicaciones ROS 2."""
        super().__init__("nodo_publicador")

        # Crear el modelo cinemático que calculará las trayectorias.
        self.robot = Robot()

        # Recibir objetivos cartesianos mediante mensajes Twist.
        self.sub_twist = self.create_subscription(
            Twist, "/goals_twist", self.twist_callback, 1
        )

        # Recibir objetivos desde puntos seleccionados en RViz.
        self.sub_ps = self.create_subscription(
            PointStamped, "/clicked_point", self.ps_callback, 1
        )

        # Publicar las posiciones articulares deseadas.
        self.js_pub = self.create_publisher(
            JointState, "/joint_states_goals", 1
        )

        # Leer las posiciones articulares actuales del robot.
        self.js_sub = self.create_subscription(
            JointState, "/joint_states", self.js_callback, 10
        )

        # Evitar iniciar otra trayectoria mientras se publica la actual.
        self.is_moving = False

        # Preparar el mensaje con los nombres de las tres juntas.
        self.joint_state_msg = JointState()
        self.joint_state_msg.name = [
            "shoulder_joint", "arm_joint", "forearm_joint"
        ]

    def twist_callback(self, msg: Twist):
        """Procesa un objetivo Twist y calcula la trayectoria desde el estado actual."""
        if self.is_moving:
            return

        self.is_moving = True
        self.get_logger().info("Posición recibida: {}".format(str(msg.linear)))

        # Calcular la trayectoria desde los ángulos actuales hasta el objetivo.
        self.robot.def_tray(
            th_i=(
                self.js_current.position[0],
                self.js_current.position[1],
                self.js_current.position[2]
            ),
            xi_f=(msg.linear.x, msg.linear.z, msg.angular.y)
        )

        # Registrar las posiciones finales calculadas para el efector y las juntas.
        self.get_logger().info(
            "Posición final EF: {}".format(
                self.robot.xi_m[:, self.robot.muestras - 1]
            )
        )
        self.get_logger().info(
            "Posición final juntas: {}".format(
                self.robot.th_m[:, self.robot.muestras - 1]
            )
        )

        # Mostrar gráficas de la trayectoria cartesiana y articular.
        self.robot.imp_tray()
        self.robot.imp_junt()

        # Iniciar la publicación periódica de las muestras articulares.
        self.current_pos = 0
        self.timer_pub = self.create_timer(
            self.robot.dt, self.timer_pub_callback
        )

    def ps_callback(self, msg: PointStamped):
        """Procesa un punto seleccionado en RViz y fija beta en cero."""
        if self.is_moving:
            return

        self.is_moving = True
        self.get_logger().info("Posición recibida: {}".format(str(msg.point)))

        # Calcular la trayectoria desde la postura actual hasta el punto seleccionado.
        self.robot.def_tray(
            th_i=(
                self.js_current.position[0],
                self.js_current.position[1],
                self.js_current.position[2]
            ),
            xi_f=(msg.point.x, msg.point.z, 0)
        )

        # Registrar las posiciones finales calculadas.
        self.get_logger().info(
            "Posición final EF: {}".format(
                self.robot.xi_m[:, self.robot.muestras - 1]
            )
        )
        self.get_logger().info(
            "Posición final juntas: {}".format(
                self.robot.th_m[:, self.robot.muestras - 1]
            )
        )

        # Iniciar el temporizador que publicará las muestras de la trayectoria.
        self.current_pos = 0
        self.timer_pub = self.create_timer(
            self.robot.dt, self.timer_pub_callback
        )

    def timer_pub_callback(self):
        """Publica la siguiente muestra de posiciones articulares."""
        # Asignar al mensaje la marca de tiempo actual.
        self.joint_state_msg.header.stamp = self.get_clock().now().to_msg()

        # Copiar los ángulos de la muestra actual al mensaje JointState.
        self.joint_state_msg.position = [
            float(self.robot.th_m[0, self.current_pos]),
            float(self.robot.th_m[1, self.current_pos]),
            float(self.robot.th_m[2, self.current_pos])
        ]

        # Publicar las posiciones articulares deseadas.
        self.js_pub.publish(self.joint_state_msg)

        # Avanzar al siguiente índice de la trayectoria.
        self.current_pos += 1

        # Liberar el movimiento al alcanzar la condición de término definida.
        if self.current_pos == (self.robot.muestras - 1):
            self.is_moving = False
            self.timer_pub.destroy()

    def js_callback(self, msg: JointState):
        """Guarda el último estado articular recibido desde /joint_states."""
        self.js_current = msg


def main():
    """Inicializa ROS 2 y mantiene activo el nodo."""
    try:
        rclpy.init()
        publicador = PublicadorTrayectoria()
        rclpy.spin(publicador)
        rclpy.shutdown()
    except KeyboardInterrupt as e:
        print(e)


if __name__ == "__main__":
    main()
