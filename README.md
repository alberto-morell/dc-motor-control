# Real-time DC motor control

Identification and closed-loop control of a DC motor with an encoder: Arduino firmware, two desktop applications in Python, and model validation in Scilab/Xcos.

![Control application](assets/control_window.png)

I built it as my Bachelor's thesis in Industrial Technologies Engineering at the Universidad Politécnica de Cartagena, presented in December 2025. It replaces a MATLAB/Simulink 2012 laboratory setup with free tools and lowers the sampling period from 0.20 s to 0.02 s.

The work covers:

- firmware for PWM generation and encoder counting, with a text protocol over serial;
- speed estimation and filtering of noisy encoder data;
- PID and lead/lag control running on the PC;
- desktop interfaces in PySide6;
- export of measurements to Scilab to compare them with an Xcos model.

The user interface and most code comments are in Spanish.

## What it does

A launcher opens one of two desktop applications:

- Identification runs open-loop tests with step, ramp or sine inputs. The input is either a PWM value or a target speed converted to PWM through a lookup table.
- Control runs closed-loop speed or position experiments with a PID controller or a lead/lag network, G(s) = Kc (s + z) / (s + p).

Both record the experiment and can export it to Scilab/Xcos, where the measured response is compared with the model in `Validar_modelo.xcos`.

![Identification application](assets/identification_window.png)

The screenshots were taken without hardware connected.

## Architecture

![Block diagram: Scilab/Xcos, PC, Arduino UNO and DC motor](assets/architecture.svg)

The control loop runs on the PC, in a Qt timer on the GUI thread. The Arduino applies the last PWM command it received and reports encoder counts. This is soft real time: Windows gives no timing guarantee. In the sample run in `data/experimento_control_motor.csv` (999 samples), the median period is 20 ms and the longest gap is 43 ms.

Scilab is not part of the loop. It is used after an experiment ends.

| Path | Contents |
|---|---|
| `LAUNCHER/` | Mode selector and PyInstaller spec |
| `IDENTIFICAR_MOTOR/` | Identification application |
| `CONTROL_MOTOR/` | Control application |
| `shared/` | Settings, settings dialog, path lookup |
| `firmware/` | Arduino sketch |
| `tests/` | Tests that run without hardware |
| `assets/` | Images for this README |

## Hardware

| Arduino pin | Function |
|---|---|
| D2 | Encoder A, external interrupt on the rising edge |
| D3 | Encoder B, read inside that interrupt to get the direction |
| D4 | Motor direction |
| D10 | PWM (Timer1, 31.25 kHz) |

The software uses 510 encoder counts per revolution, a value found by trial and error with a tachometer.

### PWM limits

The motor used here takes a PWM of at most 220 (on a scale of 255). The control application limits its output to 200 and the identification application to 120. The control application also sends a pulse of 120 for 0.3 s when an experiment starts, and raises any non-zero output below 20 to 20.

The firmware accepts up to 255 and does not enforce the motor's limit. Check the limit of your own motor and supply before connecting them.

## Serial protocol

250000 baud, text lines.

| PC to Arduino | Effect |
|---|---|
| `CMD:<-255..255>` | Signed PWM, no reply |
| `ZERO` | Resets the encoder count, replies `OK:ZERO` |
| `READ` | Replies `POS:<counts>` |
| `FREQ:<ms>` | Sets the telemetry period, replies `OK:FREQ=<ms>` |

The Arduino sends `DP:<count difference>;DT:<ms>` every period (20 ms by default).

## Speed estimation

Speed is `omega = (2*pi/PPR) * (sum(dp) / sum(dt))`. The two applications filter it differently:

| Application | Filter |
|---|---|
| Identification | 5-sample window, Hampel (9 samples, k = 3.5, downward outliers only), exponential moving average (tau = 0.20 s) |
| Control | Exponential moving average, alpha = 0.25 |

Position is integrated from the unfiltered counts.

## Results from the thesis

The sampling period went from 0.20 s in the MATLAB setup to 0.02 s, 10 times faster.

### Speed control against the MATLAB setup

![Speed against time in Python and in MATLAB](assets/python_vs_matlab.png)

Speed control with Kp = 30 and a reference of 35 rad/s. The two runs use different sampling periods: 0.01 s in Python and 0.10 s in MATLAB. The Python run settles slightly below the reference. Running Python at 0.10 s gave the same oscillation as MATLAB, which points to the sampling period as the cause.

### Effect of the speed filter

![Measured speed without and with the software filter](assets/speed_filtering.png)

Identification runs with input steps of 15 and 30, without the software filter (left) and with it (right). Unfiltered speed noise was about ±0.6 rad/s at a 0.02 s period and ±0.1 rad/s at 0.20 s.

Changing the baud rate from 9600 to 250000 made no significant difference to the noise.

## Running it

The applications target Windows and use Python 3.13.

1. Upload `firmware/control_motor_arduino/control_motor_arduino.ino` to the Arduino.
2. Install the dependencies and start the launcher from the repository root:

```bash
python -m pip install -r requirements.txt
python LAUNCHER/src/launcher.py
```

The serial port defaults to `COM50`. Change it, the Xcos file and the Scilab executable in the advanced settings dialog. The dialog is locked with a password taken from the `MOTOR_CONFIG_PASSWORD` environment variable; the fallback is in `shared/src/advanced_config.py`.

If no Scilab path is set, the applications look in `PATH`, in the Windows program folders and in `SCI`.

### Building the executable

Install PyInstaller, then run this from `LAUNCHER/src`:

```bash
pyinstaller MOTOR.spec
```

Copy `Validar_modelo.xcos` next to the resulting `MOTOR.exe`, or set its path in the settings.

### Tests

```bash
python -m unittest discover -s tests -t .
```

They cover software logic only. Testing closed-loop control needs the motor.

## Limits

- The version in this repository has not been run on the motor. On Windows, the applications run and Scilab loads the generated script.
- Closing the application sends `CMD:0`. In the control application, closing the main window while a plot window is open may not quit, and the experiment then runs until its duration ends. Press the stop button first.
- The firmware has no watchdog. If the PC hangs or the USB link drops, the motor keeps the last PWM command. Keep a way to cut its power.
- A telemetry sample can be counted twice or skipped, because each timer tick reads only the newest one. This affects the integrated position.
- The control application ignores the PPR and filter settings and always uses 510 counts with the filter on.
- The gain compatibility checkbox in the settings has no effect.
- With no Xcos file set in the settings, the identification application does not open Xcos.
- Opening the port and the start pulse block the user interface.

## License

[MIT](LICENSE).
