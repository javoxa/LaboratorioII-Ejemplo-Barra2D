# EFC-2026-001 · Materiales complementarios

## Enfriamiento de una barra de cobre

Autor: Javier Gutierrez. Departamento de Física, Facultad de Ciencias Exactas, Universidad Nacional de Salta.

Trabajo demostrativo del docente para explorar la viabilidad del montaje y los sensores en Laboratorio II. Se conservan los datos y los resultados del informe original. El ensayo no establece una calibración completa, repetibilidad ni validación predictiva independiente.

## Contenido

- `informe/`: fuente y PDF del informe; figuras incluidas.
- `adquisicion/`: firmware Arduino Uno e interfaz de adquisición Python.
- `simulacion/datos/`: registros originales de preparación y enfriamiento.
- `simulacion/`: modelo, ajuste, propagación y verificaciones numéricas.
- `plantilla/formato_labii.tex`: estilo necesario para compilar el informe.
- `requirements.txt`: dependencias de representación y adquisición.
- `MANIFEST.txt`: huellas SHA-256 de los archivos distribuidos.

## Reproducción

Desde la raíz de este paquete:

```sh
python simulacion/simular.py --posiciones-cm 0 9.9 19.8 29.7 39.6 49.5 --extremos libres --error-lm35 2 --salida simulacion/resultados_montaje
python simulacion/incertidumbre.py
python preparar_figuras.py
python figuras_paper.py
```

Para compilar el documento, ejecutar dos veces `pdflatex -interaction=nonstopmode -halt-on-error informe.tex` desde `informe/`. Requiere REVTeX 4.2, TikZ y los paquetes del estilo. Los cálculos del modelo y la propagación emplean la biblioteca estándar de Python; las figuras requieren las dependencias de `requirements.txt`.

La adquisición requiere la placa y los sensores; consultar `adquisicion/README.md`. La revisión actual del firmware no se ha cargado automáticamente en la placa.

## Interpretación

El registro de preparación no es una repetición de validación. El enfriamiento se utiliza para ajustar el término de pérdidas. Los errores instrumentales y su propagación no incluyen todas las fuentes posibles del montaje. Consultar la discusión del informe.

El estado de preparación editorial y los metadatos se mantienen fuera del paquete científico. El informe y los datos están bajo CC BY 4.0; el código está bajo MIT. Consultar `LICENSE-CONTENIDO.md` y `LICENSE`.

## Publicación y citación

Repositorio: https://github.com/javoxa/LaboratorioII-Ejemplo-Barra2D

Colección: **Estudios de Física Computacional**. Número editorial **EFC-2026-001**. Este número es interno de la colección; no es un DOI.

El modelo térmico implementado en el informe es **unidimensional**. La denominación del repositorio no describe una simulación 2D.

Informe publicado en Zenodo: **https://doi.org/10.5281/zenodo.24706061**. Registro y archivos: https://zenodo.org/records/24706061 .

ORCID del autor: https://orcid.org/0000-0002-2790-4232 .
