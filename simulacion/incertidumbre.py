"""ALGORITMO DE PROPAGACIÓN DE ERRORES ABSOLUTOS.
1. Leer las medidas originales.
2. Ajustar los datos sin perturbaciones.
3. Perturbar una entrada por vez y volver a ajustar.
4. Calcular derivadas por diferencias centradas.
5. Sumar valor absoluto de sensibilidad por error de entrada.
6. Escribir solamente tablas DAT y explicación TXT.
"""
import os
import simular


def evaluar(entradas, tiempos, medidas, ambientes):
    """Corregir los sensores, reconstruir la condición inicial y reajustar."""
    simular.D = entradas[7]
    simular.L = entradas[8]
    corregidas = []
    for muestra in range(len(medidas)):
        fila = []
        for nodo in range(6):
            fila.append(medidas[muestra][nodo] + entradas[nodo])
        corregidas.append(fila)
    aire = []
    for temperatura in ambientes:
        aire.append(temperatura + entradas[6])
    posiciones = simular.posiciones_uniformes(simular.L, 6)
    beta, predicciones = simular.ajustar_beta(tiempos, corregidas, posiciones, aire)
    if beta <= 0:
        raise ValueError("El tiempo caracteristico requiere beta positivo.")
    h = beta * simular.RHO * simular.CP * simular.D / 4.0
    tau = 1.0 / beta
    error_ajuste = simular.rmse(predicciones, corregidas)
    conduccion = simular.simulate(tiempos, corregidas[0], posiciones, aire, 0.0)
    error_conduccion = simular.rmse(conduccion, corregidas)
    resultados = [beta, h, tau, error_ajuste, error_conduccion]
    return resultados, predicciones


def main():
    base = os.path.dirname(os.path.abspath(__file__))
    salida = os.path.join(base, "resultados_montaje")
    os.makedirs(salida, exist_ok=True)
    ruta = os.path.join(base, "datos", "temperaturas_20261127_200143.txt")
    tiempos, medidas, ambientes = simular.leer_datos(ruta)
    longitud_original = simular.L
    diametro_original = simular.D
    entradas = [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, diametro_original, longitud_original]
    limites = [2.0, 2.0, 2.0, 2.0, 2.0, 2.0, 2.0, 0.000025, 0.000025]
    pasos = [0.05, 0.05, 0.05, 0.05, 0.05, 0.05, 0.05, 0.00001, 0.00001]
    nombres = ["nodo_1_C", "nodo_2_C", "nodo_3_C", "nodo_4_C", "nodo_5_C", "nodo_6_C", "ambiente_C", "diametro_m", "longitud_m"]
    nombres_salida = ["beta_s_1", "h_W_m2K", "tau_s", "RMSE_ajuste_C", "RMSE_conduccion_C"]
    simular.printf("Paso 1: ajuste central.\n")
    centrales, prediccion_central = evaluar(entradas, tiempos, medidas, ambientes)
    errores = [0.0] * 5
    bandas = []
    for muestra in range(len(tiempos)):
        bandas.append([0.0] * 6)
    sensibilidades = []
    try:
        for numero in range(len(entradas)):
            simular.printf("Paso 2: perturbacion %d de %d, %s.\n", numero + 1, len(entradas), nombres[numero])
            positivas = entradas.copy()
            negativas = entradas.copy()
            positivas[numero] = positivas[numero] + pasos[numero]
            negativas[numero] = negativas[numero] - pasos[numero]
            resultado_mas, prediccion_mas = evaluar(positivas, tiempos, medidas, ambientes)
            resultado_menos, prediccion_menos = evaluar(negativas, tiempos, medidas, ambientes)
            derivadas = []
            for salida_numero in range(5):
                derivada = (resultado_mas[salida_numero] - resultado_menos[salida_numero]) / (2.0 * pasos[numero])
                derivadas.append(derivada)
                contribucion = abs(derivada) * limites[numero]
                errores[salida_numero] = errores[salida_numero] + contribucion
            sensibilidades.append(derivadas)
            for muestra in range(len(tiempos)):
                for nodo in range(6):
                    derivada = (prediccion_mas[muestra][nodo] - prediccion_menos[muestra][nodo]) / (2.0 * pasos[numero])
                    bandas[muestra][nodo] = bandas[muestra][nodo] + abs(derivada) * limites[numero]
    finally:
        simular.L = longitud_original
        simular.D = diametro_original
    with open(os.path.join(salida, "incertidumbre.txt"), "w", encoding="utf-8") as archivo:
        simular.fprintf(archivo, "PROPAGACION DE ERRORES ABSOLUTOS\n")
        simular.fprintf(archivo, "Regla: Delta f = suma de |df/dz| por Delta z.\n")
        simular.fprintf(archivo, "Aproximacion local de primer orden; no es un intervalo exacto no lineal.\n")
        simular.fprintf(archivo, "Sensor: limite de 2 C; geometria: media division de 0.05 mm.\n")
        simular.fprintf(archivo, "No incluye Vref, exactitud del calibre, propiedades del cobre, contacto ni retardo.\n\n")
        for numero in range(5):
            simular.fprintf(archivo, "%s = %.12g +/- %.12g\n", nombres_salida[numero], centrales[numero], errores[numero])
            simular.printf("%s = %.10g +/- %.10g\n", nombres_salida[numero], centrales[numero], errores[numero])
    with open(os.path.join(salida, "sensibilidades.dat"), "w", encoding="utf-8") as archivo:
        simular.fprintf(archivo, "entrada\tvalor\tlimite\tpaso")
        for nombre in nombres_salida:
            simular.fprintf(archivo, "\td_%s\tcontribucion_%s", nombre, nombre)
        simular.fprintf(archivo, "\n")
        for numero in range(len(entradas)):
            simular.fprintf(archivo, "%s\t%.12g\t%.12g\t%.12g", nombres[numero], entradas[numero], limites[numero], pasos[numero])
            for salida_numero in range(5):
                valor = sensibilidades[numero][salida_numero]
                simular.fprintf(archivo, "\t%.12g\t%.12g", valor, abs(valor) * limites[numero])
            simular.fprintf(archivo, "\n")
    with open(os.path.join(salida, "bandas_prediccion.dat"), "w", encoding="utf-8") as archivo:
        simular.fprintf(archivo, "t_s")
        for nodo in range(1, 7):
            simular.fprintf(archivo, "\tdelta_modelo_nodo_%d_C", nodo)
        simular.fprintf(archivo, "\n")
        for muestra in range(len(tiempos)):
            simular.fprintf(archivo, "%.6f", tiempos[muestra])
            for nodo in range(6):
                simular.fprintf(archivo, "\t%.9f", bandas[muestra][nodo])
            simular.fprintf(archivo, "\n")
    simular.printf("Paso 3: escritos incertidumbre.txt, sensibilidades.dat y bandas_prediccion.dat.\n")


if __name__ == "__main__":
    main()
