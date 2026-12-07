#!/usr/bin/env python3
"""
Módulo de cinemática y generación de trayectorias para un robot planar RRR.

La clase Robot calcula la posición del efector final, obtiene el Jacobiano y
genera una trayectoria cartesiana suave. Después transforma las velocidades
cartesianas en velocidades articulares y estiman  las posiciones de las juntas.
"""
from sympy import *
import matplotlib.pyplot as plt


class Robot:
    """Representa un robot de tres juntas rotacionales (RRR)."""

    def __init__(self, l: tuple[float] = (0.3, 0.3, 0.3)):
        """Inicializa la geometría y las expresiones simbólicas del robot.

        Args:
            l: Longitudes de los tres eslabones, expresadas en metros.
        """
        # Variables simbólicas que representan los ángulos de las juntas.
        th1, th2, th3 = symbols("theta_1,theta_2,theta_3")

        # Transformaciones homogéneas entre la base, los eslabones y el efector.
        T_0_1 = self.tr_h(gamma=pi/2, act=th1)
        T_1_2 = self.tr_h(x=l[0], act=th2)
        T_2_3 = self.tr_h(x=l[1], act=th3)
        T_3_p = self.tr_h(x=l[2])

        # Transformación total desde la base hasta el efector final.
        T_0_p = T_0_1 * T_1_2 * T_2_3 * T_3_p
        T_0_p = simplify(T_0_p)

        # Vector de postura del efector final: X, Z y orientación beta.
        xi_0_p = Matrix([T_0_p[0, 3],
                         T_0_p[2, 3],
                         th1 + th2 + th3
        ])

        # Jacobiano: relaciona velocidades articulares y cartesianas.
        J = Matrix([[
            diff(xi_0_p, th1),
            diff(xi_0_p, th2),
            diff(xi_0_p, th3)
        ]])
        J_inv = J.inv()

        # Variables simbólicas para las velocidades cartesianas.
        x_dot, z_dot, beta_dot = symbols("x_dot, z_dot, beta_dot")

        # Polinomio de quinto grado para interpolar una trayectoria suave.
        t = symbols("t")
        a_0, a_1, a_2, a_3, a_4, a_5 = symbols(
            "a_0, a_1, a_2, a_3, a_4, a_5"
        )
        #el polinomio se llama lambda
        lam = a_0 + a_1*t + a_2*t**2 + a_3*t**3 + a_4*t**4 + a_5*t**5
        lam_dot = diff(lam, t)
        lam_dot_dot = diff(lam_dot, t)

        # Guardar expresiones y variables para utilizarlas en los demás métodos.
        self.th1, self.th2, self.th3 = th1, th2, th3
        self.xi_0_p = xi_0_p
        self.J_inv = J_inv
        self.x_dot, self.z_dot, self.beta_dot = x_dot, z_dot, beta_dot
        self.a_0, self.a_1, self.a_2 = a_0, a_1, a_2
        self.a_3, self.a_4, self.a_5 = a_3, a_4, a_5
        self.t = t
        self.lam, self.lam_dot, self.lam_dot_dot = lam, lam_dot, lam_dot_dot

    def def_tray(self, t_f: float = 2, frec: float = 15,
                 th_i: tuple[float] = (0.1, 0.1, 0.1),
                 xi_f: tuple[float] = (0.6, 0.1, 0)):
        """Calcula una trayectoria desde una postura inicial hasta una final.

        Args:
            t_f: Duración de la trayectoria en segundos.
            frec: Frecuencia de muestreo en Hz.
            th_i: Ángulos articulares iniciales en radianes.
            xi_f: Posición X, Z y orientación beta finales.
        """
        # Calcular la postura cartesiana inicial a partir de los ángulos iniciales.
        xi_i = self.xi_0_p.subs({
            self.th1: th_i[0],
            self.th2: th_i[1],
            self.th3: th_i[2]
        })

        # Definir el intervalo de muestreo y el número de muestras.
        self.dt = 1.0 / frec
        self.muestras = t_f * frec + 1

        # Condiciones del polinomio: posición, velocidad y aceleración
        # al inicio y al final de la trayectoria.
        eq1 = self.lam.subs({self.t: 0})
        eq2 = self.lam.subs({self.t: t_f}) - 1
        eq3 = self.lam_dot.subs({self.t: 0})
        eq4 = self.lam_dot.subs({self.t: t_f})
        eq5 = self.lam_dot_dot.subs({self.t: 0})
        eq6 = self.lam_dot_dot.subs({self.t: t_f})
        solutions = solve(
            (eq1, eq2, eq3, eq4, eq5, eq6),
            (self.a_0, self.a_1, self.a_2, self.a_3, self.a_4, self.a_5)
        )

        # Sustituir los coeficientes calculados en el polinomio y sus derivadas.
        lam_s = self.lam.subs(solutions)
        lam_dot_s = self.lam_dot.subs(solutions)
        lam_dot_dot_s = self.lam_dot_dot.subs(solutions)

        # Ecuaciones de posición, velocidad y aceleración del efector final.
        xi_f = Matrix([xi_f[0], xi_f[1], xi_f[2]])
        xi_eq = xi_i + (xi_f - xi_i) * lam_s
        xi_dot_eq = (xi_f - xi_i) * lam_dot_s
        xi_dot_dot_eq = (xi_f - xi_i) * lam_dot_dot_s

        # Crear el vector de tiempos y las matrices para almacenar las muestras.
        t_m = Matrix.zeros(1, self.muesmuestrastras)
        for i in range(self.muestras):
            t_m[i] = self.dt * i

        xi_m = Matrix.zeros(3, self.muestras)
        xi_dot_m = Matrix.zeros(3, self.muestras)
        xi_dot_dot_m = Matrix.zeros(3, self.muestras)

        # Evaluar posición, velocidad y aceleración cartesianas en cada instante.
        for i in range(self.muestras):
            xi_m[:, i] = xi_eq.subs({self.t: t_m[i]})
            xi_dot_m[:, i] = xi_dot_eq.subs({self.t: t_m[i]})
            xi_dot_dot_m[:, i] = xi_dot_dot_eq.subs({self.t: t_m[i]})

        print("Posición inicial del EF: ")
        print(xi_m[:, 0])
        print("Posición final del EF: ")
        print(xi_m[:, self.muestras - 1])

        # Usar el Jacobiano inverso para relacionar velocidades cartesianas y articulares.
        th_dot_eq = self.J_inv * Matrix([
            self.x_dot, self.z_dot, self.beta_dot
        ])

        # Reservar matrices para posiciones, velocidades y aceleraciones articulares.
        th_m = Matrix.zeros(3, self.muestras)
        th_dot_m = Matrix.zeros(3, self.muestras)
        th_dot_dot_m = Matrix.zeros(3, self.muestras)

        # Establecer los ángulos articulares iniciales.
        th_m[:, 0] = Matrix([th_i[0], th_i[1], th_i[2]])

        # Calcular velocidades articulares y avanzar posiciones con Euler.
        for i in range(self.muestras):
            th_dot_m[:, i] = th_dot_eq.subs({
                self.th1: th_m[0, i], 
                self.th2: th_m[1, i],
                self.th3: th_m[2, i],
                self.x_dot: xi_dot_m[0, i],
                self.z_dot: xi_dot_m[1, i],
                self.beta_dot: xi_dot_m[2, i]
            })
            th_dot_m[:, i] = th_dot_m[:, i].evalf()

            if i < self.muestras - 1:
                th_m[:, i+1] = th_m[:, i] + th_dot_m[:, i] * self.dt

            # Estimar aceleración articular mediante diferencias finitas.
            if i != 0:
                th_dot_dot_m[:, i-1] = (
                    th_dot_m[:, i] - th_dot_m[:, i-1]
                ) / self.dt

        # Guardar los resultados para que otros métodos puedan utilizarlos.
        self.xi_m = xi_m
        self.xi_dot_m = xi_dot_m
        self.xi_dot_dot_m = xi_dot_dot_m
        self.th_m = th_m
        self.th_dot_m = th_dot_m
        self.th_dot_dot_m = th_dot_dot_m
        self.t_m = t_m

    def imp_tray(self):
        """Grafica la trayectoria cartesiana (x, z y orientación beta) del efector final."""
        """Grafica las posiciones X, Z y la orientación del efector final."""
        fig, (x_g, z_g, be_g) = plt.subplots(nrows=1, ncols=3)
        fig.suptitle("Posiciones del efector final")
        x_g.set_title("x")
        z_g.set_title("z")
        be_g.set_title("beta")
        x_g.plot(self.t_m.T, self.xi_m[0, :].T, color="RED")
        z_g.plot(self.t_m.T, self.xi_m[1, :].T, color="green")
        be_g.plot(self.t_m.T, self.xi_m[2, :].T, color=(0, 0, 1))
        plt.show()

    def imp_junt(self):
        """Grafica la evolución temporal de las posiciones articulares de las tres juntas."""
        """Grafica las posiciones angulares de las tres juntas."""
        fig, (th1_g, th2_g, th3_g) = plt.subplots(nrows=1, ncols=3)
        fig.suptitle("Posiciones de las juntas")
        th1_g.set_title("th1")
        th2_g.set_title("th2")
        th3_g.set_title("th3")
        th1_g.plot(self.t_m.T, self.th_m[0, :].T, color="RED")
        th2_g.plot(self.t_m.T, self.th_m[1, :].T, color="green")
        th3_g.plot(self.t_m.T, self.th_m[2, :].T, color=(0, 0, 1))
        plt.show()

    def _pos(self, x=0, y=0, z=0):
        """Construye un vector columna de posición (x, y, z)."""
        """Construye un vector columna que representa una posición 3D."""
        pos = Matrix([[x], [y], [z]])
        return pos

    def _rot(self, gamma: float = 0, beta: float = 0,
             alpha: float = 0, act: Symbol = 0):
        """Construye la rotación combinada de los ejes Z, Y, X y de la junta."""
        R_x = Matrix([
            [1, 0, 0],
            [0, cos(gamma), -sin(gamma)],
            [0, sin(gamma), cos(gamma)]
        ])
        R_y = Matrix([
            [cos(beta), 0, sin(beta)],
            [0, 1, 0],
            [-sin(beta), 0, cos(beta)]
        ])
        R_z = Matrix([
            [cos(alpha), -sin(alpha), 0],
            [sin(alpha), cos(alpha), 0],
            [0, 0, 1]
        ])
        R_act = Matrix([
            [cos(act), -sin(act), 0],
            [sin(act), cos(act), 0],
            [0, 0, 1]
        ])

        # Convención de rotación utilizada para construir la transformación.
        return R_z * R_y * R_x * R_act

    def tr_h(self, x=0, y=0, z=0, gamma: float = 0,
             beta: float = 0, alpha: float = 0, act: Symbol = 0):
        """Forma una matriz homogénea 4x4 con traslación y rotación."""
        pos = self._pos(x, y, z)
        rot = self._rot(gamma, beta, alpha, act)
        tr = Matrix.vstack(
            Matrix.hstack(rot, pos),
            Matrix([0, 0, 0, 1]).T
        )
        return tr


def main():
    """Ejecuta una trayectoria de prueba y muestra sus gráficas."""
    robot = Robot()
    robot.def_tray()
    robot.imp_tray()
    robot.imp_junt()


if __name__ == "__main__":
    main()
