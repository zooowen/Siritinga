# Siritinga

Juego de preguntas en vivo, al estilo Kahoot o Blooket, para la clase de 5.º de DLI (español) de Óscar Robles Braojos en Discovery Elementary (Vernal, Utah). Se publica con GitHub Pages en https://zooowen.github.io/Siritinga/.

## Normas de trabajo

- **Idioma:** responde siempre en español de España, siguiendo la RAE, con un tono natural y cercano. Los textos del juego también van en español de España, **sin palabras en inglés** en ningún juego (ni «emoji», ni «finish», ni nombres de fiestas en inglés). Única excepción: el vocabulario en inglés del banco de 5.1.1, que prepara el examen RISE.
- **Derechos de autor:** usa solo material con licencia libre (CC0, MIT…) o material del propio Óscar. Nada de personajes, logotipos ni música con derechos. Las licencias de terceros se guardan junto a los archivos, por ejemplo `kit/LICENSE-Quaternius-CC0.txt` y `js/three.LICENSE`.
- **Contenido:** apto para niños de 10–11 años. En Navidad, el contenido es laico (nada religioso, por ejemplo nada de la misa del gallo).
- **Contraseñas:** no se escriben nunca. Óscar inicia sesión él mismo en Canvas y en cualquier otro servicio.
- **Publicar:** Óscar quiere que publiquemos nosotros directamente en GitHub (rama `main`).

## Bancos de matemáticas: formato i-Ready

Óscar usa i-Ready Classroom Mathematics. Los bancos de mates siguen ese formato: preguntas etiquetadas por lección y sesión («Lección 10 · Explora / Desarrolla», «Refina»), modelos de i-Ready (tabla de valor posicional `sm-pvc-…`, cuadrículas de centésimas, recta numérica abierta para «sumar para restar»), personajes con estrategias, «Analiza el error» y estimación para comprobar si un resultado es razonable. Las respuestas incorrectas salen de errores reales de los alumnos. Los números se calculan con un script, no a mano.

## Estructura

- `index.html`: toda la aplicación en un solo archivo (unos 15 MB). Contiene la pantalla del maestro, la del alumno, los modos de juego, los bancos de preguntas (`SAMPLE_BANKS`) y los recursos pequeños incrustados.
- `img/`: recursos grandes como archivos aparte, en WebP:
  - `img/sab/`: galeón del saboteador;
  - `img/merc/`: fichas y banderas de Mercaderes;
  - `img/fin/`: finales ilustrados de cada juego;
  - `img/tol/`: mapa y portada de Toletum;
  - `img/cofre/`: cofres.
- `js/three.min.js` (three.js r149) y `js/tol3d.js`: motor 3D de Toletum, el pilla-pilla en Toledo. Se cargan solo cuando hace falta.
- `kit/`: piezas 3D horneadas del «Medieval Village MegaKit» de Quaternius (CC0), en `kit.bin` y `kit.json`, con sus texturas.
- `musica/`, `taller-divisiones.html`: otros recursos.

### Conceptos clave del código

- **Modos de juego:**
  - `MODES` guarda nombre, icono, descripción, `hw` (si sirve como tarea), `min` (mínimo de alumnos) y `board`.
  - La lógica de cada modo está en `BG[modo]`, con `init`, `late`, `answer`, `panel`, `rank` y `end`.
- **Maestro:** `hostMsg(conn,d)` recibe los mensajes de los alumnos; `hsend(p,msg)` envía a un alumno. Otras funciones: `startGame`, `sendQuestion`, `renderPanel` y `endGame` → `modeFinale` → `endGameRest`.
- **Alumno:** `playerMsg(d)` y `show(id)` para cambiar de pantalla. Las pantallas `s-*` del maestro están listadas en `HOST_SCR`.
- **Bancos de preguntas:** cada línea sigue el formato `pregunta | correcta | mal1 | mal2 | mal3 [| clave de dibujo]`. Cuidado: si la última opción coincide con una clave de imagen (por ejemplo «casa»), se interpreta como dibujo.
- **Modo de prueba:**
  - `testGame`, `quickTest`, `testBot` y `testSolo`.
  - Cada tarjeta de juego tiene un botón «🧪 Probar ya».
  - No guarda nada en la clase.
