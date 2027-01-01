# IDENTIFICAR_MOTOR/src/app/plotting.py

import matplotlib.pyplot as plt

def plot_velocity_and_ref(t_hist, w_hist, a_hist, kind=None,
                          t_pad=0.001, pre_view=1.00,
                          title="(ω) medida / Amplitud de entrada"):
    """
    Si kind == 'escalon' añade un punto en t=-t_pad con valor 0 y otro en t=0 con el
    primer valor de amplitud. Con pre_view controlas cuánto 'aire' extra se ve antes de 0.
    """
    # Curva de amplitud con “pre-escalón” (solo escalón)
    if kind == "escalon" and t_hist and a_hist:
        t_amp = [-float(t_pad), 0.0] + list(t_hist)
        a_amp = [0.0, a_hist[0]] + list(a_hist)
        # cuánto mostrar por la izquierda (si no lo pasas, usamos 10× t_pad o 0.05 s, lo que sea mayor)
        pre = pre_view if (pre_view is not None) else max(10.0*float(t_pad), 0.05)
        x_left = -pre
    else:
        t_amp = list(t_hist)
        a_amp = list(a_hist)
        x_left = (t_hist[0] if t_hist else 0.0)

    plt.figure(figsize=(10, 5.5))
    plt.plot(t_hist, w_hist, label="ω medida (rad/s)")
    plt.plot(t_amp, a_amp, label="Amplitud de entrada", linestyle="--")

    # Línea vertical en t=0 para que el salto se vea claro
    plt.axvline(0.0, linestyle=":", linewidth=1)

    plt.title(title)
    plt.xlabel("Tiempo (s)")
    plt.ylabel("Magnitud (rad/s y amplitud)")
    plt.grid(True)
    plt.legend(loc="best")

    if t_hist:
        plt.xlim(left=x_left, right=max(t_hist))

    plt.tight_layout()
    plt.show()


def plot_position(t_hist, theta_hist, title="Posición medida"):
    """Posición (rad) vs Tiempo (s)."""
    if not t_hist or not theta_hist:
        return
    import matplotlib.pyplot as plt
    plt.figure(figsize=(10, 5.5))
    plt.plot(t_hist, theta_hist, label="θ medida (rad)")
    plt.title(title)
    plt.xlabel("Tiempo (s)")
    plt.ylabel("Posición (rad)")
    plt.grid(True)
    plt.legend(loc="best")
    plt.tight_layout()
    plt.show()
