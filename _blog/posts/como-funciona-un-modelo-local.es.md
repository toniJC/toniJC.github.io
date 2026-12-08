---
title: Cómo funciona un modelo local por dentro
description: Pesos, cuantización, contexto y caché KV, memoria unificada y decodificación especulativa. Los cinco conceptos que explican casi todos los problemas que vas a tener.
date: 2026-12-22
stat: 64 KB
stat_label: de memoria por cada token de contexto en un 27B denso
cover_alt: Un chip abierto como un almacén en miniatura: abajo, carretillas apilan cajas; arriba, una montaña de cubos verdes casi llega al techo y un indicador entra en naranja.
order: 2
---
Cuando empecé, pensaba que ejecutar un modelo en local era descargar un fichero y pulsar «play». Luego vinieron los cuelgues por memoria, las velocidades que no cuadraban y un modelo de 27 mil millones de parámetros que iba la mitad de rápido que uno de 35.

Todo eso se explica con cinco conceptos. No hace falta saber matemáticas; hace falta saber dónde se va la memoria y dónde se va el tiempo.

## 1. Los pesos: el modelo es un fichero muy grande

Un modelo es, en esencia, una lista enorme de números (los pesos o parámetros). «27B» significa 27 mil millones de ellos. Para generar cada palabra, el motor tiene que leer una buena parte de esos números de memoria.

De ahí sale la primera regla: **la velocidad de un modelo local depende sobre todo de cuántos bytes tiene que leer por token**, no de lo «listo» que sea.

Y aquí aparece la diferencia que más me costó entender: **modelos densos frente a mezcla de expertos (MoE)**.

- Un modelo **denso** de 27B usa sus 27 mil millones de parámetros para cada token.
- Un modelo **MoE** como Qwen 4 35B-A3B tiene 35 mil millones en total, pero solo activa unos 3 mil millones por token (eso significa el «A3B»). Ocupa más memoria, pero lee mucho menos por token.

En julio comparé las dos cosas en un experimento propio: el MoE de 35B igualó o superó al denso de 27B y fue entre 4 y 12 veces más rápido. Lo apunté así: **la palanca real es expertos activos frente a totales, no los bits.**

## 2. La cuantización: menos bits, más velocidad, algo de calidad

Los pesos se entrenan con 16 bits por número. Cuantizar es guardarlos con menos: 8, 6, 4 bits. El fichero ocupa menos y el motor lee menos por token, así que va más rápido.

Mis números con el mismo modelo de 27B: unos **26 tokens por segundo a 8 bits frente a unos 49 a 4 bits**. Casi el doble.

```chart
title: Mismo modelo de 27B, dos cuantizaciones
unit: tok/s
source: Mi medición, agosto de 2026
4 bits | 49
8 bits | 26
```

¿Y la calidad? Depende, y hay que medirlo. Con Inkling 2 Mini comparé la versión de 8 bits con la de 4 bits en una revisión a ciegas: la de 8 bits no fue mejor y decodificaba un 30 % más lenta (75 frente a 108 tokens por segundo). Me quedé con la de 4.

Lo que he aprendido:

