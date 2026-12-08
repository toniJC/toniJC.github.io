---
title: "Mismo modelo, distinto resultado: fine-tunes, cuantización y adaptadores"
description: En mi benchmark hay modelos que «parecen el mismo» y no rinden igual. Qué cambia de verdad entre ellos, con los datos medidos.
date: 2026-12-08
stat: 6,1 min
stat_label: frente a 14,1: mismo resultado, menos de la mitad de tiempo
cover_alt: Dos robots idénticos; una lupa revela en uno de ellos un engranaje naranja fuera de sitio, y su sombra en la pared es un garabato enredado.
order: 4
---
Cuando publiqué los resultados de [mi benchmark](/bench/), la pregunta más repetida fue: «¿Pero Inkling 2 Mini y Swift-Inkling 2 Mini no son el mismo modelo?». Y otra: «¿Por qué hay tres Qwen 4 35B-A3B?».

Buena pregunta, porque la respuesta explica algo que casi nadie cuenta: **un modelo no es un nombre**. Es unos pesos concretos, en un formato concreto, servidos de una forma concreta. Cambia cualquiera de esas tres cosas y cambia el resultado.

Primero, una aclaración importante. **En mi benchmark no cambia el motor**: las 117 ejecuciones corren en [Splash](../motores-de-inferencia-en-mac/), con el mismo agente y la misma máquina. Lo que cambia entre estos modelos es el modelo en sí. Por eso la comparación es limpia.

## Caso 1: el fine-tune que no cambia la calidad y sí la velocidad

**Inkling 2 Mini** y **Swift-Inkling 2 Mini** comparten arquitectura: las mismas 24 capas, la misma mezcla de expertos, la misma caché KV por token. La diferencia es que Swift-Inkling es un **fine-tune con aprendizaje por refuerzo** sobre Inkling, hecho para que piense menos sin perder calidad.

```callout fabricante
Su autor anuncia la misma puntuación en un benchmark de código con un 30 % menos de tokens.
```

Esto es lo que medí yo, con las cinco tareas y tres repeticiones de cada una:

| | Inkling 2 Mini | Swift-Inkling 2 Mini |
|---|---:|---:|
| Cercanía a la referencia | 90 % | 90 % |
| Tests ocultos | 99 % | 99 % |
| Fallos arreglados | 77 % | 78 % |
| Tiempo mediano por tarea | 14,1 min | 6,1 min |
| Velocidad de salida | 97 tok/s | 118 tok/s |
| Veredicto como arquitecto (plan) | no apto | a fondo |

```chart
title: Tiempo mediano por tarea
unit: min
source: Mi benchmark, cinco tareas, tres repeticiones por tarea
Inkling 2 Mini | 14.1
Swift-Inkling 2 Mini | 6.1
```

**Misma calidad, menos de la mitad de tiempo.** El fine-tune hace exactamente lo que promete: el modelo llega a la misma solución dando menos vueltas. Y como planificador mejora un escalón.

Lo que **no** cambia el fine-tune es su punto ciego. En la tarea de arreglar fallos, Swift-Inkling arregla los de comportamiento y deja siempre los mismos tres de calidad: código duplicado, un comentario que miente y un método con un nombre que incumple las convenciones. Siempre los mismos tres en las tres repeticiones. Es un rasgo del modelo base, y el ajuste no lo toca.

## Caso 2: el mismo modelo en otro formato

**Qwen 4 35B-A3B** aparece en dos formatos: un GGUF y una conversión a MLX de 4 bits. Mismos pesos de origen, distinta conversión. En papel deberían rendir parecido. Comparo solo la tarea que hicieron los dos, implementar una funcionalidad nueva en una API .NET existente, con tres repeticiones cada uno:

```chart
title: Qwen 4 35B-A3B, mismo motor, dos formatos
unit: %
max: 100
series: GGUF, MLX 4 bits
source: Tarea de implementar préstamos, tres repeticiones por formato
Cercanía a la referencia | 94 | 67
Tests ocultos | 100 | 49
Chequeos estructurales | 98 | 71
```

La versión MLX es más rápida generando (254 tokens por segundo frente a 184), pero se pierde por el camino. Sumando sus ejecuciones y las de la variante del caso 3, **5 de 6 se quedaron pensando** hasta agotar el límite de 32.768 tokens de salida sin terminar el código. El GGUF, con el mismo enunciado y en el mismo motor, terminó.

¿Por qué? Lo honesto es decir que no lo he aislado. Las dos conversiones no son idénticas: describen el modelo de forma distinta (la MLX separa la capa de predicción multitoken) y la cuantización de 4 bits de MLX no es la «K» de un GGUF (lo explico en [la parte 2](../como-funciona-un-modelo-local/)). Cualquiera de esas diferencias puede bastar para que un modelo que razona mucho pierda el hilo. Lo que sí puedo afirmar es el resultado: **mismo nombre, mismo motor, distinto modelo en la práctica.**

## Caso 3: el adaptador que prometía más y dio menos

La tercera variante, **Qwen 4 «looped»**, añade a la versión MLX un adaptador que repite un bloque de capas tres veces, la idea de «pensar más profundo sin más parámetros». Cuesta más memoria por token (38 KB de caché KV frente a 22) y prometía mejores respuestas con menos tokens.

En mi benchmark: **34 % de cercanía y 0 % de tests ocultos.**

```chart
title: Las tres variantes de Qwen 4 35B-A3B
unit: %
max: 100
source: Cercanía a la referencia en la tarea de implementar préstamos
GGUF | 94
MLX 4 bits | 67
MLX 4 bits + adaptador «looped» | 34
```

No entregó una solución que funcionara en ninguna de sus tres ejecuciones. Con las reglas fijas del benchmark, no apto, igual que la versión MLX.

Esto no quiere decir que la técnica no sirva. Quiere decir que este adaptador, sobre esta conversión, en tareas de agente largas, no funciona. Y que un anuncio de «mejor con menos» hay que medirlo en tu caso antes de creérselo.

## Qué me llevo

1. **Un nombre de modelo no basta.** Para saber qué estás usando necesitas los pesos (base o ajustado), el formato y la cuantización (GGUF Q4_K_M, MLX 4 bits…) y los añadidos (adaptadores, borradores).
2. **Un fine-tune puede ser el mejor atajo.** Swift-Inkling no es más listo que Inkling; es igual de listo y más directo. En un agente, eso es la mitad de tiempo.
3. **Cambiar de formato no es neutro.** Antes de cambiar un GGUF por un MLX «porque va más rápido», comprueba que sigue terminando las tareas. Los tokens por segundo no sirven de nada si el modelo no acaba.
4. **Las promesas se miden.** El fine-tune prometía pensar menos y el adaptador pensar mejor. Solo el primero lo cumplió en mi caso.

Todos los datos están en el [benchmark](/bench/), con cada ejecución, su transcripción y su revisión.
