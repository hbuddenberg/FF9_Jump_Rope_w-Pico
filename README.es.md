# FF9 Jump Rope Bot (Raspberry Pi Pico W)

Firmware de CircuitPython para una Raspberry Pi Pico W que emula un gamepad USB y automatiza el minijuego de la cuerda de saltar de Final Fantasy IX (la escena de Vivi en Alexandria), alcanzando ~1000 saltos consecutivos.

Leer en: [English](README.md) | **Español**

![version](https://img.shields.io/badge/version-1.0.0-blue) ![platform](https://img.shields.io/badge/platform-Raspberry%20Pi%20Pico%20W-c90035) ![framework](https://img.shields.io/badge/framework-CircuitPython-3751D6) ![target](https://img.shields.io/badge/target-Nintendo%20Switch-e60012) ![language](https://img.shields.io/badge/language-Python%20(CircuitPython)-3776AB) ![use](https://img.shields.io/badge/use-educational%2Fpersonal-orange)

## Descripción general

Este proyecto convierte una Raspberry Pi Pico W en un gamepad USB HID que juega el minijuego de la cuerda de saltar de FF9 en una consola **Nintendo Switch** (no PS1/PS2/emulador). Al arrancar, la Pico W se presenta como un controlador **HORI HORIPAD S** (`VID = 0x0F0D`, `PID = 0x00C1`) y, a continuación, ejecuta una máquina de estados de temporización calibrada a mano que pulsa el botón de salto en sincronía con el ritmo del juego.

El motor de temporización refleja las rampas de dificultad del juego: el intervalo entre pulsaciones cambia en saltos específicos a medida que el minijuego acelera y desacelera. Un acumulador de compensación de deriva mantiene la sincronía durante tiradas largas, y un pequeño búfer de telemetría en RAM conserva las últimas ~100 entradas del registro de saltos para análisis de fallos.

## Requisitos de hardware

- **Raspberry Pi Pico W** (la Pico W es necesaria para el comportamiento USB HID utilizado aquí).
- Un **cable USB (datos + alimentación)** para conectar la Pico W al dock de Nintendo Switch o a un puerto USB de la consola.
- Una **Nintendo Switch** con **Final Fantasy IX**.

## Instalación

### 1. Instalar CircuitPython en la Pico W

1. Mantenga pulsado **BOOTSEL** mientras conecta la Pico W a un equipo. Se montará como una unidad llamada `RPI-RP2`.
2. Descargue el UF2 de CircuitPython para la Pico W desde [circuitpython.org/board/raspberry_pi_pico_w/](https://circuitpython.org/board/raspberry_pi_pico_w/).
3. Arrastre el archivo UF2 a la unidad `RPI-RP2`. La placa se reiniciará y se volverá a montar como una unidad llamada **`CIRCUITPY`**.

### 2. Copiar los archivos de firmware

Copie **los dos** archivos, `boot.py` y `code.py`, en la **raíz** de la unidad `CIRCUITPY`.

> **`boot.py` debe estar presente antes de que `code.py` funcione.** `boot.py` se ejecuta una vez al arrancar, *antes* de que USB enumere, y es el único lugar donde se definen el VID/PID suplantado, el descriptor de informe HID personalizado y la llamada `usb_hid.enable(...)`. Si falta `boot.py` o se añadió sin reiniciar, la placa no enumerará como HORI HORIPAD S y el bot no funcionará. Trasladar esta lógica a `code.py` rompe la enumeración USB de forma silenciosa.

### 3. Configurar `settings.toml`

Cree o edite `settings.toml` en la unidad `CIRCUITPY` con las tres claves de entorno. Los valores predeterminados van vacíos:

```toml
CIRCUITPY_WIFI_SSID = ""
CIRCUITPY_WIFI_PASSWORD = ""
CIRCUITPY_WEB_API_PASSWORD = ""
```

> **El WiFi es opcional.** Estas claves solo se necesitan para el flujo de trabajo web / editor serial web de CircuitPython. El bot en sí no requiere red y funciona completamente sin conexión.

### 4. Expulsar y reiniciar

Expulse la unidad `CIRCUITPY`. Al reiniciar, la Pico W enumerará como controlador **HORI HORIPAD S** (`VID = 0x0F0D`, `PID = 0x00C1`).

### 5. Conectar a la Switch

Conecte la Pico W a la Nintendo Switch (dock o puerto USB de la consola) con un cable USB que permita datos.

### 6. (Opcional) Abrir la consola serie

Puede seguir la cuenta atrás y la telemetría en la consola serie de CircuitPython — mediante el [editor Mu](https://codewith.mu/), `screen` / `minicom`, o el editor serial web. La consola serie no es necesaria para que el bot funcione, pero es la forma de ver la cuenta atrás y leer la telemetría en caso de fallo.

## Uso

Una vez conectado y alimentado, el bot se ejecuta automáticamente en tres fases:

1. **Handshake USB (~15 s):** el bot envía una pulsación de B y, a continuación, parpadea el LED mientras la Switch reconoce el controlador emulado.
2. **Cuenta atrás:** una cuenta atrás de 10 segundos seguida de una de 5 segundos, durante las cuales el operador debe situar a **Vivi** junto a la niña de la cuerda y avanzar los diálogos con pulsaciones de A.
3. **Bucle de saltos:** el bot dispara el primer salto físico con una pulsación de A, espera la latencia calibrada (`0.761 s`) y luego ejecuta el bucle de saltos desde el salto `1` hasta `1004`.

Al completarse, el bot imprime un mensaje de 1000 saltos conseguidos. Si pulsa **Ctrl+C** en la consola serie, el bot vuelca las últimas ~100 entradas del registro de saltos del búfer de telemetría en RAM y se detiene. En cualquier salida, el bot envía un informe neutro y apaga el LED.

## Cómo funciona

- **Máquina de estados calibrada.** `code.py` es una máquina de estados afinada a mano en torno al ritmo de la cuerda de saltar de FF9. Las constantes de calibración definen el intervalo entre saltos en cada fase.
- **Transiciones de fase ligadas a las rampas del juego.** Dentro de `wait(i)`, el intervalo cambia en saltos específicos que reflejan la dificultad del minijuego: `1`, `21`, `51`, `101`, `201`, `260`, `301`, `500`, `600`, `800`, `900`.
- **Espera híbrida.** La rutina de espera usa `time.sleep()` para la mayor parte de cada intervalo y, después, un bucle de espera activa sobre `time.monotonic()` para el fragmento final de ~5 ms. El código usa `time.monotonic()` (segundos); no se trata de precisión de nanosegundos.
- **Compensación de deriva.** Un acumulador `balancer` sigue deliberadamente la deriva acumulada (`balancer += currentInterval - full_time`) y la corrige. Es una eliminación de deriva intencional, no un fallo.

## Nota de configuración / calibración

Las constantes en `code.py` — `latency`, `a`, `b`, `c`, `d`, `e`, `g`, `g2` y `delay` — se afinaron a mano contra el juego real:

```python
latency = 0.761
a = 0.667
b = 0.532
c = 0.466
d = 0.433
e = 0.383
g = 0.400
g2 = 0.4003
delay = 0.1
```

Estos **no son parámetros amigables para el usuario**. Son valores de calibración avanzados. Cambiarlos puede desincronizar el bot respecto al juego. Si debe recalibrar (por ejemplo, para una consola con latencia de entrada distinta), cambie **una constante cada vez, con un motivo**, y pruebe en hardware.

## Resolución de problemas

- **Inestabilidad de temporización / saltos perdidos.** Use un cable USB de calidad que permita datos y asegúrese de que la Pico W reciba alimentación estable de 5 V. Un cable deficiente o una caída de tensión desplazan la temporización efectiva.
- **La Switch no reconoce el controlador.** Compruebe que `boot.py` esté presente en la unidad `CIRCUITPY` y que la placa se haya reiniciado *después* de copiarlo. La identidad USB se configura una sola vez al arrancar; un `boot.py` ausente o desactualizado hará que la placa no enumere como HORI HORIPAD S.
- **No alcanza los 1000 saltos.** Las constantes están calibradas para una configuración concreta. La latencia de entrada propia de cada consola puede requerir recalibrar (ver más arriba; una constante cada vez).

## Archivos del proyecto

- **`boot.py`** — se ejecuta una vez al arrancar, antes de que USB enumere. Define el VID/PID suplantado, el descriptor de informe HID de Switch personalizado de 8 bytes y `usb_hid.enable(...)`.
- **`code.py`** — el bucle principal. La máquina de estados de temporización de la cuerda de saltar calibrada, la lógica de fases, la compensación de deriva y el búfer de telemetría.
- **`settings.toml`** — archivo de entorno/secretos de CircuitPython (claves de WiFi/API web; vacío por defecto, opcional para el bot).
- **`README.md`** — versión en inglés de este documento.
- **`README.es.md`** — este documento (español).

## Limitaciones / aviso

- **Sin pruebas automatizadas, CI, linter ni comprobador de tipos.** `board`, `digitalio` y `usb_hid` son bibliotecas de CircuitPython que solo existen en el dispositivo, por lo que no hay entorno de ejecución local. La verificación es manual, en hardware real (copiar los archivos a `CIRCUITPY`, observar la consola serie / el LED).
- Este proyecto está destinado al **uso educativo y personal**. No hay un archivo `LICENSE` formal en el repositorio.
- El autor no se responsabiliza de ningún uso indebido. Automatizar entradas en una consola que no es suya, o en violación de los términos de un juego, es responsabilidad suya.

## Créditos

Desarrollado por **Hans-Dieter**.
