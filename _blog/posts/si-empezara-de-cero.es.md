---
title: "Si empezara de cero: aprende IA local con un modelo frontera a tu lado"
description: Por paradójico que suene en una serie sobre IA local, mi consejo para empezar es pagar una suscripción a un modelo en la nube. Que instale, que explique y que responda cada duda mientras tú aprendes haciendo.
date: 2026-12-08
stat: 20 €
stat_label: al mes por un tutor que instala, explica y responde cada duda
cover_alt: Una persona monta un pequeño robot en su escritorio mientras una figura verde luminosa, sentada en una nube, consulta un libro y la guía; las preguntas que surgen se convierten en bombillas.
order: 6
---
Cinco artículos hablando de modelos que corren en tu propio Mac, y el consejo con el que cierro la serie es este: **para empezar con la IA local, apóyate en un modelo de la nube.**

Suena a contradicción. No lo es.

## La paradoja

Todo lo que cuento en esta serie lo aprendí descargando modelos, instalando motores, peleándome con ficheros de configuración y midiendo. Si lo hubiera hecho solo, buscando en foros y viendo vídeos, me habría costado meses más. Y muchas de esas horas no habrían sido aprendizaje: habrían sido pelearme con una ruta mal puesta o con un parámetro que nadie explica.

No lo hice solo. Cada paso lo di con un asistente de IA frontera al lado (en mi caso, Claude), y por unos 20 € al mes tuve algo que no tenía antes: **alguien que instala, explica y responde cada pregunta en el momento en que me surge**, sin juzgar si la pregunta es tonta.

Eso no es delegar el aprendizaje. Es aprender haciendo, con un tutor que no se cansa.

## Mi método, en cinco pasos

```steps
Revisa la promesa | Antes de instalar nada, le pido que lea el anuncio y me diga qué beneficio real tendría en mi máquina y qué parte es marketing.
Que lo instale y lo configure | Descargar el modelo, el motor, el fichero de configuración, el servicio. Lo hace él; yo leo cada paso.
Pregunta cada duda | Por qué este parámetro, qué es esta caché, por qué va lento. Cada respuesta es una clase hecha a tu medida.
Mide antes de creer | Una prueba con tu modelo, tu contexto y tu tarea vale más que cualquier gráfico de un anuncio.
Desconfía de lo que no puedas comprobar | Incluido lo que te diga el asistente. Tú diriges; él ejecuta.
```

## Lo que me ahorró

Unos ejemplos de estos siete meses:

- **Splash, el mismo día que lo encontré.** Leer el anuncio, separar lo medido de lo prometido, instalarlo, configurarlo y probarlo, todo en una conversación. La primera sesión real fue de 53 turnos sin un error.
- **llama-swap.** El fichero que define qué modelo se carga, con qué comando, con qué contexto y con qué alias. Lo montamos juntos, y entendí cada línea porque pregunté por cada línea.
- **El propio [benchmark](/bench/).** El arnés que ejecuta las tareas, los tests ocultos, los chequeos y el juez a ciegas lo construí así: yo decidía qué medir y cómo, y él escribía el código, que yo revisaba.

## Donde se equivoca, y por qué eso también enseña

El asistente no es un oráculo, y precisamente por eso funciona como método.

- **Mi primera medición de Ollama decía que era 10 veces más rápido que MLX.** Era falso. Preguntar «¿por qué sale un número tan bueno?» fue lo que destapó las causas: las peticiones eran idénticas, así que medía la caché de prefijo y no el trabajo real, y un fallo de red provocaba reintentos. Lo cuento en [la parte 3](../motores-de-inferencia-en-mac/).
- **En el borrador de esta misma serie,** una frase decía que macOS *reserva* el 75 % de la memoria para la GPU. Es al revés: es un tope de lo que la GPU puede usar. Lo pillé yo al leerlo, y está corregido en [la parte 2](../como-funciona-un-modelo-local/).

```callout clave
El asistente acelera; tú diriges. **Si no entiendes lo que ha hecho, todavía no ha terminado:** pregunta hasta que lo entiendas.
```

## ¿Y la privacidad?

En [la parte 1](../ia-local-para-que-sirve/) digo que la privacidad es una de las mejores razones para usar modelos locales. No hay contradicción, siempre que separes dos cosas:

```callout ojo
Al asistente en la nube le preguntas por **herramientas, modelos y configuración**: qué motor usar, cómo se instala, por qué falla. **El código privado de tu cliente no se lo pasas**; ese es el trabajo del modelo local, una vez montado.
```

## Cuánto cuesta

```stats
20 € | al mes, el plan de entrada de un proveedor como Anthropic u OpenAI (diciembre de 2026; los precios cambian, míralos)
0 € | los motores y los modelos de esta serie: todos se descargan gratis
1 Mac | es el coste de verdad: la memoria decide qué modelos puedes usar
```

Yo uso Claude, pero el método vale igual con ChatGPT o con el proveedor que cada uno prefiera. Lo importante no es cuál, sino cómo lo usas.

## Por dónde empezaría mañana

Abriría una conversación con un asistente que pueda trabajar en mi terminal y le escribiría algo así:

```
Quiero ejecutar un modelo de código en local en mi Mac de 64 GB.
Antes de instalar nada, explícame qué opciones tengo, qué promete
cada una y qué beneficio real tendría en mi máquina.
Después, instálalo y configúralo conmigo, explicándome cada paso.
```

Y a partir de ahí, cada vez que algo no cuadre, una pregunta. Cuando quieras entender lo que está pasando por dentro, el resto de la serie está aquí: [cómo funciona un modelo local](../como-funciona-un-modelo-local/), [qué motor elegir](../motores-de-inferencia-en-mac/), [por qué el mismo modelo da resultados distintos](../mismo-modelo-distinto-resultado/) y [cómo medirlo de verdad](../como-construi-un-bench-honesto/).

La mejor forma de aprender IA local no es ver vídeos sobre IA local. Es montarla, romperla y preguntar por qué.