- **Enlaces directos:**
  - `?banco=<k>` abre la partida con un banco ya elegido.
  - `#tarea=...` abre una tarea.
  - `?prueba=<canal>` abre la ventana de alumno del modo de prueba.

## Versiones

Cada cambio publicado sube la versión:

1. Actualiza la línea del pie: `Versión N · DD/MM/AAAA · descripción breve del cambio`.
2. Si cambias `js/tol3d.js`, sube también su `?v=` en `tag3dLoad`.
3. Haz el commit en español, con el formato `vN: descripción`.
4. Sube los cambios: `git push origin main`.

Después de cada versión hay que actualizar los enlaces de Canvas (ver abajo).

## Pruebas

- Pruebas con Playwright en `pruebas/`. Antes, sirve el repositorio en local:
  - `python3 -m http.server 8765`
  - `node pruebas/todos-los-juegos.js` arranca cada juego en modo de prueba y comprueba que empieza sin errores.
  - `node pruebas/movil-modo-prueba.js` hace lo mismo simulando un iPhone, en una sola pantalla.
- Para el 3D sin tarjeta gráfica, lanza Chromium con `--use-gl=swiftshader --enable-unsafe-swiftshader`.
- Haz siempre una prueba antes de publicar. Así se evita repetir lo de la v87, cuando un error de sintaxis dejó la página en blanco.

## Enlaces de Canvas

Curso 36822 en uintah.instructure.com. Hay que actualizar el `?v=N` del enlace de Siritinga en cinco páginas:

- `ciencias-naturales`
- `bienvenidos-a-espanol`
- `refuerzo-de-matematicas`
- `cajon-cultural`
- `inicio-5-dot-o-dual` (página de Inicio 5.º DUAL, bloque «🎮 Siritinga: el juego de la clase»)

La página `estandar-5-dot-1-4-las-capas-de-la-tierra` tiene además el enlace de una tarea (`#tarea=...`). Ese enlace **no** se toca al cambiar de versión.

**Siempre en todos los cursos (petición de Óscar, 17-12-2026):** cada actualización va a TODOS los sitios de Canvas donde haya un enlace a Siritinga con `?v=`, en cualquiera de sus cursos de profesor (`/api/v1/courses?enrollment_type=teacher`). Antes de actualizar, revisa las páginas de todos sus cursos (y módulos, tareas y anuncios) por si ha añadido enlaces nuevos. A 17-12-2026 solo los tiene el curso 36822, en las 5 páginas de arriba. Los enlaces `#tarea=` sin `?v=` no se tocan.

**Cómo se actualizan:** con Óscar ya conectado a Canvas, se ejecuta esto en la consola de una página del curso:

```js
const tok=decodeURIComponent((document.cookie.match(/_csrf_token=([^;]+)/)||[])[1]||'');
for(const v of ['ciencias-naturales','bienvenidos-a-espanol','refuerzo-de-matematicas','cajon-cultural','inicio-5-dot-o-dual']){
  const q=await (await fetch('/api/v1/courses/36822/pages/'+v)).json();
  const fd=new URLSearchParams();fd.set('wiki_page[body]',q.body.replace(/zooowen\.github\.io\/Siritinga\/?\?v=\d+/gi,'zooowen.github.io/Siritinga/?v=N'));
  await fetch('/api/v1/courses/36822/pages/'+v,{method:'PUT',headers:{'X-CSRF-Token':tok,'Content-Type':'application/x-www-form-urlencoded'},body:fd});
}
```

## Recursos

- **GIF animados:** se convierten a WebP animado con Pillow (`save_all=True`, `loop=0`, `quality≈75–80`). Para que vuelvan a empezar desde el principio, se carga con `?t=Date.now()`.
- **Tamaño:** pensar en Chromebooks y en la wifi de clase. Mantener versiones ligeras para las tabletas, como `mapa_s.webp` o `portada_m.webp`.
