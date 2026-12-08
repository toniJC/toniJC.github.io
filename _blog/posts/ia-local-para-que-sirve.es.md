---
title: IA en local: para qué sirve y para qué no
description: Siete meses programando con modelos que corren en mi propio Mac. Lo que funciona de verdad, lo que no, y por qué la pregunta no es «¿local o nube?».
date: 2026-12-15
stat: 99 %
stat_label: de tests ocultos aprobados; la calidad aún pide revisión
cover_alt: Una nube pequeña y luminosa dentro de una campana de cristal sobre un escritorio, junto a un portátil y una lupa; al fondo, las luces de la ciudad.
order: 1
---
En mayo de 2026 me propuse algo concreto: trabajar con un agente de código sin mandar una sola línea a la nube. Ni API key de Anthropic, ni de OpenAI. Todo en un Mac con M5 Max y 128 GB de memoria unificada.

Siete meses después, el agente que uso a diario corre en local, tengo un [benchmark con tareas .NET reales](/bench/) y una lista larga de cosas que me habría gustado saber al principio. Esta serie es esa lista, ordenada.

```stats
53 turnos | sin un error del proveedor en mi primera sesión seria en local
99 % | de tests ocultos que aprueba la mayoría de modelos de mi benchmark
73 % | de lo que generan los modelos es razonamiento, no respuesta
```

Empiezo por la pregunta que más me hacen: ¿merece la pena?

## La respuesta corta

Depende de para qué. Y no es una forma de escurrir el bulto: después de medirlo, tengo una idea bastante clara de dónde rinde un modelo local y dónde no.

## Para qué sí sirve

**Para trabajo agéntico real, no solo para chatear.** La primera sesión seria con un modelo local que me convenció hizo una tarea de verdad: subagentes, llamadas a herramientas encadenadas, seis commits, y ningún error del proveedor en 53 turnos. Extrajo una función y actualizó los comentarios en lugar de hacer un buscar-y-reemplazar a lo bruto. Mejor de lo que esperaba de un modelo local.

**Para tareas cerradas y bien acotadas.** En mi benchmark, la mayoría de los modelos locales aprueban los tests ocultos al 99 % y se quedan a unos 10 puntos de una solución de referencia escrita con un modelo frontera. Es decir: funcionan, pero alguien tiene que revisar lo que entregan. Más sobre esto en [la parte 5](../como-construi-un-bench-honesto/).

**Para privacidad sin negociar.** Cuando el código no puede salir de la máquina (un cliente, un sector regulado, un repositorio que no es tuyo), local no es una preferencia, es la única opción. Y es una opción que hoy funciona.

**Para no depender de nadie.** Sin cuotas, sin cambios de precio, sin un proveedor que decide retirar el modelo con el que tenías el flujo afinado. El modelo que funciona hoy seguirá funcionando igual dentro de un año.

**Para aprender cómo funciona esto por dentro.** Esto no lo esperaba. Cuando el modelo corre en tu máquina, cada problema te obliga a entender algo: por qué se queda sin memoria a 110.000 tokens, por qué un modelo de 27 mil millones de parámetros va más lento que uno de 35, por qué el mismo modelo da resultados distintos en dos motores. Ese conocimiento te sirve también cuando vuelves a la nube.

## Para qué no sirve (todavía)

**Para igualar la calidad de un modelo frontera.** En una revisión a ciegas que hice en noviembre, dos jueces dieron al código de referencia un 27 y un 28 sobre 30. Los modelos locales se quedaron entre 18,5 y 21,5.

```chart
title: Revisión a ciegas de noviembre de 2026
unit: / 30
max: 30
source: Dos jueces a ciegas, puntuación sobre 30. Mi revisión de noviembre.
Código de referencia, mejor nota | 28
Código de referencia, peor nota | 27
Mejor modelo local | 21.5
Peor modelo local | 18.5
```

La conclusión que apunté ese día sigue en pie: ningún modelo local llega al nivel del original, y la calidad de código requiere revisión, humana o de un juez, sea cual sea el modelo.

