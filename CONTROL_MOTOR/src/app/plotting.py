# CONTROL_MOTOR/src/app/plotting.py
import matplotlib.pyplot as plt

def plot_position(time_s, pos_rad, ref=None):
    """
    Dibuja posición vs tiempo. Opcionalmente, referencia 'ref' (lista mismo tamaño).
    """
    plt.figure()
    plt.title("Posición vs tiempo")
    plt.xlabel("Tiempo [s]")
    plt.ylabel("Posición [rad]")
    plt.plot(time_s, pos_rad, label="θ medida")
    if ref is not None:
        plt.plot(time_s, ref, linestyle="--", label="θ ref")
    plt.grid(True)
    plt.legend()
    plt.tight_layout()
    plt.show()

def plot_velocity(time_s, vel_rad_s, ref=None):
    """
    Dibuja velocidad vs tiempo. Opcionalmente, referencia 'ref' (lista mismo tamaño).
    """
    plt.figure()
    plt.title("Velocidad vs tiempo")
    plt.xlabel("Tiempo [s]")
    plt.ylabel("ω [rad/s]")
    plt.plot(time_s, vel_rad_s, label="ω medida")
    if ref is not None:
        plt.plot(time_s, ref, linestyle="--", label="ω ref")
    plt.grid(True)
    plt.legend()
    plt.tight_layout()
    plt.show()
