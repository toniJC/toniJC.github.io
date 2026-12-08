---
title: Cómo construí un benchmark honesto para modelos de código
description: Tests ocultos, un juez a ciegas, reglas fijas y una solución de referencia. Por qué una lista de tareas en HTML no te dice si un modelo sirve para programar de verdad.
date: 2027-01-12
stat: 117
stat_label: ejecuciones, cada una con tests ocultos y juez a ciegas
cover_alt: Un robot con los ojos vendados puntúa una cata a ciegas de código mientras, a su lado, una persona sin rostro vigila con la mano sobre un libro de reglas cerrado; en la mesa, campanas de plata, una balanza, un cronómetro, tubos de ensayo y una lupa.
order: 5
---
Cada vez que sale un modelo nuevo, alguien le pide una lista de tareas en HTML y publica el resultado. Todas salen bien. Por eso no sirven para nada.

Programar no es eso. Programar es entrar en un proyecto que ya existe, entender su negocio y sus reglas, respetar cómo está hecho, cambiarlo sin romper lo que funciona y entregar algo que pase una revisión de código. Eso es lo que quería medir, así que construí [mi propio benchmark](/bench/). Este artículo cuenta cómo, y sobre todo por qué cada decisión.

## La pregunta

No me interesaba si un modelo local escribe código que compila; ya lo hacen todos. Me interesaba otra cosa: **¿puede hacer el trabajo de un equipo .NET de verdad?** Y si puede, ¿en qué tipo de tarea y con qué equipo?

## Un proyecto real, no un juguete

Todas las tareas se hacen sobre el mismo repositorio: una API de ASP.NET Core (.NET 10) para un club que presta herramientas a sus socios. Tiene capas (Domain, Application, Infrastructure, Api), EF Core sobre PostgreSQL, tests que levantan la base de datos en un contenedor, un fichero `CONVENTIONS.md` con las reglas de la casa y dos funcionalidades hechas (Catálogo y Socios) que sirven de ejemplo de cómo se escribe el código.

Es decir: lo que te encuentras el primer día en un proyecto.

## Cinco tareas, dos papeles

Las tareas se agrupan por el papel que hace el modelo.

**Como desarrollador**, cuatro tareas que escriben código:

1. **Construir el servicio de préstamos** en todas las capas, con reglas de negocio de verdad (7 días de préstamo, como mucho 3 préstamos activos por socio, recargo de 0,50 € por día de retraso con tope en el valor del artículo), su migración de EF Core, sus tests y unos endpoints que cumplan un contrato OpenAPI al milímetro.
2. **La misma tarea siguiendo un plan** que escribió una vez un modelo frontera. Mide cuánto ayuda un buen plan.
3. **Arreglar un proyecto que no compila**, con 12 fallos sembrados: 6 rompen el build o los tests, y 6 son problemas de calidad que no se ven a simple vista.
4. **Arreglar y revisar la calidad**: los mismos fallos, avisando de que también hay problemas de calidad, sin decir cuáles.

**Como arquitecto**, una tarea sin código:

5. **Planificar el servicio de préstamos**: leer el repositorio y escribir el plan que le daría a otro desarrollador.

## La vara de medir: una solución de referencia

Para cada tarea hay una solución de referencia que escribí con Claude Code (Opus 5.5) bajo mi dirección, y que revisé y aprobé como lo que yo entregaría. Es la clave de todo: **no mido si el código «funciona», sino a qué distancia queda de un código que un equipo pondría en producción.**

```stats
5 | tareas, en dos papeles: desarrollador y arquitecto
12 | fallos sembrados en las tareas de arreglo
3 | repeticiones por modelo y tarea
23 | decisiones verificables en el plan de referencia
```

## Mismas condiciones para todos

- Cada modelo corre en local, con llama-swap y el motor Splash, en un M5 Max con 128 GB.
- Trabaja con el agente Pi **sin extensiones, sin skills y sin memoria**. Mido el modelo, no el andamiaje.
- Cada ejecución parte de un clon limpio que no contiene la referencia, con el mismo enunciado y el mismo límite de 60 minutos.
- Tres repeticiones por modelo y tarea, de una en una. Un modelo local no es determinista: una sola ejecución es una anécdota.

## El recorrido de cada ejecución

