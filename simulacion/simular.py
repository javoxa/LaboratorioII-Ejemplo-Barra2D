"""ALGORITMO: leer medidas, resolver calor, ajustar beta y verificar.
La simulación y el ajuste utilizan solamente la biblioteca estándar de Python.
Las figuras se generan por separado mediante figuras_paper.py.
"""
import argparse
import math
import os

L = 0.495
D = 0.008
K = 401.0
RHO = 8933.0
CP = 385.0
ALPHA = K / (RHO * CP)
BASE = os.path.dirname(os.path.abspath(__file__))


def printf(formato, *valores):
    """Salida de consola con formato tipo C."""
    print(formato % valores, end="")


def fprintf(archivo, formato, *valores):
    """Salida a archivo con formato tipo C."""
    archivo.write(formato % valores)


def leer_datos(ruta):
    """PASO 1. Leer y comprobar las columnas del registro original."""
    tiempos = []
    temperaturas = []
    ambientes = []
    with open(ruta, "r", encoding="utf-8") as archivo:
        nombres = archivo.readline().strip().split("\t")
        indices_nodos = []
        for numero in range(1, 7):
            nombre = "nodo_%d_C" % numero
            indices_nodos.append(nombres.index(nombre))
        indice_reloj = nombres.index("arduino_ms")
        indice_ambiente = nombres.index("T_ambiente_C")
        indice_estado = nombres.index("estado_dht")
        reloj_inicial = None
        reloj_anterior = None
        for linea in archivo:
            if linea.strip() == "":
                continue
            columnas = linea.strip().split("\t")
            reloj = float(columnas[indice_reloj])
            if reloj_inicial is None:
                reloj_inicial = reloj
            if reloj_anterior is not None:
                if reloj <= reloj_anterior:
                    raise ValueError("El reloj debe avanzar sin reinicios.")
            reloj_anterior = reloj
            fila = []
            for indice in indices_nodos:
                valor = float(columnas[indice])
                if not math.isfinite(valor):
                    raise ValueError("Temperatura de nodo invalida.")
                fila.append(valor)
            ambiente = float(columnas[indice_ambiente])
            if columnas[indice_estado] != "OK" or not math.isfinite(ambiente):
                raise ValueError("DHT invalido: revisar datos antes de simular.")
            tiempos.append((reloj - reloj_inicial) / 1000.0)
            temperaturas.append(fila)
            ambientes.append(ambiente)
    if len(tiempos) < 2:
        raise ValueError("Se requieren por lo menos dos muestras.")
    return tiempos, temperaturas, ambientes


def interpolar(posiciones, valores, punto):
    """Interpolación lineal con extensión constante en los extremos."""
    if punto <= posiciones[0]:
        return valores[0]
    ultimo = len(posiciones) - 1
    if punto >= posiciones[ultimo]:
        return valores[ultimo]
    for indice in range(ultimo):
        if punto <= posiciones[indice + 1]:
            fraccion = (punto - posiciones[indice]) / (posiciones[indice + 1] - posiciones[indice])
            return valores[indice] + fraccion * (valores[indice + 1] - valores[indice])
    raise ValueError("No se encontro el intervalo de interpolacion.")


def posiciones_uniformes(longitud, cantidad):
    posiciones = []
    for indice in range(cantidad):
        posiciones.append(longitud * indice / (cantidad - 1))
    return posiciones


