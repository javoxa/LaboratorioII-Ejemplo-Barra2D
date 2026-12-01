# ALGORITMO DE FIGURAS
# 1. Leer tablas DAT separadas por tabulaciones.
# 2. Crear paneles y recorrer los seis nodos.
# 3. Dibujar medidas, modelos y errores absolutos.
# 4. Guardar figuras para el informe (PDF/PNG son gráficos, no tablas).
"""Figuras vectoriales del artículo, a partir de medidas y predicciones exportadas."""
from pathlib import Path
import os
os.environ.setdefault('MPLCONFIGDIR', '/tmp/barra-mpl')
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

def leer_columnas(ruta):
    columnas = {}
    with open(ruta, "r", encoding="utf-8") as archivo:
        nombres = archivo.readline().strip().split("\t")
        for nombre in nombres:
            columnas[nombre] = []
        for linea in archivo:
            if linea.strip() == "":
                continue
            valores = linea.strip().split("\t")
            for indice in range(len(nombres)):
                columnas[nombres[indice]].append(float(valores[indice]))
    return columnas


def indice_cercano(tiempos, valor):
    indice_elegido = 0
    distancia_menor = abs(tiempos[0] - valor)
    for indice in range(1, len(tiempos)):
        distancia = abs(tiempos[indice] - valor)
        if distancia < distancia_menor:
            distancia_menor = distancia
            indice_elegido = indice
    return indice_elegido


b = Path(__file__).resolve().parent
out = b / 'informe/figuras'
a = leer_columnas(b / 'simulacion/resultados_montaje/comparacion.dat')
t = a['t_s']
stride = 20
plt.rcParams.update({'font.size': 10, 'axes.labelsize': 10, 'legend.fontsize': 8, 'font.family': 'serif'})
fig, axs = plt.subplots(3, 2, figsize=(7.1, 8.0), sharex=True, sharey=True, layout='constrained')

def node(ax, i, legend=False):
    ax.plot(t, a['medido_nodo_%s_C' % (i,)], color='.5', lw=0.7)
    ax.errorbar(t[::stride], a['medido_nodo_%s_C' % (i,)][::stride], yerr=2, fmt='.', ms=3, color='black', ecolor='.7', capsize=2, lw=0.7, label='Medición ±2 °C')
    ax.plot(t, a['conduccion_nodo_%s_C' % (i,)], '--', color='#c76616', lw=1.1, label='Conducción')
    ax.plot(t, a['ajuste_nodo_%s_C' % (i,)], color='#145f9b', lw=1.4, label='Conducción + pérdidas')
    ax.plot(t, a['T_ambiente_C'], ':', color='#2b8046', label='Ambiente')
    ax.set(title='(%s) Nodo %s — x = %.1f cm' % (chr(96 + i), i, (i - 1) * 9.9), xlabel='t (s)', ylabel='T (°C)', ylim=(22, 46))
    ax.grid(alpha=0.2)
    if legend:
        ax.legend(loc='upper right')
for i, ax in enumerate(axs.flat, 1):
    node(ax, i, i == 1)
fig.savefig(out / 'nodos_tiempo.pdf')
fig.savefig(out / 'nodos_tiempo.png', dpi=200)
plt.close(fig)
for i in range(1, 7):
    fig, ax = plt.subplots(figsize=(5, 3.6), layout='constrained')
    node(ax, i, True)
    fig.savefig(out / ('nodo_%s_tiempo.pdf' % (i,)))
    plt.close(fig)
fig, axs = plt.subplots(3, 2, figsize=(7.1, 7.2), sharex=True, sharey=True, layout='constrained')
resultado_paso_1 = []
for v in (0, 120, 300, 600, 900, t[-1]):
    resultado_paso_1.append(indice_cercano(t, v))