```steps
Clon limpio | El repositorio de la tarea, sin la referencia, con el mismo enunciado para todos.
El modelo trabaja | Con el agente Pi pelado, en local, con un límite de 60 minutos.
Chequeos automáticos | Build, tests ocultos, estructura, alcance, eficiencia SQL y fallos sembrados.
Juez a ciegas | Tres lecturas que comparan el cambio con la referencia sin saber qué modelo lo hizo.
Reglas fijas | El veredicto sale de umbrales escritos antes de ver ningún resultado.
```

## Primero, chequeos que no opinan

Antes de que nadie opine, cada ejecución pasa por chequeos automáticos:

- **Build y suite**: compila sin avisos y pasan los tests del proyecto.
- **Tests ocultos**: tests de contrato que el modelo nunca ve. Esta es la importante. Un modelo puede «arreglar» un test para que salga en verde; no puede arreglar uno que no conoce.
- **Chequeos estructurales**: arquitectura por capas, convenciones y migración.
- **Alcance**: no tocar lo que la tarea no pide. Parece una tontería y no lo es: modificar un fichero compartido «porque sí» es exactamente lo que rechazarías en una revisión.
- **Eficiencia**: consultas SQL por endpoint sobre un conjunto de datos sembrado. Aprueba hasta 1,2 veces lo que hace la referencia. Esto caza el N+1 que ningún test funcional ve.
- **Fallos sembrados**: en las tareas de arreglo, cada fallo tiene su propio chequeo.

## Después, un juez a ciegas

Un modelo frontera (Claude Sonnet 5.5) compara cada cambio con la referencia **sin saber qué modelo lo escribió**, tres veces por ejecución, en corrección, legibilidad, minimalidad y convenciones. Un 3 significa «igual que la referencia».

```callout clave
**El juez nunca anula un chequeo.** Si algo falla un chequeo, falla, diga lo que diga el juez.
```

## Y un plan, ¿cómo se puntúa?

Un plan no compila, así que se mide de otra forma. Convertí el plan de referencia en una lista cerrada de decisiones verificables: 6 críticas, 11 normales y 6 «anti-decisiones» que un buen plan no debe tomar. El juez dice, citando el propio plan, si cada decisión está cubierta, falta o se contradice. Lo que el plan da por existente en el repositorio se busca en el repositorio: si no está, es una invención.

A partir de ahí todo es aritmética, con umbrales escritos de antemano. Sirve para cosas como esta: casi todos los modelos se dejan, en alguna de sus ejecuciones, la misma decisión crítica: un índice único parcial que impide prestar dos veces el mismo objeto a la vez. Es justo el tipo de detalle que separa un plan que funciona de uno que funciona hasta el primer problema de concurrencia.

## Reglas fijas, escritas antes de mirar

El veredicto de cada modelo sale de reglas iguales para todos y publicadas en la [página de método](/bench/metodo.html): sin supervisión, con revisión ligera, con revisión a fondo o no apto. Las escribí antes de ver los resultados, y cuando un modelo no las cumple, no las cambio.

Esto tiene consecuencias incómodas. Cuando la variante MLX de Qwen 4 agotó el límite de tokens pensando en dos de sus tres ejecuciones, la tentación era repetirla con menos razonamiento. No lo hice: en las mismas condiciones que los demás, no entregó. No apto. Si cambio las reglas para un modelo, el ranking deja de significar algo.

## Lo que he aprendido midiendo

- **La velocidad no es calidad.** El modelo más rápido del benchmark es dos veces más rápido que el líder y queda a 5 puntos de él en cercanía a la referencia.
- **Los modelos locales arreglan lo que rompe y no ven lo que afea.** Arreglan los fallos que tumban el build y se dejan los de calidad: duplicación, un comentario engañoso, un nombre que incumple las convenciones. Una y otra vez, los mismos.
- **Un buen plan ayuda mucho.** Con el plan delante, Swift-Inkling 2 Mini pasa de un 2 a un 4 sobre 4 en minimalidad y deja de tocar lo que no debe.
- **Ninguno llega a la referencia.** El mejor no pasa del 95 % de cercanía. Para código que va a producción, la revisión sigue siendo necesaria.

## Los límites (que también hay que contar)

Vale para estas cinco tareas, en este stack y con este agente. Es un solo proyecto y una sola máquina. Los modelos, los motores y el agente cambian cada semana, así que cada cifra vale para las versiones con que se midió. No es un ranking universal de modelos: es una respuesta concreta a una pregunta concreta.

Y esa es, para mí, la lección de fondo: **un benchmark útil no es el que da un número, es el que te dice para qué te sirve cada modelo.** Lo demás es una lista de tareas en HTML.
