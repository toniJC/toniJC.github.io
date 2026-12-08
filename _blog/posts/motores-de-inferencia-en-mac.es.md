---
title: "Motores de inferencia en Mac: LM Studio, Ollama, llama.cpp, MLX, oMLX, Splash y MTPLX"
description: He usado casi todos durante siete meses, con el mismo Mac y modelos parecidos. Qué es cada uno, qué medí y cuál elegiría según para qué.
date: 2026-12-29
stat: 2x
stat_label: más rápido Splash que MTPLX en mis sesiones largas
cover_alt: Un núcleo verde luminoso sobre un pedestal, rodeado de cuatro vehículos muy distintos con el capó abierto esperando recibirlo.
order: 3
---
El modelo es el cerebro; el motor de inferencia es lo que lo hace funcionar en tu máquina. Y elegir mal el motor me ha costado más que elegir mal el modelo: el mismo Qwen 3.8 27B pasó de colgarse a los 110.000 tokens a aguantar sesiones de 147.000 solo con cambiar de motor.

Este artículo es mi experiencia con cada uno, por orden de llegada, en un M5 Max con 128 GB. Distingo siempre entre **lo que medí yo** y **lo que dice el fabricante**. Las versiones y fechas son las de diciembre de 2026; esto cambia cada semana.

## El mapa en una tabla

| Motor | Qué es | Formatos | Para quién |
|---|---|---|---|
| LM Studio | App de escritorio con servidor local | GGUF, MLX | Quien quiere empezar sin terminal |
| Ollama | CLI y servidor, `pull` y `run` | GGUF, MLX | Desarrolladores que quieren simplicidad |
| llama.cpp | El motor de referencia en C/C++ | GGUF | Control total, cualquier modelo |
| MLX / mlx-lm | El framework de Apple y su paquete de LLM | MLX | Python, investigación, ajustar modelos |
| oMLX | Servidor MLX en la barra de menús, para agentes | MLX | Agentes de código con mucho contexto |
| MTPLX | Motor basado en las cabezas MTP del modelo | MLX | Modelos con MTP nativo |
| Splash | Motor con kernels y borrador por modelo | GGUF, MLX | Velocidad máxima en los modelos que soporta |

Y uno que no es un motor pero lo uso a diario: **llama-swap**, un proxy que carga y descarga modelos bajo demanda delante de cualquier motor compatible con la API de OpenAI.

## LM Studio: la puerta de entrada