Ahora bien, que no llegue al nivel del mejor no es ningún drama. Esto es código que tiene que pasar una revisión profesional, lo más exigente que le puedes pedir. Para casi todo lo que la gente hace a diario con IA (escribir, resumir, traducir, preguntar) no hace falta el mejor martillo del mercado; lo explico en [la parte 0](../que-es-la-ia-en-local/).

**Para contextos enormes en el motor equivocado.** Con uno de los motores que probé, las sesiones largas de agente se caían a partir de unos 110.000 tokens: el pico de memoria llegó a 206 GB en una máquina de 128. El mismo modelo en otro motor aguanta 147.000 tokens sin despeinarse. El motor importa tanto como el modelo; lo cuento en [la parte 3](../motores-de-inferencia-en-mac/).

**Para modelos gigantes.** Con 128 GB se quedan fuera los modelos de cientos de miles de millones de parámetros. Y la trampa clásica es meterlos a la fuerza con cuantizaciones de 1 o 2 bits: rinden peor que un modelo mediano bien cuantizado. Lo que cuenta es parámetros por bits reales, no el número grande del nombre.

**Para modelos que piensan sin freno.** El razonamiento es una espada de doble filo. En mis sesiones, el 73 % de lo que generan los modelos es razonamiento, no respuesta. Y cuando un modelo entra en un bucle de pensamiento, no sale: la variante MLX de Qwen 4 agotó pensando el límite de 32.768 tokens de salida en dos de sus tres ejecuciones, sin escribir una línea de código.

## La pregunta correcta

```callout clave
La pregunta no es «¿local o nube?». Es: **¿qué parte de mi trabajo puede hacer un modelo local con la calidad que necesito, y qué me cuesta revisarlo?**
```

Mi respuesta, hoy:

- **Implementar algo bien especificado** en un proyecto con convenciones claras: local, con revisión.
- **Arreglar fallos de comportamiento** con tests que los detecten: local.
- **Detectar problemas de calidad sutiles** (duplicación, un comentario que miente, un nombre que rompe las convenciones): aquí los locales flojean, y lo he medido.
- **Planificar la arquitectura** de algo nuevo: el mejor local acierta, pero la mayoría se deja decisiones críticas. Para esto sigo prefiriendo un modelo frontera, y luego dejo que el local implemente el plan.

Ese último punto es, de hecho, la combinación que mejor me funciona: un modelo grande en la nube para pensar, uno local para ejecutar. Con un buen plan delante, los modelos locales se salen menos del camino: en mi benchmark, Swift-Inkling 2 Mini pasa de un 2 a un 4 sobre 4 en minimalidad cuando sigue el plan.

## Lo que viene en la serie

Si es tu primer contacto con la IA en local, empieza por [la parte 0: qué es y por qué merece la pena](../que-es-la-ia-en-local/). Después:

1. Esto que acabas de leer.
2. [Cómo funciona un modelo local por dentro](../como-funciona-un-modelo-local/): pesos, cuantización, contexto y por qué la memoria se va donde se va.
3. [Motores de inferencia en Mac](../motores-de-inferencia-en-mac/): LM Studio, Ollama, llama.cpp, MLX, oMLX, Splash y MTPLX. Qué es cada uno y cuándo usarlo.
4. [Mismo modelo, distinto resultado](../mismo-modelo-distinto-resultado/): por qué dos modelos que «parecen el mismo» rinden distinto.
5. [Cómo construí un benchmark honesto](../como-construi-un-bench-honesto/): tests ocultos, juez a ciegas y por qué una lista de tareas en HTML no te dice nada.
6. [Si empezara de cero](../si-empezara-de-cero/): por qué empezaría apoyándome en un modelo de la nube que instale, explique y responda cada duda.

Todo lo que cuento sale de mis notas y de mediciones propias, con fecha. Si algo es una cifra del fabricante, lo digo.
