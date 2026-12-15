**Español** · [English](README.md)

![Ping Pong](assets/banner.png)

# Ping Pong

Tu IA te pregunta en una página, tocas tus respuestas y vuelven solas al chat que preguntó. No hay nada que copiar ni pegar.

![La IA abre una página con tres preguntas; la persona toca sus respuestas, presiona Send, una pelota cuadrada cruza la malla y las respuestas aparecen en el chat](assets/demo.gif)

*Corrida real con una panadería inventada. El chat de la izquierda es un dibujo; la página y las respuestas son la herramienta funcionando.*

## El problema que resuelve

Cuando una IA necesita cinco decisiones tuyas, te manda una lista larga y terminas contestando «1 sí, 2 la segunda, 3 no sé…». Una página es más cómoda, pero después tienes que copiar tus respuestas y acordarte de cuál de tus chats abiertos preguntó. Aquí cada página conoce un solo chat: el que la abrió.

## Cómo instalarlo

Necesitas Python 3.9 o más nuevo.

**Claude Code**, un solo comando:

```bash
git clone https://github.com/valalfuzzi/ping-pong-feedback ~/.claude/skills/ping-pong
```

Abre un chat nuevo y dile: *«Usa ping-pong para hacerme tres preguntas sobre mi proyecto»*.

**Sabrás que funcionó cuando** se abra una página en tu navegador, presiones Enviar y Claude siga trabajando con tus respuestas.

**Otra IA que pueda correr comandos en tu computadora** (Codex, Gemini CLI, Cursor y otras): clona el repo donde quieras y agrega esto a su archivo de instrucciones, que casi siempre es `AGENTS.md`:

```
Cuando necesites mi opinión o que decida algo, lee /ruta/a/ping-pong-feedback/SKILL.md y síguelo.
```

**ChatGPT, Claude o Gemini en el navegador** no lo pueden usar: no pueden correr comandos en tu computadora.

## Toma tu diseño

La primera vez, tu IA busca tu marca en el proyecto en el que estás trabajando (los colores de tu web, tus fuentes) y viste la página con eso. Con tres colores alcanza. También le puedes decir: *«Haz que ping-pong se vea como mi web»*.

![La misma página con cuatro diseños: el de fábrica en claro y oscuro, una panadería en naranja cálido y un tablero oscuro en verde](assets/looks.png)

*La panadería y el tablero son inventados. Si no encuentra tu marca, te salen los dos de arriba, que son los míos.*

## Pruébalo sin una IA

```bash
cd ping-pong-feedback
python3 pingpong.py examples/preguntas.json --keep
```

Responde, presiona Enviar y mira tu terminal.

## Qué hace

- Una tarjeta por decisión, con opciones para tocar y una caja de notas.
- Pestañas, cuando hay varias cosas que revisar. Una pestaña puede mostrar una página web que hizo la IA junto a sus preguntas.
- Te dice a qué chat van las respuestas.
- Cuando envías, la página deja de existir y el archivo de preguntas se borra. Con `--keep` el archivo se queda.
- Si ese chat se cerró, te avisa y te deja un botón de Copiar.
- En español y en inglés, claro y oscuro, con tus colores y tus fuentes.

## Es seguro porque

La página vive en tu computadora y no puede cargar ni mandar nada por internet. La única excepción es una vista previa que hizo tu IA, que puede cargar sus propias fuentes o imágenes. Tiene una dirección al azar, acepta una sola respuesta y rechaza lo que venga de otra página web. Tus respuestas sí le llegan a tu IA, igual que si las escribieras en el chat, así que no pongas contraseñas ahí.

<details>
<summary>Detalles técnicos</summary>

- **Stack:** dos archivos chiquitos de Python (solo biblioteca estándar) y uno de HTML. Probado en Python 3.9 y 3.14.
- **Cómo encuentra el chat correcto:** no le hace falta buscarlo. El chat corre el comando y espera; al presionar Enviar, el comando imprime las respuestas y termina. Claude Code despierta al chat que lanzó un comando en segundo plano cuando ese comando termina.
- **Probado con:** Claude Code en macOS. Otras IA deberían funcionar igual, porque solo tienen que correr un comando y leer lo que imprime, pero todavía no las he probado. Tampoco Windows ni Linux.
- **IA que cortan los comandos largos:** `--out respuestas.md` guarda las respuestas en un archivo. Así el comando corre por su cuenta y la IA lee el archivo cuando le dices que terminaste.
- **Seguridad:** escucha solo en `127.0.0.1`, lleva una llave al azar en la dirección, revisa `Host` y `Origin`, tiene una política de contenido estricta y acepta un solo envío. Las vistas previas corren aisladas y no pueden enviar respuestas.
- **Limitaciones:** la página solo abre en la computadora donde corre la IA, así que no en tu celular. Con máquinas remotas (SSH, contenedores, agentes en la nube) el navegador no llega.
- **Tu diseño:** se guarda en `theme.json`, que se queda en tu computadora. Bórralo para volver al de fábrica. Solo acepta colores hex y nombres de fuentes, y rechaza colores que no se puedan leer.
- **Fuentes:** Instrument Serif, VT323 y Press Start 2P, con licencia SIL Open Font License (los textos están en `fonts/`).
- **Formato de las preguntas y del diseño:** en [SKILL.md](SKILL.md) (en inglés).
- **Pruebas:** `python3 -m unittest discover -s tests`

</details>

## Preguntas y siguientes pasos

- Lo que viene: probarlo con otras IA. Si pruebas una, abre un issue y cuéntame cómo te fue.
- Lo comparto tal cual: si algo falla, abre un issue y lo reviso cuando pueda.
- No es oficial. No lo hizo Anthropic, OpenAI ni Google, ni tiene relación con ellos.
- Licencia MIT.

## Más herramientas así

Publico herramientas gratis como esta en mi newsletter, [Val en Nerd Heart](https://valatnerdheart.substack.com).

## Quién lo hizo

Lo hice yo, [Valeria Alfuzzi](https://www.valeriaalfuzzi.com), consultora de Notion y arquitecta de sistemas con IA en [Nerd Heart](https://nerdheart.net). Si quieres algo así para tu negocio, o tienes una idea para mejorarlo, escríbeme a [team@nerdheart.net](mailto:team@nerdheart.net) o pasa por [valeriaalfuzzi.com](https://www.valeriaalfuzzi.com).
