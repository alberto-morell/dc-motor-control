import re
import serial
import threading
import time
from collections import deque

TELEM_REGEX = re.compile(
    r"DP:(?P<dp>-?\d+);DT:(?P<dt>\d+)(?:;VEL_RADS:(?P<w>-?\d+(?:\.\d+)?))?(?:;RPM:(?P<rpm>-?\d+(?:\.\d+)?))?",
    re.IGNORECASE,
)

class MotorSerial:
    """Lectura asíncrona de telemetría del Arduino."""
    def __init__(self, port: str, baud: int = 9600, buffer_size: int = 512, timeout: float = 0.1):
        self.port = port
        self.baud = baud
        self.timeout = timeout
        self._ser = None
        self._rx_thread = None
        self._stop = threading.Event()
        self._buf = deque(maxlen=buffer_size)
        self._last_line = ""
        self._last_sample_time = 0.0

    def open(self):
        # Cierra si quedó abierto antes
        if self._ser and getattr(self._ser, "is_open", False):
            try:
                self._ser.close()
            except:
                pass

        # Intento 1: apertura normal
        try:
            self._ser = serial.Serial(self.port, self.baud, timeout=self.timeout)
        except PermissionError:
            # Libera puerto y reintenta
            try:
                tmp = serial.Serial(self.port, self.baud, timeout=self.timeout)
                tmp.close()
            except:
                pass
            time.sleep(0.4)
            try:
                self._ser = serial.Serial(self.port, self.baud, timeout=self.timeout, exclusive=False)
            except Exception as e:
                raise e

        # Pulso de reset DTR/RTS
        try:
            self._ser.setDTR(False); self._ser.setRTS(False)
            time.sleep(0.05)
            self._ser.setDTR(True);  self._ser.setRTS(True)
        except Exception:
            pass

        # Limpieza inicial de buffers E/S
        try:
            self._ser.reset_input_buffer()
            self._ser.reset_output_buffer()
        except Exception:
            pass

        time.sleep(2.0)  # tiempo de reset Arduino
        self._stop.clear()
        self._rx_thread = threading.Thread(target=self._rx_loop, daemon=True)
        self._rx_thread.start()

    def close(self):
        self._stop.set()
        if self._rx_thread and self._rx_thread.is_alive():
            self._rx_thread.join(timeout=1.0)
        if self._ser and self._ser.is_open:
            self._ser.close()

    def write_line(self, line: str):
        if self._ser and self._ser.is_open:
            try:
                self._ser.write((line.strip() + "\r\n").encode("ascii"))
            except Exception:
                pass

    def clear_buffers(self):
        """Vacía buffers de entrada y el deque interno."""
        try:
            if self._ser and self._ser.is_open:
                self._ser.reset_input_buffer()
                self._ser.reset_output_buffer()
        except Exception:
            pass
        self._buf.clear()
        self._last_line = ""
        self._last_sample_time = 0.0

    def _rx_loop(self):
        while not self._stop.is_set():
            try:
                line = self._ser.readline().decode(errors="ignore").strip()
            except Exception:
                line = ""
            if not line:
                continue
            self._last_line = line
            m = TELEM_REGEX.search(line.replace(" ", ""))
            if m:
                dp = int(m.group("dp"))
                dt = int(m.group("dt"))
                w = m.group("w")
                rpm = m.group("rpm")
                ts = time.time()
                self._buf.append({
                    "dp": dp,
                    "dt_ms": dt,
                    "w_rad_s": float(w) if w is not None else None,
                    "rpm": float(rpm) if rpm is not None else None,
                    "raw": line,
                    "t": ts,
                })
                self._last_sample_time = ts

    def get_latest(self):
        """Última muestra parseada o None."""
        return self._buf[-1] if self._buf else None

    def get_buffer(self):
        return list(self._buf)

    @property
    def last_line(self):
        return self._last_line

    @property
    def last_sample_time(self):
        return self._last_sample_time
