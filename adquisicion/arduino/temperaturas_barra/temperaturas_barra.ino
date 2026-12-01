/* ALGORITMO DE ADQUISICION: seis LM35 y un DHT11.
   1. Esperar orden START con intervalo en milisegundos.
   2. Barrer los seis canales y promediar 16 conversiones utiles.
   3. Leer el sensor ambiental.
   4. Enviar una fila compatible con el programa de adquisicion.
   5. Repetir hasta recibir STOP.
*/
#include <DHT.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

DHT ambiente(8, DHT11);
const unsigned char canales[6] = {A0, A1, A2, A3, A4, A5};
const float referencia = 5.000;
const float correcciones[6] = {0, 0, 0, 0, 0, 0};
const unsigned char repeticiones = 16;
char comando[40];
unsigned char longitud = 0;
bool descartar = false;
bool midiendo = false;
unsigned long intervalo = 2000;
unsigned long anterior = 0;
FILE salida_serie;

int enviar_caracter(char caracter, FILE *archivo) {
  Serial.write(caracter);
  return 0;
}

void interpretar_comando() {
  comando[longitud] = '\0';
  if (strcmp(comando, "STOP") == 0) {
    midiendo = false;
    printf("STOPPED\n");
  }
  else if (strncmp(comando, "START,", 6) == 0) {
    char *fin;
    unsigned long valor = strtoul(comando + 6, &fin, 10);
    if (fin != comando + 6 && *fin == '\0' && valor >= 2000 && valor <= 86400000UL) {
      intervalo = valor;
      anterior = millis();
      midiendo = true;
      printf("STARTED\n");
    }
    else {
      printf("ERROR,intervalo\n");
    }
  }
}

void setup() {
  Serial.begin(115200);
  // En AVR, dirigir printf a la conexion serie.
  fdev_setup_stream(&salida_serie, enviar_caracter, NULL, _FDEV_SETUP_WRITE);
  stdout = &salida_serie;
  analogReference(DEFAULT);
  ambiente.begin();
  printf("READY\n");
}

void loop() {
  // PASO 1. Recibir una linea completa de comando, sin desbordar el buffer.
  while (Serial.available()) {
    char caracter = Serial.read();
    if (caracter == '\r') {
      continue;
    }
    if (caracter == '\n') {
      if (!descartar) {
        interpretar_comando();
      }
      longitud = 0;
      descartar = false;
    }
    else if (!descartar) {
      if (longitud < sizeof(comando) - 1) {
        comando[longitud] = caracter;
        longitud = longitud + 1;
      }
      else {
        descartar = true;
      }
    }
  }
  unsigned long ahora = millis();
  if (!midiendo) {
    return;
  }
  if ((unsigned long)(ahora - anterior) < intervalo) {
    return;
  }
  anterior = ahora;
  // PASO 2. Barrido secuencial: el Uno dispone de un ADC multiplexado.
  unsigned long inicio = millis();
  unsigned long sumas[6] = {0, 0, 0, 0, 0, 0};
  for (unsigned char vuelta = 0; vuelta < repeticiones; vuelta = vuelta + 1) {
    for (unsigned char nodo = 0; nodo < 6; nodo = nodo + 1) {
      analogRead(canales[nodo]);
      sumas[nodo] = sumas[nodo] + analogRead(canales[nodo]);
    }
  }
  unsigned long ventana = millis() - inicio;
  // PASO 3. Leer la temperatura ambiental.
  float temperatura_ambiente = ambiente.readTemperature();
  // PASO 4. Escribir por printf. En AVR se convierte primero el float a texto:
  // printf con %f no esta habilitado en la configuracion habitual del Uno.
  printf("DATA,%lu,%lu", inicio, ventana);
  for (unsigned char nodo = 0; nodo < 6; nodo = nodo + 1) {
    float promedio = sumas[nodo] / (float)repeticiones;
    float temperatura = promedio * referencia * 100.0 / 1024.0 + correcciones[nodo];
    char texto[20];
    dtostrf(temperatura, 0, 3, texto);
    printf(",%s", texto);
  }
  if (isnan(temperatura_ambiente)) {
    printf(",nan,ERROR\n");
  }
  else {
    char texto[20];
    dtostrf(temperatura_ambiente, 0, 2, texto);
    printf(",%s,OK\n", texto);
  }
}