def simulate(times, initial, positions, ambient, beta, nx=51, safety=0.85,
             end_loss=False, return_field=False):
    """PASO 2. Avanzar el campo mediante Euler explícito.
    Se usan dos listas para que todas las actualizaciones lean el paso anterior.
    Se conserva el nombre de la función para facilitar la comparación de versiones.
    """
    x = posiciones_uniformes(L, nx)
    dx = L / (nx - 1)
    gamma = 0.0
    if end_loss:
        gamma = beta * D / (2.0 * dx)
    dt_max = safety / (2.0 * ALPHA / (dx * dx) + beta + gamma)
    campo = []
    anterior = []
    for punto in x:
        anterior.append(interpolar(positions, initial, punto))
    campo.append(anterior.copy())
    # Preparar una sola vez los pesos para observar el campo en los sensores.
    indices = []
    pesos = []
    for posicion in positions:
        indice = int(posicion / dx)
        if indice >= nx - 1:
            indice = nx - 2
        peso = (posicion - x[indice]) / dx
        indices.append(indice)
        pesos.append(peso)
    predicciones = []
    predicciones.append(initial.copy())
    for muestra in range(1, len(times)):
        intervalo = times[muestra] - times[muestra - 1]
        cantidad_pasos = int(math.ceil(intervalo / dt_max))
        dt = intervalo / cantidad_pasos
        r = ALPHA * dt / (dx * dx)
        for paso in range(cantidad_pasos):
            fraccion = paso / cantidad_pasos
            aire = ambient[muestra - 1] + fraccion * (ambient[muestra] - ambient[muestra - 1])
            siguiente = [0.0] * nx
            # Interior: balance conductor y pérdida lateral.
            for indice in range(1, nx - 1):
                laplaciano = anterior[indice - 1] - 2.0 * anterior[indice] + anterior[indice + 1]
                perdida = beta * (anterior[indice] - aire)
                siguiente[indice] = anterior[indice] + r * laplaciano - dt * perdida
            # Extremos: semivolumen y pérdida por la cara terminal.
            siguiente[0] = anterior[0] + 2.0 * r * (anterior[1] - anterior[0])
            siguiente[0] = siguiente[0] - dt * (beta + gamma) * (anterior[0] - aire)
            ultimo = nx - 1
            siguiente[ultimo] = anterior[ultimo] + 2.0 * r * (anterior[ultimo - 1] - anterior[ultimo])
            siguiente[ultimo] = siguiente[ultimo] - dt * (beta + gamma) * (anterior[ultimo] - aire)
            anterior = siguiente
        fila = []
        for sensor in range(len(positions)):
            indice = indices[sensor]
            valor = anterior[indice] + pesos[sensor] * (anterior[indice + 1] - anterior[indice])
            fila.append(valor)
        predicciones.append(fila)
        if return_field:
            campo.append(anterior.copy())
    if return_field:
        return predicciones, x, campo, dt_max
    return predicciones


def suma_cuadrados(predicciones, medidas):
    suma = 0.0
    for muestra in range(1, len(medidas)):
        for nodo in range(6):
            diferencia = predicciones[muestra][nodo] - medidas[muestra][nodo]
            suma = suma + diferencia * diferencia
    return suma


def rmse(predicciones, medidas):
    cantidad = (len(medidas) - 1) * 6
    return math.sqrt(suma_cuadrados(predicciones, medidas) / cantidad)


def ajustar_beta(tiempos, medidas, posiciones, ambientes, nx=51, extremos_libres=True):
    """PASO 3. Minimizar J(beta) por sección áurea en [0, 0.1].
    Como se ajusta un único parámetro no se necesita un optimizador externo.
    Se supone que J tiene un mínimo en este intervalo para el ensayo estudiado.
    """
    def objetivo(beta):
        calculado = simulate(tiempos, medidas[0], posiciones, ambientes, beta,
                             nx=nx, end_loss=extremos_libres)
        return suma_cuadrados(calculado, medidas)
    izquierda = 0.0
    derecha = 0.1
    razon = (math.sqrt(5.0) - 1.0) / 2.0
    punto_1 = derecha - razon * (derecha - izquierda)
    punto_2 = izquierda + razon * (derecha - izquierda)
    valor_1 = objetivo(punto_1)
    valor_2 = objetivo(punto_2)
    iteracion = 0
    while derecha - izquierda > 1.0e-11 and iteracion < 100:
        if valor_1 < valor_2:
            derecha = punto_2
            punto_2 = punto_1
            valor_2 = valor_1
            punto_1 = derecha - razon * (derecha - izquierda)
            valor_1 = objetivo(punto_1)
        else:
            izquierda = punto_1
            punto_1 = punto_2
            valor_1 = valor_2
            punto_2 = izquierda + razon * (derecha - izquierda)
            valor_2 = objetivo(punto_2)
        iteracion = iteracion + 1
    beta = (izquierda + derecha) / 2.0
    valor_minimo = objetivo(beta)
    # Comparar también con ambos extremos permitidos del intervalo.
    for candidato in [0.0, 0.1]:
        valor = objetivo(candidato)
        if valor < valor_minimo:
            beta = candidato
            valor_minimo = valor
    predicciones = simulate(tiempos, medidas[0], posiciones, ambientes, beta,
                           nx=nx, end_loss=extremos_libres)
    return beta, predicciones


def diferencia_maxima(primera, segunda):
    mayor = 0.0
    for fila in range(len(primera)):
        for columna in range(len(primera[fila])):
            diferencia = abs(primera[fila][columna] - segunda[fila][columna])
            if diferencia > mayor:
                mayor = diferencia
    return mayor


