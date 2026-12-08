---
title: "Qué es la IA en local y por qué merece la pena"
description: Un modelo de IA que corre en tu propio ordenador, sin internet y sin cuotas. Qué te da frente a un modelo frontera de la nube, qué no, y por qué para casi todo lo que haces a diario no necesitas el mejor martillo del mercado.
date: 2026-12-08
stat: 80 %
stat_label: de lo que se pide a ChatGPT es orientación, buscar información o escribir
cover_alt: Un martillo de oro enorme expuesto en una vitrina de museo junto a una lupa; al lado, sobre una mesa de madera, un martillo sencillo conectado a un portátil acaba de clavar un clavo en una tabla.
order: 0
---
Cuando alguien dice «uso IA» casi siempre quiere decir que abre ChatGPT, Claude o Gemini en el navegador. Eso es un **modelo frontera**: el más potente de cada empresa, que corre en sus centros de datos y al que le mandas cada pregunta por internet.

La **IA en local** es lo mismo, pero en tu máquina. Te descargas el modelo (un fichero grande, de varios gigas), lo arrancas con un programa en tu ordenador y le hablas igual que a ChatGPT. La diferencia es que nada sale de tu equipo.

Esta serie cuenta lo que he aprendido haciéndolo durante siete meses. Este capítulo es la puerta de entrada: qué es, qué te da, qué no, y por qué creo que a la mayoría de la gente le basta.

## Cómo es posible

Hay empresas y laboratorios que publican sus modelos **con los pesos abiertos**: puedes descargarlos y ejecutarlos donde quieras. Qwen, de Alibaba, o los de Mistral son ejemplos conocidos. No son los más grandes de cada casa, pero los hay de todos los tamaños, y los medianos ya caben en un portátil con memoria suficiente.

Para usarlos necesitas dos cosas:

- **El modelo**, que es el fichero con lo que ha aprendido.
- **Un motor**, el programa que lo hace funcionar en tu máquina: LM Studio, Ollama y otros. En [la parte 3](../motores-de-inferencia-en-mac/) los comparo uno a uno.

## Qué te da frente a un modelo frontera

| | IA en local | Modelo frontera en la nube |
|---|---|---|
| Privacidad | Nada sale de tu máquina | Tus datos viajan al proveedor |
| Coste | Gratis una vez tienes el equipo | Suscripción o pago por uso |
| Límites | Ninguno: úsalo cuanto quieras | Cuotas y límites de uso |
| Sin conexión | Funciona en un avión | Necesita internet |
| Estabilidad | El modelo no cambia si tú no lo cambias | El proveedor lo actualiza o lo retira |
| Calidad en lo más difícil | Por debajo | Lo mejor que existe |
| Puesta en marcha | Hay que instalar y configurar | Abrir el navegador |

Lo importante es la columna de la izquierda: **tus datos, tu coste, tus reglas.** Para un desarrollador que trabaja con código de clientes, o para cualquiera que no quiera mandar sus documentos a un tercero, eso no es un detalle.

## El martillo y el clavo

Ahora la pregunta que todo el mundo hace: ¿no es peor?

En lo más difícil, sí. Pero mira para qué usa la gente la IA. Un estudio de OpenAI con varios economistas analizó cómo se usa ChatGPT de verdad, a partir de 1,5 millones de conversaciones ([NBER, 2025](https://www.nber.org/papers/w34255)):

```stats
80 % | de las conversaciones son pedir orientación práctica, buscar información o escribir
2 de 3 | peticiones de escritura son mejorar un texto que ya existe, no crear uno nuevo
4,2 % | de los mensajes son de programación
```

Resumir un documento, redactar un correo, traducir, explicar algo que no entiendes, mejorar un texto. Son las mismas tareas que ya se hacían hace dos años, y para ellas no necesitas el modelo más potente del mercado.

```callout clave
**No necesitas el mejor martillo del mercado para clavar un clavo de 25 céntimos.** Con el martillo del chino, te vale. El martillo caro se nota en los trabajos difíciles, no en colgar un cuadro.
```

## Lo honesto: dónde sí se nota

No te voy a vender que lo local lo hace todo igual. Yo lo uso para programar, que es justo donde más se nota la diferencia, y lo he medido.

En una revisión a ciegas de código, dos jueces puntuaron la solución de referencia, escrita con un modelo frontera, con un 27 y un 28 sobre 30. Los modelos locales que probé se quedaron entre 18,5 y 21,5. Funcionaban, aprobaban los tests, pero un revisor exigente les ponía pegas que al de referencia no le ponía.

Así que la respuesta tiene dos lados:

- **Para lo cotidiano** (escribir, resumir, traducir, preguntar), un modelo local en tu máquina cubre la necesidad de la mayoría.
- **Para trabajo exigente,** como código que tiene que pasar una revisión profesional, el modelo frontera todavía marca la diferencia. Y la combinación que mejor me funciona es usar los dos: el grande para pensar, el local para ejecutar. Lo cuento en [la parte 1](../ia-local-para-que-sirve/).

## Qué necesitas para empezar

- **Un ordenador con memoria.** Es lo que decide qué modelos puedes usar: el modelo tiene que caber entero en ella. En un Mac con Apple Silicon, la memoria es compartida y se aprovecha muy bien; lo explico en [la parte 2](../como-funciona-un-modelo-local/).
- **Un motor** para descargarlo y arrancarlo. Para empezar sin terminal, LM Studio.
- **Ganas de trastear.** O, mejor, un asistente que te ayude a montarlo: es lo que propongo en [la parte 6](../si-empezara-de-cero/).

A partir de aquí, la serie va de lo general a lo concreto: para qué sirve y para qué no, cómo funciona por dentro, qué motor elegir, por qué el mismo modelo rinde distinto según cómo lo uses y cómo medirlo de verdad.
