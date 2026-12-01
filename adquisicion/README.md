# Medición de temperaturas de una barra

Arduino Uno clásico (ATmega328P), seis LM35 y un DHT11. El programa muestra temperaturas en vivo y una tabla con las últimas 500 muestras; conserva todas las muestras de la sesión en memoria para exportarlas a texto tabulado. No calcula por sí mismo el coeficiente convectivo.

## Conexiones

| Sensor | Señal | Alimentación |
|---|---|---|
| LM35 nodo 1 | A0 | +Vs a 5 V; GND a GND |
| LM35 nodo 2 | A1 | +Vs a 5 V; GND a GND |
| LM35 nodo 3 | A2 | +Vs a 5 V; GND a GND |
| LM35 nodo 4 | A3 | +Vs a 5 V; GND a GND |
| LM35 nodo 5 | A4 | +Vs a 5 V; GND a GND |
| LM35 nodo 6 | A5 | +Vs a 5 V; GND a GND |
| DHT11 | DATA a D8 | VCC a 5 V; GND a GND |

Todos comparten GND. Verificá el pinout del encapsulado exacto antes de alimentar; no deduzcas el orden por el aspecto del sensor.

Si el DHT11 es el sensor suelto de cuatro patas, requiere una resistencia pull-up de 10 kΩ entre DATA y 5 V; su pata NC queda libre. Un módulo de tres pines habitualmente ya la incorpora: comprobá su placa. Esta conexión no necesita amplificador ni adaptador digital. Referencia: [guía de conexión de Adafruit](https://learn.adafruit.com/dht/connecting-to-a-dhtxx-sensor).

El LM35 entrega 10 mV/°C; la conversión implementada es `T = ADC_promedio × VREF × 100 / 1024 + offset`. Ver [fabricante TI](https://www.ti.com/product/LM35). El circuito directo de alimentación simple se usa para temperaturas positivas; no mide correctamente temperaturas negativas sin un circuito adicional.

## Cargar el sketch

1. Abrí `arduino/temperaturas_barra/temperaturas_barra.ino` en Arduino IDE.
2. En el gestor de bibliotecas instalá **DHT sensor library by Adafruit** y **Adafruit Unified Sensor**.
3. Seleccioná Arduino Uno y el puerto USB (en esta computadora se detectó `/dev/cu.usbserial-140`).
4. Cargá el sketch y cerrá el monitor serie antes de usar Python.

La comunicación es a 115200 baudios. No se carga automáticamente sobre el programa actual de la placa.

## Ejecutar la interfaz

Desde esta carpeta:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python monitor.py
```

Necesitás Python con Tkinter. Si `python3 -m tkinter` no abre una ventana, instalá el soporte Tk correspondiente a tu distribución de Python.

1. Seleccioná el puerto; Actualizar vuelve a buscar dispositivos.
2. Ingresá el intervalo en segundos, entre 2 y 86400. Se acepta coma o punto decimal; se redondea a milisegundos.
3. Presioná **Iniciar**. La apertura del puerto puede reiniciar el Uno; se esperan 2,5 s y luego la primera muestra llega tras el intervalo seleccionado.
4. **Finalizar** detiene la adquisición y conserva las mediciones.
5. **Guardar .txt** exporta todas las muestras recibidas hasta ese momento. Podés guardar durante la adquisición y volver a guardar al finalizar.

Iniciar una nueva sesión reemplaza las muestras anteriores, con confirmación si quedan datos sin guardar. Al cerrar se ofrece guardarlas. No hay guardado automático: para ensayos largos guardá periódicamente.

## Archivo de salida

Texto UTF-8 con encabezado, columnas separadas por tabuladores y punto decimal:

- `fecha_hora`: hora local de recepción en la computadora, con milisegundos.
- `tiempo_s`: segundos monotónicos desde la confirmación de inicio, medidos en la computadora; incluye el retardo de transmisión.
- `arduino_ms`: contador `millis()` del Uno al comenzar la adquisición analógica; vuelve a cero al reiniciar y desborda aproximadamente cada 49,7 días.
- `ventana_adc_ms`: duración del barrido/promedio de los seis canales.
- `nodo_1_C` … `nodo_6_C`: temperaturas LM35 en °C.
- `T_ambiente_C`: temperatura DHT11 en °C, o `nan` si falló.
- `estado_dht`: `OK` o `ERROR`. Un error del DHT11 no detiene la lectura de los LM35.

## Alcance experimental

El Uno tiene un solo ADC multiplexado: A0–A5 se leen secuencialmente, no en simultaneidad eléctrica. Se realizan 16 barridos y se promedian 16 conversiones útiles por canal; se descarta una conversión tras cada cambio de canal. La ventana completa suele ser del orden de 20 ms y se registra en cada fila. Las temperaturas quedan agrupadas como una muestra. La lectura del DHT11 ocurre después del barrido y tiene su propia respuesta térmica. Ver [referencia de analogRead](https://github.com/arduino/reference-en/blob/master/Language/Functions/Analog%20IO/analogRead.adoc).

El intervalo mínimo es 2 s para respetar el mínimo de la [biblioteca DHT de Adafruit](https://github.com/adafruit/DHT-sensor-library/blob/master/DHT.cpp); no se presentan lecturas ambientales almacenadas como mediciones nuevas de mayor frecuencia. El DHT11 tiene precisión y resolución limitadas: consultá su especificación para evaluar la incertidumbre de T_nodo − T_ambiente.

La referencia DEFAULT es la alimentación del ADC. Medí 5V contra GND con un multímetro y reemplazá `VREF = 5.000` por ese valor antes de cargar. Con 5 V y 10 bits, un paso ADC equivale aproximadamente a 0,488 °C en un LM35; mostrar decimales y promediar reduce fluctuaciones, pero no garantiza esa precisión. `OFFSET_C` permite incorporar una corrección individual determinada por calibración.

Antes del ensayo, colocá los seis LM35 a igual temperatura y comparalos con una referencia. Un canal desconectado puede dar una temperatura aparentemente válida: el ADC no detecta automáticamente sensores abiertos. Fijá cada sensor con buen contacto térmico y aislamiento eléctrico respecto de la barra; ubicá el DHT11 fuera de la influencia directa del calentador para que represente el aire ambiente. Para determinar pérdidas convectivas también necesitás geometría, posiciones de los nodos, propiedades del material y condiciones de borde; considerá la influencia de radiación y conducción por soportes.

## Vistas durante la medición

Los botones de selección **Datos en vivo**, **Temperatura vs. tiempo** y **Temperatura vs. nodos** cambian la vista sin detener la adquisición ni borrar muestras. Las tarjetas superiores siempre muestran las últimas temperaturas.

- **Datos en vivo:** tabla de las últimas 500 muestras.
- **Temperatura vs. tiempo:** una curva por nodo y una curva discontinua para el ambiente; utiliza todo el historial de la sesión. Los errores DHT aparecen como huecos en la curva ambiental.
- **Temperatura vs. nodos:** una curva de los seis nodos por cada instante registrado. El color indica el tiempo según la barra lateral; el último perfil se resalta en rojo. Una línea discontinua muestra el último ambiente válido de esa muestra, si está disponible. El eje horizontal enumera nodos, no distancias: no presupone un espaciado físico uniforme.

Ambas gráficas se actualizan al recibir muestras y quedan disponibles al finalizar. La barra de herramientas permite ampliar, desplazar y guardar la figura. Una nueva muestra o un cambio de vista restablece el encuadre automático. El guardado `.txt` incluye todas las muestras independientemente de la vista seleccionada. Con sesiones muy extensas, dibujar todos los perfiles puede volver lenta la vista de nodos.

Si ya habías instalado las dependencias, volvé a ejecutar `python -m pip install -r requirements.txt` para incorporar Matplotlib. No hace falta modificar ni volver a cargar el sketch.

## Habilitar canales y reiniciar

Cada tarjeta tiene una casilla **Habilitado**, modificable durante la medición. Al desmarcarla, el canal se oculta de la tabla y de las gráficas y su tarjeta indica **Deshabilitado**. Al volver a habilitarlo se muestra su historial completo. Los nodos deshabilitados dejan huecos en el perfil para no unir posiciones separadas como si fueran contiguas. La selección se conserva al reiniciar.

Estas casillas controlan la visualización: el Arduino sigue adquiriendo todos los canales y el `.txt` conserva todas las temperaturas originales, incluso de canales ocultos.

**Reiniciar medidas** borra la tabla y las curvas y vuelve el tiempo de sesión a cero. Si la adquisición está activa continúa con el mismo intervalo y conexión; si está detenida, queda detenida. Antes de borrar datos sin guardar ofrece guardarlos, descartarlos o cancelar. `arduino_ms` sigue siendo el contador original del dispositivo. No requiere volver a cargar el sketch.