def main():
    """SECUENCIA PRINCIPAL: entradas -> simulación -> ajuste -> verificación -> archivos."""
    argumentos = argparse.ArgumentParser(description=__doc__)
    argumentos.add_argument("--datos", default=os.path.join(BASE, "datos", "temperaturas_20261127_200143.txt"))
    argumentos.add_argument("--posiciones-cm", type=float, nargs=6)
    argumentos.add_argument("--extremos", choices=["aislados", "libres"], default="libres")
    argumentos.add_argument("--error-lm35", type=float, default=2.0)
    argumentos.add_argument("--nx", type=int, default=51)
    argumentos.add_argument("--salida", default=os.path.join(BASE, "resultados_montaje"))
    opciones = argumentos.parse_args()
    if opciones.nx < 3:
        argumentos.error("Se requieren por lo menos tres puntos de malla.")
    if opciones.error_lm35 <= 0:
        argumentos.error("El error del LM35 debe ser positivo.")
    posiciones = posiciones_uniformes(L, 6)
    if opciones.posiciones_cm is not None:
        posiciones = []
        for valor in opciones.posiciones_cm:
            posiciones.append(valor / 100.0)
    for indice in range(6):
        if posiciones[indice] < 0 or posiciones[indice] > L:
            argumentos.error("Posicion fuera de la barra.")
        if indice > 0:
            if posiciones[indice] <= posiciones[indice - 1]:
                argumentos.error("Las posiciones deben ser crecientes.")
    tiempos, medidas, ambientes = leer_datos(opciones.datos)
    extremos_libres = opciones.extremos == "libres"
    printf("Paso 1: leidas %d muestras.\n", len(tiempos))
    conduccion = simulate(tiempos, medidas[0], posiciones, ambientes, 0.0, nx=opciones.nx)
    beta, ajuste = ajustar_beta(tiempos, medidas, posiciones, ambientes, opciones.nx, extremos_libres)
    h = beta * RHO * CP * D / 4.0
    printf("Paso 2: beta = %.10g s^-1; h = %.6f W/(m2 K).\n", beta, h)
    refinado = simulate(tiempos, medidas[0], posiciones, ambientes, beta,
                        nx=2 * opciones.nx - 1, end_loss=extremos_libres)
    paso_menor = simulate(tiempos, medidas[0], posiciones, ambientes, beta,
                          nx=opciones.nx, safety=0.425, end_loss=extremos_libres)
    os.makedirs(opciones.salida, exist_ok=True)
    ruta = os.path.join(opciones.salida, "comparacion.dat")
    with open(ruta, "w", encoding="utf-8") as archivo:
        fprintf(archivo, "t_s\tT_ambiente_C")
        for nombre in ["medido", "conduccion", "ajuste"]:
            for nodo in range(1, 7):
                fprintf(archivo, "\t%s_nodo_%d_C", nombre, nodo)
        fprintf(archivo, "\n")
        for muestra in range(len(tiempos)):
            fprintf(archivo, "%.6f\t%.6f", tiempos[muestra], ambientes[muestra])
            for matriz in [medidas, conduccion, ajuste]:
                for nodo in range(6):
                    fprintf(archivo, "\t%.9f", matriz[muestra][nodo])
            fprintf(archivo, "\n")
    with open(os.path.join(opciones.salida, "resumen.txt"), "w", encoding="utf-8") as archivo:
        fprintf(archivo, "RESULTADOS DEL MODELO EXPLICITO\n")
        fprintf(archivo, "Muestras: %d\nDuracion_s: %.3f\n", len(tiempos), tiempos[-1])
        fprintf(archivo, "Extremos: %s\nPuntos_malla: %d\n", opciones.extremos, opciones.nx)
        fprintf(archivo, "k_W_mK: %.6f\nrho_kg_m3: %.6f\ncp_J_kgK: %.6f\n", K, RHO, CP)
        fprintf(archivo, "alpha_m2_s: %.12g\nbeta_s_1: %.12g\nh_W_m2K: %.9f\n", ALPHA, beta, h)
        fprintf(archivo, "RMSE_conduccion_C: %.9f\nRMSE_ajuste_C: %.9f\n", rmse(conduccion, medidas), rmse(ajuste, medidas))
        fprintf(archivo, "Refinamiento_malla_max_C: %.9f\n", diferencia_maxima(ajuste, refinado))
        fprintf(archivo, "Refinamiento_tiempo_max_C: %.9f\n", diferencia_maxima(ajuste, paso_menor))
        fprintf(archivo, "Limite_LM35_C: %.3f\n", opciones.error_lm35)
    printf("Paso 3: escritos comparacion.dat y resumen.txt.\n")


if __name__ == "__main__":
    main()