selected = resultado_paso_1
for ax, j in zip(axs.flat, selected):
    resultado_paso_2 = []
    for i in range(1, 7):
        resultado_paso_2.append(a['medido_nodo_%s_C' % (i,)][j])
    y = resultado_paso_2
    resultado_paso_3 = []
    for i in range(1, 7):
        resultado_paso_3.append(a['ajuste_nodo_%s_C' % (i,)][j])
    model = resultado_paso_3
    ax.errorbar(list(range(1, 7)), y, yerr=2, fmt='o', color='black', capsize=3, ms=3, lw=0.8, label='Medición ±2 °C')
    ax.plot(list(range(1, 7)), model, '-', color='#145f9b', label='Modelo ajustado')
    ax.axhline(a['T_ambiente_C'][j], ls=':', color='#2b8046', label='Ambiente')
    ax.set(title='t = %.0f s' % (t[j],), xlabel='Nodo', ylabel='T (°C)', xticks=list(range(1, 7)), ylim=(22, 46))
    ax.grid(alpha=0.2)
axs.flat[0].legend()
fig.savefig(out / 'perfiles_nodos.pdf')
fig.savefig(out / 'perfiles_nodos.png', dpi=200)
plt.close(fig)
unc_path = b / 'simulacion/resultados_montaje/bandas_prediccion.dat'
if unc_path.exists():
    resultado_paso_4 = leer_columnas(unc_path)
else:
    resultado_paso_4 = None
unc = resultado_paso_4
fig = plt.figure(figsize=(7.1, 7.3), layout='constrained')
grid = fig.add_gridspec(3, 6, height_ratios=[1, 1, 1.15])
for i in range(1, 7):
    ax = fig.add_subplot(grid[(i - 1) // 3, (i - 1) % 3 * 2:(i - 1) % 3 * 2 + 2])
    node(ax, i, False)
    ax.set_title('(%s) Nodo %s' % (chr(96 + i), i), fontsize=9)
    ax.tick_params(labelsize=8)
    ax.set_xlabel('t (s)', fontsize=9)
    ax.set_ylabel('T (°C)', fontsize=9)
    if unc is not None:
        y = a['ajuste_nodo_%s_C' % (i,)]
        u = unc['delta_modelo_nodo_%s_C' % (i,)]
        limite_inferior = []
        limite_superior = []
        for muestra in range(len(t)):
            limite_inferior.append(y[muestra] - u[muestra])
            limite_superior.append(y[muestra] + u[muestra])
        ax.fill_between(t, limite_inferior, limite_superior, color='#145f9b', alpha=0.15, lw=0)
    if i == 1:
        handles, labels = ax.get_legend_handles_labels()
ax = fig.add_subplot(grid[2, :3])
for j, color in zip([0, 150, 300, len(t) - 1], ['#674595', '#2a77ad', '#238441', '#bc5b20']):
    resultado_paso_5 = []
    for i in range(1, 7):
        resultado_paso_5.append(a['medido_nodo_%s_C' % (i,)][j])
    y = resultado_paso_5
    resultado_paso_6 = []
    for i in range(1, 7):
        resultado_paso_6.append(a['ajuste_nodo_%s_C' % (i,)][j])
    model = resultado_paso_6
    ax.errorbar(list(range(1, 7)), y, yerr=2, fmt='o', ms=2.5, capsize=2, lw=0.6, color=color)
    ax.plot(list(range(1, 7)), model, color=color, lw=1, label='%.0f s' % (t[j],))
ax.set(title='(g) Perfiles a tiempos seleccionados', xlabel='Nodo', ylabel='T (°C)', xticks=list(range(1, 7)))
ax.grid(alpha=0.2)
ax.legend(ncols=2, fontsize=7)
ax = fig.add_subplot(grid[2, 3:])
for i in range(1, 7):
    residuos = []
    for muestra in range(len(t)):
        diferencia = a['ajuste_nodo_%d_C' % i][muestra] - a['medido_nodo_%d_C' % i][muestra]
        residuos.append(diferencia)
    ax.plot(t, residuos, lw=0.7, label='N%d' % i)
ax.axhspan(-2, 2, color='gray', alpha=0.12)
ax.axhline(0, color='black', lw=0.6)
ax.set(title='(h) Residuos: modelo − medida', xlabel='t (s)', ylabel='Residuo (°C)')
ax.legend(ncols=3, fontsize=7)
ax.grid(alpha=0.2)
fig.legend(handles, labels, loc='outside upper center', ncols=4, fontsize=7)
fig.savefig(out / 'resultados_compuestos.pdf')
fig.savefig(out / 'resultados_compuestos.png', dpi=220)
plt.close(fig)