**Qué es.** Una aplicación de escritorio para descargar modelos, chatear con ellos y levantar un servidor local con API compatible con OpenAI (y, según su documentación, también con la de Anthropic). Por debajo usa llama.cpp y MLX, y sus últimas versiones permiten añadir otros motores como extensiones, Splash incluido ([changelog](https://lmstudio.ai/changelog)).

**Mi experiencia (julio de 2026).** Fue mi motor durante julio, con Qwen3-Coder 30B. Para empezar es imbatible: todo está en una ventana. Los problemas llegaron al usarlo como servidor de un agente:

- Los alias de modelo de mi configuración no funcionaban: la clave es el ID que se envía a la API.
- `lms load` duplicaba instancias del mismo modelo (`:2`, `:3`).
- El contexto configurado (262.000 tokens) bloqueaba la memoria tanto como los pesos.

**Cuándo lo elegiría.** Para probar modelos y para alguien que empieza. Para un agente que trabaja horas, prefiero algo que se configure como código.

## Ollama: simple, y ahora con MLX

**Qué es.** Un CLI y un servidor de código abierto (MIT): `ollama pull` y `ollama run` ([GitHub](https://github.com/ollama/ollama)). En Apple Silicon ya no es «llama.cpp con otra cara»: desde la versión 0.19 usa MLX, y desde la 0.30 es lo predeterminado. Yo lo daba por hecho y me equivoqué; lo descubrí en agosto revisando sus notas de versión.

**Mi experiencia (agosto de 2026).** Lo probé contra `mlx_lm.server` con el mismo modelo, Qwen3-Coder 30B, y fue la primera decisión del proyecto que tomé con un número medido. Antes medí mal, y vale la pena contarlo:

- Mi primera prueba decía que Ollama era 10 veces más rápido. Era mentira: las peticiones eran idénticas, así que medía la caché de prefijo y no el procesado real, y además había un fallo de red en mi agente que provocaba reintentos.
- Repetí con una marca única al principio de cada petición para anular la caché:

```chart
title: Lectura del prompt, contenido nuevo
unit: tok/s
source: Mi medición, agosto de 2026, Qwen3-Coder 30B, sin caché de prefijo
MLX vía llama-swap | 2631
GGUF vía Ollama | 953
```

```chart
title: Generación de 500 tokens
unit: tok/s
source: La misma medición
MLX vía llama-swap | 76.5
GGUF vía Ollama | 48.6
```

Retiré Ollama y recuperé 33 GB. Ojo: era un GGUF en Ollama de agosto; hoy Ollama sirve MLX y esta tabla no dice nada de su versión actual.

**Cuándo lo elegiría.** Si quieres el camino más corto entre «quiero probar un modelo» y «tengo una API funcionando», y te vale su catálogo.

## llama.cpp: el que lo soporta todo

**Qué es.** El motor de referencia de la comunidad, el que inventó el formato GGUF ([GitHub](https://github.com/ggml-org/llama.cpp)). `llama-server` expone API compatible con OpenAI y Anthropic, caché de prompt, varios modelos y decodificación especulativa con borrador, EAGLE-3 o MTP.

**Mi experiencia.** Fue mi primer motor, en mayo, con Devstral. Lo he vuelto a usar cuando necesitaba algo que los demás no soportan, como cargar un modelo base con un adaptador LoRA. El precio es la velocidad en Mac: con el mismo modelo medí **19 tokens por segundo en llama.cpp frente a 49 en MLX**. Y con el adaptador LoRA, unos 17,5 frente a unos 85 en Splash.

```chart
title: Mismo modelo, dos motores
unit: tok/s
source: Mi medición, mismo modelo y misma máquina
MLX | 49
llama.cpp | 19
```

**Cuándo lo elegiría.** Cuando un modelo o una arquitectura nueva todavía no está en ningún otro sitio. Suele ser el primero en soportarla.

## MLX y mlx-lm: la base de casi todo en Mac

**Qué es.** MLX es el framework de Apple para Apple Silicon, de código abierto (MIT), y mlx-lm su paquete para generar, cuantizar y ajustar modelos de lenguaje ([GitHub](https://github.com/ml-explore/mlx-lm)). Trae `mlx_lm.server`, un servidor sencillo compatible con OpenAI que su propia documentación no recomienda para producción.

**Mi experiencia (julio y agosto de 2026).** Lo tuve detrás de llama-swap durante dos meses. Funciona, pero me encontré límites concretos: con algunos modelos que combinan capas de atención con capas lineales, la caché de prefijo solo acierta si la petición es idéntica, y en un bucle de agente eso es un 0 % de aciertos. Y las arquitecturas nuevas tardan en llegar (en octubre, mlx-lm no soportaba todavía la de Qwen 3.8 Flash-Next).

**Cuándo lo elegiría.** Para trabajar con modelos desde Python, convertirlos o ajustarlos. Como servidor de un agente, hay opciones mejores construidas encima.

## MTPLX: rápido, hasta que se queda sin memoria

**Qué es.** Un motor para Mac que usa las cabezas de predicción multitoken del propio modelo como borrador, con verificación exacta: el resultado es el mismo que sin acelerar ([PyPI](https://pypi.org/project/mtplx/)).

**Mi experiencia (agosto a noviembre de 2026).** Fue mi motor principal durante septiembre con Qwen 3.8 27B, a unos 85 tokens por segundo con poco contexto. El problema fue la memoria en sesiones largas: el 16 y el 18 de septiembre se cayó once veces, entre 69.000 y 120.000 tokens de contexto, con picos de 206 GB en una máquina de 128. Lo mitigué bajando la ventana a 160.000 tokens, y cinco días después llegó Splash. Lo desinstalé en noviembre, junto con 311 GB de sesiones guardadas que nadie usaba.

**Cuándo lo elegiría.** Si tu modelo trae cabezas MTP y tus sesiones son cortas. No puede añadir MTP a un modelo que no lo tiene.

## Splash: el que uso hoy

**Qué es.** Un motor de código abierto (Apache-2.0) de Inco AI con una filosofía distinta: «el motor se construye alrededor del modelo» ([blog de Inco](https://inco.ai/blog/splash/)). Kernels específicos, un borrador entrenado para cada modelo y un plan de memoria calculado al arrancar. Sirve GGUF y MLX, con API compatible con OpenAI y Anthropic.

**Mi experiencia (desde el 23 de septiembre de 2026).** Lo instalé el día que lo descubrí, y la primera sesión real fue de 53 turnos sin un error. En una sesión larga, con 141.000 a 147.000 tokens de contexto, sacaba 30-34 tokens por segundo de media en tiempo real, frente a los 17 de MTPLX con 125.000 tokens. No fue un benchmark controlado, pero la diferencia era evidente: más o menos el doble, y sin caerse. La caché de prefijo acertaba el 99,2 %.

```chart
title: Velocidad real en sesiones largas de agente
unit: tok/s
source: Mi sesión, septiembre de 2026; tiempo real, no controlado. Splash: media de 30 a 34
Splash (141.000–147.000 tokens) | 32
MTPLX (125.000 tokens) | 17
```

Todas las ejecuciones de [mi benchmark](/bench/) corren en Splash.

La letra pequeña:

- **Solo soporta los modelos para los que tiene kernels.** Al salir eran dos; hoy son más, pero no es «cualquier GGUF».
- **Va muy rápido y rompe cosas.** La 1.3.1 dejó de cargar los paquetes que usaba la 1.3.0, y la caché persistente no se pudo reutilizar entre ellas.
- **La versión MLX de un modelo ajustado puede salir mal.** La de Swift 1.5 la cargaba como el Qwen base y escribía texto sin sentido; la GGUF funciona.

```callout fabricante
Las cifras de «2x» de Splash son contra oMLX, Ollama y otros, en un M5 Pro de 48 GB ([blog de Inco](https://inco.ai/blog/splash/)). Mi «2x» frente a MTPLX es otra medición, con otro motor y otra máquina. Ninguna de las dos es universal.
```

**Cuándo lo elegiría.** Si tu modelo está en su lista, hoy es lo más rápido que he probado en Mac, y el que mejor aguanta contextos largos.

## oMLX: el que no he probado (y lo digo)

**Qué es.** Un servidor MLX con icono en la barra de menús, pensado para agentes de código ([GitHub](https://github.com/jundot/omlx)). Su punto fuerte es una caché KV por niveles, en memoria y en SSD, que sobrevive a los reinicios, y gestiona varios modelos con expulsión automática.

**Mi experiencia.** Ninguna de primera mano. Lo he seguido leyendo sus versiones desde septiembre, y las cifras que he visto (como «5x») son de terceros o contra su propio motor sin acelerar. Lo incluyo porque es el competidor más directo de Splash, y el propio blog de Splash lo cita como la comparación más cercana.

## llama-swap: el pegamento

No es un motor, es un proxy ([GitHub](https://github.com/mostlygeek/llama-swap)): defines tus modelos en un fichero, cada uno con el comando que lo arranca, y llama-swap levanta el que pide cada petición y lo descarga cuando nadie lo usa. Así un agente puede usar un modelo para planificar y otro para implementar sin que tengas dos motores ocupando memoria a la vez.

Dos avisos de quien lo usa a diario: después de actualizarlo con `brew upgrade` hay que reiniciar el servicio a mano, y una vez una actualización lo dejó parado por un problema de firma de código.

## Cómo elegiría hoy

- **Empiezo y quiero probar modelos:** LM Studio.
- **Quiero una API en dos comandos:** Ollama.
- **Mi modelo es nuevo o raro, o quiero un adaptador LoRA:** llama.cpp.
- **Quiero velocidad máxima y mi modelo está soportado:** Splash.
- **Varios modelos y un agente:** cualquiera de los anteriores detrás de llama-swap.

```callout clave
Una regla que vale para todos: **mide tú, con tu modelo, tu contexto y tu tarea.** Ninguna de las cifras de este artículo, ni las mías, vale para tu caso sin comprobarla.
```

## Fuentes

- LM Studio: [changelog](https://lmstudio.ai/changelog) y [documentación](https://lmstudio.ai/docs/developer).
- Ollama: [repositorio y versiones](https://github.com/ollama/ollama/releases).
- llama.cpp: [servidor](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md).
- MLX: [mlx](https://github.com/ml-explore/mlx) y [mlx-lm](https://github.com/ml-explore/mlx-lm).
- MTPLX: [PyPI](https://pypi.org/project/mtplx/).
- Splash: [repositorio](https://github.com/incoai/splash) y [anuncio](https://inco.ai/blog/splash/).
- oMLX: [repositorio](https://github.com/jundot/omlx).
- llama-swap: [repositorio](https://github.com/mostlygeek/llama-swap).
