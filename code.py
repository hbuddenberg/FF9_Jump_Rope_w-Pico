import time

import board
import digitalio
import usb_hid

# ==============================================================================
# 🏷️ MARCA DE VERSIÓN
# ==============================================================================
VERSION = "v1.0.0"

# ==============================================================================
# ⚙️ VARIABLES DE CALIBRACIÓN (Con micro-balance de eliminación de deriva)
# ==============================================================================
latency = 0.761

a = 0.667
b = 0.532
c = 0.466
d = 0.433  # Sincronizado a 26 frames exactos (Pasa la barrera del 186-190)
e = 0.383
g = 0.400  # Ritmo rápido para acumular adelanto seguro
g2 = 0.4003  # 🎯 AJUSTE: Bajado de 0.4010 a 0.4003 para una micro-compensación ultra suave

delay = 0.1
currentInterval = a
extraTime = 0
balancer = 0
start = 0.0

# 🎯 AJUSTE DE BÚFER: Subido a 100 para capturar un rango de ~40 segundos antes del Ctrl+C
BUFFER_SIZE = 100
telemetry_buffer = []

# ==============================================================================
# 🛠️ CONFIGURACIÓN DE HARDWARE (EMULACIÓN DE SWITCH GAMEPAD)
# ==============================================================================
led = digitalio.DigitalInOut(board.LED)
led.direction = digitalio.Direction.OUTPUT

gamepad = usb_hid.devices[0]
NEUTRAL = b"\x00\x00\x08\x80\x80\x80\x80\x00"
PRESS_A = b"\x04\x00\x08\x80\x80\x80\x80\x00"
PRESS_B = b"\x02\x00\x08\x80\x80\x80\x80\x00"


def sync(press_delay):
    led.value = True
    gamepad.send_report(PRESS_B)
    time.sleep(press_delay)
    gamepad.send_report(NEUTRAL)
    led.value = False


def enter(press_delay):
    led.value = True
    gamepad.send_report(PRESS_A)
    time.sleep(press_delay)
    gamepad.send_report(NEUTRAL)
    led.value = False


def wait(i):
    global currentInterval, balancer, delay, extraTime

    timer = time.monotonic() - start
    if i == 1:
        currentInterval = a
    elif i == 21:
        currentInterval = b
        balancer = 0
    elif i == 51:
        currentInterval = c
        balancer = 0
    elif i == 101:
        currentInterval = d
        balancer = 0
    elif i == 201:
        currentInterval = e
        delay = 0.07
        balancer = 0
    elif i == 260:
        extraTime = 0.02
        balancer = 0
    elif i == 301:
        currentInterval = g
        balancer = 0
    elif i == 500 or i == 800:
        currentInterval = g2  # Entra el contrapeso micro-lento de 0.4003s
    elif i == 600 or i == 900:
        currentInterval = g  # Vuelve el ritmo rápido de 0.4000s

    if i > 1:
        # MOTOR HÍBRIDO: Espera ultra-precisa con bucle activo para el tramo crítico
        target_time = start + currentInterval + balancer + extraTime
        remaining = target_time - time.monotonic()

        if remaining > 0:
            if remaining > 0.005:
                time.sleep(remaining - 0.005)  # Reposo seguro
            while time.monotonic() < target_time:
                pass  # Bloqueo activo de CPU


def input_jump(i):
    global start, balancer, extraTime
    full_time = time.monotonic() - start - extraTime
    start = time.monotonic()
    if i > 1:
        balancer += currentInterval - full_time
    enter(delay)
    extraTime = 0


# ==============================================================================
# 🚀 EJECUCIÓN DEL MOTOR
# ==============================================================================

print("\n" + "=" * 65)
print(f"🤖 INICIALIZANDO BOT FF9 - VERSIÓN: {VERSION}")
print("=" * 65 + "\n")

# [FASE 1] USB Handshake
print(f"[{VERSION}] [1/3] Esperando reconocimiento USB (15s)...")
sync(delay)
for seg in range(15, 0, -1):
    led.value = True
    time.sleep(0.5)
    led.value = False
    time.sleep(0.5)
print(f"[{VERSION}] [OK] Mando emulado reconocido por la Switch.")

# [FASE 2] Cuenta regresiva de 10 segundos
print(f"\n[{VERSION}] [2/3] ¡TIENES 10 SEGUNDOS PARA PREPARAR A VIVI!")
# Habla con la niña y pasa el primer diálogo
enter(delay)
enter(delay)
for seg in range(5, 0, -1):
    print(f"[{VERSION}]        -> Iniciando saltos en {seg + 5} segundos...")
    led.value = True
    time.sleep(0.5)
    led.value = False
    time.sleep(0.5)

print(f"\n[{VERSION}] [2/3] ¡TIENES 5 SEGUNDOS PARA PREPARAR A VIVI!")
# Acepta jugar e inicia la transición a la soga
enter(delay)
for seg in range(5, 0, -1):
    print(f"[{VERSION}]        -> Iniciando saltos en {seg} segundos...")
    led.value = True
    time.sleep(0.5)
    led.value = False
    time.sleep(0.5)

# [FASE 3] Arranque desde el "!"
print(f"\n[{VERSION}] [3/3] ¡Gatillando primer salto físico (Salto 0) con Botón A!")
enter(delay)

print(f"[{VERSION}] Esperando ventana de latencia calibrada: {latency}s...")
time.sleep(latency)

start = time.monotonic()
print(
    f"\n[{VERSION}] 🤫 ¡EQUILIBRIO FINO ACTIVO! Corriendo con micro-compensaciones..."
)
print(
    "      (Cuando Vivi se caiga, presiona Ctrl+C en la web para el Crash Dump de 100 saltos)"
)
print("-" * 65)

try:
    for i in range(1, 1005):
        log_entry = f"[RAM-LOG] Salto: {i} | Botón: A | Intervalo: {currentInterval:.4f}s | Balancer: {balancer:.6f}s"
        telemetry_buffer.append(log_entry)

        if len(telemetry_buffer) > BUFFER_SIZE:
            telemetry_buffer.pop(0)

        wait(i)
        input_jump(i)

    print("\n" + "=" * 65)
    print(f"🎉 [ÉXITO] ¡SECUENCIA DE 1000 SALTOS COMPLETADA CON ÉXITO! 🎉")
    print("=" * 65)

except KeyboardInterrupt:
    print("\n\n" + "!" * 65)
    print(f"🛑 DETECCIÓN DE PARADA (KeyboardInterrupt)")
    print("Telemetría de los últimos instantes antes de detener el código:")
    print("!" * 65)
    for entry in telemetry_buffer:
        print(entry)
    print("!" * 65 + "\n")

finally:
    gamepad.send_report(NEUTRAL)
    led.value = False
