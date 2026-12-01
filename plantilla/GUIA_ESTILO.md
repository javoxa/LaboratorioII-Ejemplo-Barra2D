# Propuesta de formato común — Laboratorio II

Esta es una propuesta docente reutilizable, basada en REVTeX 4.2 de APS (estilo PRE). No constituye una norma oficialmente aprobada ni una afirmación de publicación en Physical Review E. Los títulos y autores van a ancho completo, seguidos del resumen; el cuerpo se compone en dos columnas. Las secciones principales llevan números romanos, las subsecciones letras y los apéndices letras, conforme al estilo de la clase.

## Uso

Copiar `plantilla.tex` y `formato_labii.tex` a la carpeta del nuevo informe. Completar título, autores, contacto, institución y fecha. Compilar dos veces con `pdflatex plantilla.tex`. Se requiere REVTeX 4.2, babel español, Latin Modern, TikZ y los paquetes indicados en el estilo común. Se conserva el formato de página de REVTeX, sin imponer geometría externa ni presentar el documento como un artículo aceptado.

## Estructura acordada para esta propuesta

Resumen sin numeración; I Introducción; II Metodología; III Resultados; IV Discusión y conclusiones; V Futuros trabajos; VI Agradecimientos; VII Referencias; VIII Bibliografía; Apéndices A, B, etc. En Referencias se enumeran fuentes efectivamente citadas. Bibliografía recoge lecturas complementarias sin duplicación. Software y capturas se describen en un apéndice citado desde el cuerpo. La plantilla muestra texto orientativo, que se reemplaza completamente antes de entregar.

## Redacción

Contar qué se hizo y por qué, con párrafos conectados. Metodología describe el procedimiento y define las hipótesis e incertidumbres usadas; discusión evalúa sus consecuencias y limitaciones. No interrumpir cada paso con listas de información faltante. Si hay datos que faltan en un borrador, reunirlos en discusión o en una lista editorial externa. No inventar procedimientos para cerrar esos huecos. Mantener las advertencias necesarias para que una magnitud no se interprete incorrectamente (por ejemplo, coeficiente efectivo frente a convección pura).

## Figuras y tablas

Preferir PDF vectorial para gráficas y TikZ para esquemas. Unidades en ambos ejes, marcadores distinguibles, tipografía legible al tamaño final y leyendas que expliquen la procedencia de los datos. Usar barras de error con significado explícito; no llamar intervalo de confianza a un límite del fabricante. Para resultados multipunto, usar un panel por sensor y perfiles a tiempos seleccionados. Las capturas describen el programa; no reemplazan las gráficas de análisis. Mantener las fotos originales y versiones ajustadas para composición, sin usar la fotografía para deducir dimensiones no medidas.

## Reproducibilidad y evaluación

Entregar medidas originales, diccionario de columnas y unidades, código, dependencias, parámetros, instrucciones de reproducción y revisión o etiqueta Git. Verificar estabilidad, un caso conocido y refinamiento pertinente. Separar ajuste de validación independiente. Confirmar la consigna particular: la forma editorial común no reemplaza los requisitos físicos de cada trabajo. Completar referencias y contribuciones antes de entregar.

## Terminología y presupuesto de incertidumbre

Usar «cuadrados mínimos». Definir la raíz del error cuadrático medio (RMSE) antes de emplear su sigla y dar su fórmula y unidades. Informar los parámetros con incertidumbre y redondeo coherentes, indicando si se trata de incertidumbre estándar, expandida o sensibilidad. Explicitar límites de entrada, dependencias, propagación y contribuciones no cuantificadas. Conservar la correlación entre calibración, condición inicial y series; no convertir límites de exactitud en miles de errores de ruido blanco independientes. Deducir coeficientes terminales desde su volumen de control y comprobar unidades. Preferir figuras compuestas con etiquetas (a), (b), etc., sin reducir el texto por debajo de su legibilidad final.

Para este modelo docente se adopta la presentación valor central ± Delta f, con Delta f = sum |df/dz_k| Delta z_k. La tabla de parámetros lleva ambos en una misma celda. Indicar que es una suma de errores absolutos a primer orden y distinguir las fuentes cuantificadas de las que aún faltan; no renombrar una desviación estándar como error máximo.

Usar punto decimal en todo el informe, tablas y figuras. Mantener activa la orden `\decimalpoint` del estilo común para que babel no cambie los puntos por comas. Escribir frases directas y definir el significado de las barras de error sin terminología estadística innecesaria.

Escribir derivadas con fracciones explícitas. Definir áreas y superficies de intercambio antes del balance. Usar «Tabla» y numeración arábiga; acompañar parámetros con errores absolutos y relativos. Distinguir comprobación numérica, ajuste y validación experimental. Una única corrida no permite establecer repetibilidad: planificar repeticiones sistemáticas.
