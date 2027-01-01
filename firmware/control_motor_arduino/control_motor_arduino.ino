/*
  PRUEBA_OPEN_LOOP_MIN — Lazo abierto + telemetría ligera
  Encoder A/B en D2/D3, PWM OC1B en D10, DIR en D4
  Serie 250000. Telemetría: "DP:<n>;DT:<ms>"
  Comandos:
    CMD:<-255..255>   -> PWM directo (sin slew/ni filtros)
    ZERO              -> encoderCount = 0
    READ              -> imprime POS:<cuentas>
    FREQ:<ms>         -> periodo telemetría (por defecto 20 ms)
*/

#include <Arduino.h>

// ===== Pines =====
constexpr uint8_t PIN_ENC_A = 2;
constexpr uint8_t PIN_ENC_B = 3;
constexpr uint8_t PIN_PWM   = 10;   // OC1B (Timer1)
constexpr uint8_t PIN_DIR   = 4;

// ===== Estado encoder / telemetría =====
volatile long encoderCount = 0;
long lastReportCount = 0;
volatile unsigned long lastTelemMs = 0;

uint16_t telemetry_dt_ms = 20;      // ajustable con FREQ
const float PPR = 510.0f;           // solo informativo si lo usas en mensajes

// ===== PWM 31.25 kHz (Timer1) =====
const uint16_t PWM_TOP = 511;
const int16_t  PWM_LIM = 255;

int16_t cmd_target = 0;             // mando actual (PWM signed)

// ---- ISR Encoder: A en RISING, lee B para el sentido ----
void encoderISR_A() {
  bool b = digitalRead(PIN_ENC_B);
  encoderCount += b ? 1 : -1;
}

// ---- PWM ----
void setupPwmTimer1() {
  pinMode(PIN_PWM, OUTPUT);
  TCCR1A = _BV(COM1B1) | _BV(WGM11);
  TCCR1B = _BV(WGM13)  | _BV(WGM12) | _BV(CS10);
  ICR1   = PWM_TOP;
  OCR1B  = 0;
}
void applyPwmSigned_raw(int16_t pwm8) {
  if (pwm8 >  PWM_LIM) pwm8 =  PWM_LIM;
  if (pwm8 < -PWM_LIM) pwm8 = -PWM_LIM;
  digitalWrite(PIN_DIR, (pwm8 >= 0) ? HIGH : LOW);
  uint8_t mag = (uint8_t)abs(pwm8);
  uint16_t duty = (uint16_t)((uint32_t)mag * PWM_TOP / 255u);
  OCR1B = duty;
}

// ---- Serie / parser sencillo ----
static char rxLine[48];
uint8_t rxLen = 0;

void processLine(const char* line) {
  if (strncmp(line, "CMD:", 4) == 0) {
    long v = atol(line + 4);
    if (v >  PWM_LIM) v =  PWM_LIM;
    if (v < -PWM_LIM) v = -PWM_LIM;
    cmd_target = (int16_t)v;
    // (sin eco para no cargar el puerto)
    return;
  }
  if (strncmp(line, "ZERO", 4) == 0) {
    noInterrupts(); encoderCount = 0; interrupts();
    lastReportCount = 0;
    Serial.println(F("OK:ZERO"));
    return;
  }
  if (strncmp(line, "READ", 4) == 0) {
    long pos; noInterrupts(); pos = encoderCount; interrupts();
    Serial.print(F("POS:")); Serial.println(pos);
    return;
  }
  if (strncmp(line, "FREQ:", 5) == 0) {
    long ms = atol(line + 5);
    if (ms < 1) ms = 1;
    telemetry_dt_ms = (uint16_t)ms;
    Serial.print(F("OK:FREQ=")); Serial.println(telemetry_dt_ms);
    return;
  }
}
void readSerialNonBlocking() {
  while (Serial.available()) {
    char c = (char)Serial.read();
    if (c == '\r') continue;
    if (c == '\n') {
      rxLine[rxLen] = '\0';
      if (rxLen > 0) processLine(rxLine);
      rxLen = 0;
    } else {
      if (rxLen < sizeof(rxLine) - 1) rxLine[rxLen++] = c;
      else rxLen = 0;
    }
  }
}

// ---- Telemetría ligera: DP;DT ----
void sendTelemetryIfDue() {
  unsigned long now = millis();
  if (now - lastTelemMs >= telemetry_dt_ms) {
    unsigned long dt_ms = now - lastTelemMs;
    lastTelemMs = now;
    long cur; noInterrupts(); cur = encoderCount; interrupts();
    long dp = cur - lastReportCount;
    lastReportCount = cur;

    Serial.print(F("DP:"));  Serial.print(dp);
    Serial.print(F(";DT:")); Serial.println(dt_ms);
  }
}

// ===== Setup / Loop =====
void setup() {
  Serial.begin(250000);                 // << 250 000 baudios
  while (!Serial && millis() < 2000) {}

  pinMode(PIN_DIR, OUTPUT);
  digitalWrite(PIN_DIR, HIGH);

  pinMode(PIN_ENC_A, INPUT_PULLUP);
  pinMode(PIN_ENC_B, INPUT_PULLUP);

  setupPwmTimer1();
  attachInterrupt(digitalPinToInterrupt(PIN_ENC_A), encoderISR_A, RISING);

  lastTelemMs = millis();
  Serial.println(F(">> OPEN_LOOP_MIN listo. Telemetría DP;DT, CMD sin eco."));
}

void loop() {
  readSerialNonBlocking();
  applyPwmSigned_raw(cmd_target);   // salida directa
  sendTelemetryIfDue();
}
