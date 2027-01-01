# MOTOR/CONTROL_MOTOR/src/app/controller/plotting_bridge.py
try:
    from CONTROL_MOTOR.src.app.plotting import plot_velocity, plot_position
except Exception:
    from ..plotting import plot_velocity, plot_position

from ..modes import ControlMode

def plot_on_stop(gui, t_hist, th_hist, w_hist, ref_hist, mode: ControlMode):
    try:
        want_vel = hasattr(gui, "plot_velocity_requested") and gui.plot_velocity_requested()
        want_pos = hasattr(gui, "plot_position_requested") and gui.plot_position_requested()
        if want_vel and len(t_hist) > 1:
            ref = ref_hist if mode is ControlMode.VELOCIDAD else None
            plot_velocity(t_hist, w_hist, ref=ref)
        if want_pos and len(t_hist) > 1:
            ref = ref_hist if mode is ControlMode.POSICION else None
            plot_position(t_hist, th_hist, ref=ref)
    except Exception:
        pass
