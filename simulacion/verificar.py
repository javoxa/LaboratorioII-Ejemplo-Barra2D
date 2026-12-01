"""ALGORITMO DE VERIFICACION: comparar el avance explícito con soluciones conocidas."""
import math
import os
import simular


def main():
    # PRUEBA 1. Modo conductor conocido con extremos aislados.
    posiciones = simular.posiciones_uniformes(simular.L, 51)
    inicial = []
    for posicion in posiciones:
        inicial.append(30.0 + 5.0 * math.cos(math.pi * posicion / simular.L))
    resultado, malla, campo, limite_paso = simular.simulate(
        [0.0, 100.0], inicial, posiciones, [24.0, 24.0], 0.0, return_field=True)
    error_modal = 0.0
    for indice in range(51):
        valor_exacto = 30.0 + 5.0 * math.cos(math.pi * posiciones[indice] / simular.L)
        valor_exacto = 30.0 + (valor_exacto - 30.0) * math.exp(-simular.ALPHA * (math.pi / simular.L) ** 2 * 100.0)
        diferencia = abs(resultado[1][indice] - valor_exacto)
        if diferencia > error_modal:
            error_modal = diferencia
    if error_modal >= 0.01:
        raise AssertionError("No se reproduce el modo conductor de referencia.")
    # PRUEBA 2. Conservar energía usando semivolúmenes en las puntas.
    energia_inicial = 0.0
    energia_final = 0.0
    for indice in range(51):
        peso = 1.0
        if indice == 0 or indice == 50:
            peso = 0.5
        energia_inicial = energia_inicial + peso * campo[0][indice]
        energia_final = energia_final + peso * campo[1][indice]
    diferencia_energia = abs(energia_final - energia_inicial)
    if diferencia_energia >= 1.0e-8:
        raise AssertionError("No se conserva la energia sin perdidas.")
    # PRUEBA 3. Enfriamiento uniforme con solución exponencial.
    sensores = simular.posiciones_uniformes(simular.L, 6)
    tiempo_caracteristico = 1.0 / 1.5e-3
    tasa_referencia = 1.0 / tiempo_caracteristico
    uniforme = simular.simulate([0.0, 100.0], [40.0] * 6, sensores, [24.0, 24.0], tasa_referencia)
    exacto = 24.0 + 16.0 * math.exp(-100.0 / tiempo_caracteristico)
    error_uniforme = abs(uniforme[1][0] - exacto)
    if error_uniforme >= 0.001:
        raise AssertionError("No se reproduce el enfriamiento uniforme.")
    salida = os.path.join(simular.BASE, "resultados_montaje", "verificaciones.txt")
    with open(salida, "w", encoding="utf-8") as archivo:
        simular.fprintf(archivo, "VERIFICACIONES DEL ALGORITMO EXPLICITO\n")
        simular.fprintf(archivo, "Error_modal_max_C: %.10g\n", error_modal)
        simular.fprintf(archivo, "Diferencia_integral_sin_perdidas: %.10g\n", diferencia_energia)
        simular.fprintf(archivo, "Error_uniforme_C: %.10g\n", error_uniforme)
        simular.fprintf(archivo, "Estado: todas las verificaciones pasaron.\n")
    simular.printf("Verificaciones correctas. Resultados en verificaciones.txt.\n")


if __name__ == "__main__":
    main()