- **4 bits es el punto dulce** para casi todo lo que uso.
- **Por debajo de 3 bits, cuidado.** Un modelo gigante a 1 o 2 bits rinde peor que uno mediano a 5 u 8. Lo que cuenta es parámetros por bits reales.
- **El nombre del formato importa.** `Q4_K_M` es una cuantización «K» de [llama.cpp](https://github.com/ggml-org/llama.cpp/blob/master/tools/quantize/README.md) que mezcla tipos según la capa: en un modelo de 8B, `Q4_K_M` usa de media 4,89 bits por peso. MLX usa otra cosa: cuantización afín por grupos de pesos, cada grupo con su escala ([Apple, WWDC25](https://developer.apple.com/videos/play/wwdc2025/315/)). Dos ficheros «de 4 bits» del mismo modelo no son el mismo modelo. En [la parte 4](../mismo-modelo-distinto-resultado/) enseño cuánto puede cambiar eso.

## 3. El contexto y la caché KV: la memoria que nadie te cuenta

Esta es la que más problemas me ha dado.

Cuando el modelo lee tu conversación, guarda para cada token unos vectores (las claves y valores, la «caché KV») para no recalcularlos. Esa caché **crece con cada token de contexto**, y en sesiones de agente, donde el contexto supera fácilmente los 100.000 tokens, puede pesar tanto como el propio modelo.

La fórmula es sencilla: 2 (clave y valor) × capas de atención completa × cabezas KV × tamaño de cabeza × bytes por número. Con mis modelos sale:

```chart
title: Caché KV por token de contexto
unit: KB
source: Calculado con los metadatos de cada modelo (f16)
Qwen 3.8 27B (denso) | 64
Inkling 2 Mini | 48
Qwen 4 35B-A3B (MoE) | 22
```

A 200.000 tokens, la diferencia entre 64 KB y 22 KB por token son unos 8 GB de memoria. Los modelos modernos ahorran usando atención completa solo en algunas capas (en Qwen 3.8 27B, 16 de 64), y por eso la caché es mucho menor de lo que dirían sus 27B.

La lección práctica: **cuando calcules si un modelo te cabe, suma pesos más caché KV a tu contexto real**, no solo el tamaño del fichero. Así queda Qwen 3.8 27B en una sesión de agente de 200.000 tokens:

```stack
title: Qwen 3.8 27B a 4 bits con 200.000 tokens de contexto
unit: GB
source: Pesos y borrador de mis fichas de memoria; caché KV a 64 KB por token
Pesos | 16.1
Caché KV | 13.1
Borrador | 3.8
```

El fichero dice 16 GB; la sesión real pide el doble. Yo me equivoqué en esto: con Splash llegué a concluir que 256.000 tokens no cabían, y luego me di cuenta de que había confundido la memoria compartida del motor con lo que necesita cada sesión. Sí cabían.

```callout pruebalo
Haz esta misma cuenta con tu modelo y tu contexto en la [calculadora del benchmark](/bench/equipos.html#calculadora). Partes de uno de los modelos medidos, como Qwen 3.8 27B, o escribes tus propios valores, y te dice cuánta memoria necesita y cuánto tardaría.
```

## 4. La memoria unificada: la ventaja del Mac, con letra pequeña

En un Mac con Apple Silicon, la CPU y la GPU comparten la misma memoria ([Apple](https://developer.apple.com/videos/play/wwdc2025/315/)). No hay que copiar el modelo a una tarjeta gráfica con 24 GB: con 128 GB puedes cargar modelos que en un PC necesitarían varias GPU.

La letra pequeña:

- **Todo compite por la misma memoria**: el modelo, la caché KV, el navegador, Docker, tu IDE.
- **No te fíes del monitor de actividad.** `ps` me decía que Splash usaba 16-19 GB; las métricas del propio motor decían 51,5 GB. Los pesos se mapean desde disco y no cuentan como memoria del proceso. Mira las métricas del motor.

```callout ojo
**Por defecto, macOS solo deja que la GPU use en torno al 75 % de la memoria.** En 128 GB son unos 96 GB; el resto queda para el sistema y tus aplicaciones. Un modelo de 90 GB, con su caché KV, se pasa de ese tope: o no carga, o va muy lento porque tira de disco. Puedes subir el tope (`sudo sysctl iogpu.wired_limit_mb=...`), a costa de dejar menos memoria al resto del sistema. Casi nunca lo mencionan en los vídeos.
```

## 5. La decodificación especulativa: el truco de los «2x»

Generar texto es secuencial: un token detrás de otro. La decodificación especulativa ([Leviathan y otros, 2023](https://arxiv.org/abs/2211.17192)) hace trampa sin hacer trampa: un modelo pequeño (el «borrador») propone varios tokens, y el grande los verifica todos a la vez. Si acierta, has generado varios tokens por el precio de uno. El resultado es idéntico al que habría dado el modelo grande solo.

```steps
El borrador propone | Un modelo pequeño escribe varios tokens seguidos (Splash propone 7 por paso).
El grande verifica | El modelo grande comprueba todos esos tokens en una sola pasada.
Se queda lo acertado | Los tokens buenos se aceptan de golpe; desde el primer fallo, sigue el grande.
```

Hay dos sabores:

- **Borrador aparte**: un modelo pequeño entrenado para imitar al grande. Splash trae uno por modelo (en mis fichas: 3,8 GB para Qwen 3.8 27B, 1 GB para Inkling).
- **MTP (predicción multitoken)**: el propio modelo trae cabezas extra que predicen varios tokens ([Gloeckle y otros, 2024](https://arxiv.org/abs/2404.19737)). MTPLX vive de esto.

```callout medido
En una sesión larga de agente, con 147.000 tokens de contexto, el borrador acertó el **32 %** de lo que propuso: unos 3,2 tokens por cada pasada de verificación. Bien, pero lejos de los «hasta 3x» de los anuncios.
```

Cuando leas una cifra de velocidad de un motor, pregunta siempre con qué contexto se midió.

## El mapa mental

Si te quedas con una cosa:

- **Velocidad** ≈ bytes leídos por token: parámetros activos × bits, menos lo que ahorre la especulación.
- **Memoria** ≈ pesos + caché KV × tokens de contexto + todo lo demás que tengas abierto.
- **Calidad** ≈ el modelo, su cuantización y cómo lo sirve el motor. Y eso hay que medirlo, no suponerlo.

En [la parte 3](../motores-de-inferencia-en-mac/) entramos en ese último punto: los motores.
