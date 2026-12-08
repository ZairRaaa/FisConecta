# Análisis de arquitectura del frontend de FIS Conecta

| Dato | Valor |
|---|---|
| Fecha | 8 de diciembre de 2026 |
| Rama y commit analizados | `cambios/favio` · `7a48394` |
| Alcance | `FisConecta-Frontend/` completo y, como referencia, las rutas, vistas, servicios y `settings.py` de `FisConecta-Backend/` |
| Método | Lectura de todos los archivos de `src/`, la configuración y los `urls.py` y vistas del backend. Solo se usaron comandos de lectura (`cat`, `grep`, `wc`, `npm ls`, `git log`) y scripts de análisis que no escriben en el proyecto. No se compiló ni se ejecutó la aplicación. |
| Lo que no se revisó | El archivo de Figma. No tengo el enlace, así que la comparación con el diseño se basa en la lista de pantallas de la tarea. |

**Cómo leer este documento.** Cada hallazgo tiene un identificador (por ejemplo `A-02`) para que podamos decir "trabajemos A-02". Las referencias tienen la forma `archivo:líneas` y son enlaces relativos que se abren desde el editor. La severidad sigue esta escala:

- **Alta:** un error visible para el usuario o un problema que bloquea una refactorización segura.
- **Media:** deuda que encarece cada cambio o que causará errores al crecer.
- **Baja:** pulido, consistencia o una mejora que no corre prisa.

---

## 1. Resumen ejecutivo

### 1.1 Cómo está hoy

El frontend es una SPA hecha con React 18 y Vite 6: unas 2.900 líneas repartidas en 12 archivos, todos en el mismo nivel de `src/`. Existe una pantalla para cada una de las del prototipo (ofertas, detalle, perfil, postulaciones, entrevistas, convenio, gestión de ofertas, candidatos, panel y empleabilidad) y algunas más (empresas, notificaciones, convenios para coordinación). El enrutado usa React Router 6 en `App.jsx`. Los archivos agrupan las pantallas por zona y no por funcionalidad: `offers.jsx` contiene cinco pantallas y casi todas atienden a los dos roles con ternarios `admin ? … : …`. Toda la comunicación con Django pasa por `request()`, que está bien diseñada (refresca el JWT con una sola petición en vuelo, sube archivos multipart y descarga blobs). Sin embargo, la misma función decide si la petición va a un "backend falso" de 375 líneas (`demo.js`), que reimplementa reglas de negocio y siempre termina en el paquete de producción. No hay caché de datos del servidor (cada pantalla vuelve a pedirlo todo), ni tests, ni linter, ni formateador. La base visual sí es buena: tokens de color con modo oscuro, componentes `Button`, `Field` y `Modal`, y accesibilidad básica cuidada. Conviene conservarla.

### 1.2 Los 5 problemas principales

1. **Estructura plana con pantallas y roles mezclados** (E-01, E-02, E-03). `offers.jsx` (399 líneas) contiene el listado, el detalle, el editor y las empresas. `process.jsx` mezcla entrevistas y convenios. Hay unas 65 bifurcaciones por rol en 4 archivos. Además, la capa "compartida" `ui.jsx` depende de la API y de la lógica de dominio.
2. **El modo demo está acoplado a la capa de API y duplica reglas del backend** (D-01, D-02). `api.js` importa `demo.js` de forma estática, así que el demo se publica en producción aunque se compile con `VITE_ENABLE_DEMO=false`. Las reglas que reimplementa ya divergen del backend: "cierra pronto" con ≤5 días frente a ≤7, y un checklist de convenio con 2 reglas frente a 8.
3. **Datos del servidor sin caché ni invalidación** (S-01, S-02, A-06). Cada componente pide sus datos con `useLoad` y los recarga a mano con `reload()`. Para contar candidatos, "Gestión de ofertas" descarga **todas** las ofertas y **todas** las postulaciones, página por página y en secuencia, cada vez que se abre.
4. **La navegación tiene enlaces rotos y no conserva el contexto** (N-01, N-02, N-03). El backend genera notificaciones con enlaces a `/admin/convenios/{id}` y `/admin/entrevistas/{id}`, rutas que no existen en el frontend y llevan a "Página no encontrada". Al iniciar sesión se pierde el enlace al que se quería ir, y en 7 listados los filtros y la página viven en estado local, de modo que se pierden al pulsar "atrás".
5. **Nada protege los cambios** (Q-01, A-02). Hay cero tests (el backend tiene 61), no hay ESLint ni Prettier, hay líneas de hasta 238 caracteres y la integración continua solo prueba el backend. Además, los errores de la API se aplanan a un texto, así que un 400 no se puede mostrar junto al campo que lo causó.

### 1.3 Calificación por área

| Área | Nota (1-5) | Justificación |
|---|:---:|---|
| Estructura | **2** | No hay dependencias circulares y los nombres son claros, pero los archivos agrupan varias pantallas y varios dominios, los roles se mezclan en cada componente, hay importaciones cruzadas entre "pantallas" (`dashboard → offers`, `applications → process`) y la capa de UI depende de la API. |
| API | **3** | El núcleo es sólido: refresco con una sola petición en vuelo y compatible con la rotación, cierre de sesión con lista negra, `FormData`, blobs y `safeUrl`. Le restan que `api.js` mezcla cinco responsabilidades con el demo, que los errores se aplanan a texto sin errores por campo, que no hay manejo transversal de 403 y 404, y que `getAll` provoca sobrecarga. |
| Estado | **2** | Carga y error se manejan de forma uniforme (`useLoad`, `Loaded`) y `useAction` bloquea el doble envío. A cambio, no hay caché compartida, las invalidaciones son manuales, el "estado global" se pasa por el contexto del `<Outlet>`, cada aviso vuelve a pintar todo el árbol y los filtros se guardan en estado local. |
| UI | **3** | Hay buenos componentes base (el `Modal` usa `<dialog>` nativo, el `Field` envuelve el input con su `<label>`), tokens de color con modo oscuro, enlace para saltar al contenido, `focus-visible` y `prefers-reduced-motion`. Pero todo está en un CSS global de 422 líneas con 39 tamaños de letra distintos y 43 colores escritos a mano, Tailwind está a medio usar, las fuentes del diseño no se cargan y la lista de convenios no se adapta al móvil. |
| Calidad | **2** | Hay 0 tests, no hay lint ni formato, las líneas son muy largas y hay lógica duplicada. A favor: ningún `console.log`, ningún `dangerouslySetInnerHTML`, ningún secreto en el código, ninguna importación sin usar, ningún CSS muerto y enlaces externos saneados. |

### 1.4 Lo que está bien y conviene conservar

- **Refresco del JWT con una sola petición en vuelo** ([api.js:76-95](../src/api.js#L76-L95)). Si varias peticiones reciben 401 a la vez, solo una llama a `token/refresh/`, y se aceptan los refresh rotados.
- **Saneamiento de URL** ([api.js:166-174](../src/api.js#L166-L174)) y enlaces de notificación limitados a rutas internas ([dashboard.jsx:187](../src/dashboard.jsx#L187)).
- **Filtros de ofertas en la URL** ([offers.jsx:37-57](../src/offers.jsx#L37-L57)) y el **modal de postulación en la URL** (`?postular=1`, [offers.jsx:154](../src/offers.jsx#L154)): con "atrás" se cierra el modal. Es el patrón que hay que extender al resto.
- **`useAction` con candado** ([ui.jsx:33-53](../src/ui.jsx#L33-L53)), que evita el doble envío de formularios.
- **`Modal` con `<dialog>` nativo** ([ui.jsx:184-196](../src/ui.jsx#L184-L196)): atrapa el foco y se cierra con Esc sin librerías.
- **Tokens de color con modo oscuro** ([styles.css:5-60](../src/styles.css#L5-L60)), con buen contraste en casi todos los pares (ver U-07).
- **Las reglas legales no están duplicadas en el código real**: RMV de S/ 1230, 360 h, 6 h diarias y Ley 28518. El frontend muestra el checklist que calcula el backend ([process.jsx:281-282](../src/process.jsx#L281-L282)).

---

## 2. Stack y configuración actual

| Elemento | Estado actual | Evidencia y comentario |
|---|---|---|
| React | 18.3.1 | [package.json:13-14](../package.json#L13-L14). No se usa `<StrictMode>` ([main.jsx:9](../src/main.jsx#L9)). |
| Router | react-router-dom 6.30.1 en modo declarativo (`<Routes>`) | [package.json:15](../package.json#L15), [App.jsx:88-116](../src/App.jsx#L88-L116). No usa el "data router" (`createBrowserRouter`), aunque la versión instalada ya lo incluye. |
| Íconos | lucide-react 0.468.0 | [package.json:12](../package.json#L12). Esta versión no añade `aria-hidden` por defecto (comprobado en `node_modules`). |
| Bundler | Vite 6.3.6 | [vite.config.js](../vite.config.js). El JSX se transforma con esbuild (`esbuild: { jsx: 'automatic' }`, línea 9) **sin `@vitejs/plugin-react`**, así que no hay React Fast Refresh: cada cambio recarga la página y se pierde el estado. |
| Proxy de desarrollo | `/api` y `/media` → `DJANGO_PROXY_TARGET` o `http://127.0.0.1:8000` | [vite.config.js:5-6](../vite.config.js#L5-L6). |
| CSS | Tailwind 3.4.17 + PostCSS 8.5.6 + autoprefixer | [tailwind.config.js](../tailwind.config.js), [postcss.config.js](../postcss.config.js). Se usan solo 15 utilidades (unas 52 veces en total). Ver U-03. |
| TypeScript | No hay | Ni `tsconfig` ni `jsconfig`. Todo es `.js` o `.jsx`. |
| ESLint y Prettier | No hay | No figuran en `devDependencies` ([package.json:17-22](../package.json#L17-L22)) ni hay archivos de configuración. |
| Tests | No hay | Ni dependencias, ni archivos `*.test.*`, ni script `test`. |
| Scripts | `dev`, `build`, `preview` | [package.json:6-10](../package.json#L6-L10). Faltan `lint`, `format` y `test`. |
| Node | `engines: ">=20"`. El Dockerfile usa `node:22`. En local hay v24.12.0. | [package.json:23](../package.json#L23), [Dockerfile:1](../../Dockerfile#L1). No hay `.nvmrc`. |
| Variables de entorno | `VITE_API_BASE_URL`, `VITE_ENABLE_DEMO`, `VITE_DEMO_ONLY`, `VITE_HASH_ROUTER`, `DJANGO_PROXY_TARGET` | Se leen en tres archivos distintos ([api.js:3](../src/api.js#L3), [App.jsx:16-17](../src/App.jsx#L16-L17), [main.jsx:6](../src/main.jsx#L6)). `VITE_HASH_ROUTER` **no aparece** en [.env.example](../.env.example). No hay archivo `.env` en el frontend; `.gitignore` lo excluye. |
| `index.html` | `lang="es-PE"`, descripción y favicon | [index.html](../index.html). `theme-color="#f5f7f4"` (verdoso) y el favicon verde y lima ([public/favicon.svg:2-3](../public/favicon.svg#L2-L3)) no coinciden con la paleta azul de la UI. No se carga ninguna fuente. |
| Paquete de producción | `dist/` compilado en local: un solo JS de 297,8 kB (sin gzip) y un CSS de 32,8 kB | Sin división de código. El JS contiene `fisconecta-demo-v1`, `Valentina` y `Andina Soft` (comprobado con `grep`), es decir, el demo completo. |
| Despliegue | Docker: compila con `VITE_HASH_ROUTER=true VITE_ENABLE_DEMO=false` y Django sirve `index.html` en `/` | [Dockerfile:6](../../Dockerfile#L6), [production_urls.py:24-31](../../FisConecta-Backend/config/production_urls.py#L24-L31). |
| Integración continua | Solo backend | [.github/workflows/test.yml:10-12](../../.github/workflows/test.yml#L10-L12) (`working-directory: FisConecta-Backend`). Nadie compila ni prueba el frontend en CI. |

---

## 3. Inventario y mapa de dependencias

### 3.1 Inventario de `src/`

Leyenda de contenido: **C** componentes · **H** hooks · **API** llamadas HTTP · **N** lógica o reglas de negocio · **D** datos demo · **E** estilos · **U** utilidades.

| Archivo | Líneas | Contenido | Exporta | Lo importan |
|---|---:|---|---|---|
| `main.jsx` | 9 | Punto de entrada. Elige `BrowserRouter` o `HashRouter` según el entorno, monta `<App>` e importa el CSS. | — | `index.html:13` |
| `App.jsx` | 246 | **C** `App` (rutas, sesión, tema, avisos), `Shell` (diseño con barra lateral y superior), `Auth` (ingreso y registro), `ThemeButton`, `AdminOutlet`. **API** registro, contador de no leídas, `signIn`/`signOut`. **N** guardas por rol, validación del dominio `@uncp.edu.pe`, menús por rol. | `App` | `main.jsx` |
| `api.js` | 183 | **API** cliente `fetch`, refresco JWT, sesión en `sessionStorage`, ingreso, cierre de sesión e ingreso demo, paginación (`query`, `rows`, `getAll`) y URLs (`safeUrl`, `privateUploadPath`). Desvía las peticiones al demo. | `currentSession`, `setSession`, `ApiError`, `request`, `signIn`, `signInDemo`, `signOut`, `query`, `rows`, `getAll`, `safeUrl`, `privateUploadPath` | `App`, `ui`, `dashboard`, `offers`, `applications`, `profile`, `process` |
| `demo.js` | 375 | **D** semilla de datos. **N** un "backend" simulado que enruta por segmentos de URL y reimplementa reglas (postular, publicar, propuesta, convenio, panel), con estado persistido en `localStorage`. | `demoRequest` | `api.js` |
| `domain.js` | 56 | **N** etiquetas, listas de estados, tipos y modalidades, tipos de documento. **U** fechas en hora de Lima, moneda, nombres, iniciales y opciones de `<select>`. | `labels`, `modalities`, `offerTypes`, `applicationStates`, `openStates`, `documentTypes`, `option`, `dataOptions`, `fullName`, `companyName`, `initials`, `numberOrNull`, `dateOffset`, `formatDate`, `currency`, `limaIso` | `App`, `ui`, `demo`, `dashboard`, `offers`, `applications`, `profile`, `process` |
| `ui.jsx` | 207 | **H** `useWorkspace`, `useLoad`, `useAction`. **C** 17 componentes (`Button`, `Field`, `Modal`, `Badge`…). **API** `AttachmentLink` descarga archivos. **U** `confirmAction`, `updateField`. | 22 símbolos | `App`, `dashboard`, `offers`, `applications`, `profile`, `process` |
| `dashboard.jsx` | 193 | **C** `StudentHome`, `AdminHome`, `Reports` (con `ImportGraduates`) y `Notifications`: cuatro pantallas de cuatro dominios distintos. **API** resumen, panel, empleabilidad, importación CSV y notificaciones. | `StudentHome`, `AdminHome`, `Reports`, `Notifications` | `App` |
| `offers.jsx` | 399 | **C** `OfferCard`, `Offers` (estudiante y administrador), `OfferDetail`/`OfferDescription`, `OfferEditor`/`OfferForm`, `Companies`/`CompanyForm`. **N** campos editables de una oferta activa y el ejemplo "de Figma". | `OfferCard`, `Offers`, `OfferDetail`, `OfferEditor`, `Companies` | `App`, `dashboard` |
| `applications.jsx` | 280 | **C** `Applications`, `Candidates`, `ApplicationDetail`/`ApplicationBody`, `Timeline`, `StatusForm`, `Proposal`, `ProposalForm`. **N** "para retroceder hay que comentar". | `Applications`, `Candidates`, `ApplicationDetail`, `Timeline` | `App` |
| `process.jsx` | 362 | **C** `Interviews`, `InterviewDetail`, `InterviewSchedule`, `InterviewAction`, `Agreements`, `AgreementDetail`/`AgreementBody`, `AgreementForm`. **N** estados abiertos, estados del convenio y campos por rol. | `Interviews`, `InterviewDetail`, `InterviewSchedule`, `Agreements`, `AgreementDetail` | `App`, `applications` |
| `profile.jsx` | 155 | **C** `StudentProfile`, `ProfileForm`, `Section`. **API** perfil, CV y GitHub. **N** validación del CV (PDF de hasta 5 MB). | `StudentProfile` | `App` |
| `styles.css` | 422 | **E** directivas de Tailwind, tokens claro y oscuro, todas las clases globales y las *media queries*. | — | `main.jsx` |
| **Total** | **2.887** | | | |

Exportaciones que **ningún otro archivo** importa (se usan solo dentro del propio archivo): `Timeline` (applications.jsx), `setSession` y `ApiError` (api.js) y `Loading` (ui.jsx). No es código muerto, pero sí una API pública más grande de lo necesario.

Comprobaciones de código muerto: un script de lectura no encontró **ninguna importación sin usar** ni **ninguna clase CSS sin usar**. Las clases que parecían huérfanas (`btn-danger`, `badge-amber`…) se generan dinámicamente con `` `btn-${variant}` ``.

### 3.2 Diagrama de dependencias

Las líneas punteadas marcan dependencias problemáticas (se explican en E-03 y D-01).

```mermaid
flowchart TD
  html["index.html"] --> main["main.jsx · 9"]
  main --> App["App.jsx · 246"]
  main --> css["styles.css · 422"]

  App --> dashboard["dashboard.jsx · 193"]
  App --> offers["offers.jsx · 399"]
  App --> applications["applications.jsx · 280"]
  App --> profile["profile.jsx · 155"]
  App --> process["process.jsx · 362"]
  App --> ui["ui.jsx · 207"]
  App --> api["api.js · 183"]
  App --> domain["domain.js · 56"]

  dashboard -. "OfferCard" .-> offers
  applications -. "InterviewSchedule" .-> process

  dashboard --> ui
  offers --> ui
  applications --> ui
  profile --> ui
  process --> ui

  dashboard --> api
  offers --> api
  applications --> api
  profile --> api
  process --> api

  dashboard --> domain
  offers --> domain
  applications --> domain
  profile --> domain
  process --> domain

  ui -. "request, safeUrl" .-> api
  ui --> domain
  api -. "demoRequest" .-> demo["demo.js · 375"]
  demo --> domain
```

### 3.3 Dependencias circulares

**No hay ninguna.** Las importaciones forman un grafo acíclico. Aun así, hay cuatro dependencias que van en la dirección equivocada:

| Dependencia | Problema |
|---|---|
| `api.js → demo.js` ([api.js:1](../src/api.js#L1)) | La infraestructura depende de los datos de prueba, así que el demo nunca se puede quitar del paquete (D-01). |
| `ui.jsx → api.js` ([ui.jsx:4](../src/ui.jsx#L4)) | Los componentes "compartidos" hacen peticiones HTTP (`AttachmentLink`), por lo que no se pueden probar ni reutilizar sin la API. |
| `dashboard.jsx → offers.jsx` ([dashboard.jsx:6](../src/dashboard.jsx#L6)) | Una pantalla importa un componente de otra pantalla. |
| `applications.jsx → process.jsx` ([applications.jsx:6](../src/applications.jsx#L6)) | Lo mismo: postulaciones depende del archivo de entrevistas y convenios. |

---

## 4. Hallazgos detallados

### Tabla resumen

| ID | Área | Severidad | Título |
|---|---|---|---|
| E-01 | Estructura | Alta | Archivos con varias pantallas y varios dominios |
| E-02 | Estructura | Media | Componentes que mezclan los dos roles |
| E-03 | Estructura | Media | Dependencias cruzadas y capa de UI acoplada a la API |
| E-04 | Estructura | Media | Estado global pasado por el contexto del `<Outlet>` |
| E-05 | Estructura | Media | `App.jsx` concentra demasiadas responsabilidades |
| E-06 | Estructura | Media | Código duplicado |
| E-07 | Estructura | Media | Líneas muy largas y JSX denso |
| N-01 | Navegación | **Alta** | Enlaces de notificación a rutas que no existen |
| N-02 | Navegación | Media | Se pierde el destino al iniciar sesión |
| N-03 | Navegación | Media | Filtros y paginación en estado local en 7 listados |
| N-04 | Navegación | Media | Guardas por rol dispersas en ternarios |
| N-05 | Navegación | Baja | `HashRouter` en producción por falta de una ruta comodín en Django |
| N-06 | Navegación | Baja | Scroll y foco al cambiar de pantalla |
| N-07 | Navegación | Baja | Enlaces "Volver" con destino fijo y título de pestaña estático |
| A-01 | API | **Alta** | `api.js` mezcla cinco responsabilidades y depende del demo |
| A-02 | API | Media | Los errores se aplanan a texto |
| A-03 | API | Media | La sesión tiene dos fuentes de verdad y un evento global |
| A-04 | API | Media | Tokens en `sessionStorage` |
| A-05 | API | Media | Sin manejo transversal de 403 y 404 |
| A-06 | API | Media | `getAll` secuencial para contar (sobrecarga) |
| A-07 | API | Baja | Rutas de la API como texto dentro de los componentes |
| A-08 | API | Baja | Subidas y descargas: lógica duplicada y diferencias entre desarrollo y producción |
| A-09 | API | Baja | Mensajes técnicos para el usuario final |
| D-01 | Demo | **Alta** | El demo está acoplado y siempre se empaqueta |
| D-02 | Demo | **Alta** | El demo reimplementa reglas del backend y ya diverge |
| D-03 | Demo | Media | La UI real conoce detalles del demo |
| D-04 | Demo | Baja | El almacén del demo no tiene reinicio ni migración |
| R-01 | Dominio | Media | Etiquetas duplicadas y distintas a las del backend |
| R-02 | Dominio | Media | Listas de estados y campos copiadas del backend |
| R-03 | Dominio | Baja | Límites de validación copiados (30 h, 5 MB, 3 áreas) |
| R-04 | Dominio | Baja | Formateo mezclado con dominio |
| S-01 | Estado | Media | Sin caché compartida de datos del servidor |
| S-02 | Estado | Media | Invalidación manual y datos que quedan obsoletos |
| S-03 | Estado | Baja | Re-renderizados innecesarios |
| S-04 | Estado | Baja | Estados de carga y error: uniformes pero básicos |
| U-01 | UI | Media | Un único CSS global de 422 líneas |
| U-02 | UI | Media | Tokens incompletos (espaciado, tipografía, radios) |
| U-03 | UI | Media | Tailwind a medias y tipografía del diseño sin cargar |
| U-04 | UI | Baja | Identidad visual inconsistente (`theme-color`, favicon) |
| U-05 | UI | Media | Responsive: la lista de convenios no se adapta al móvil |
| U-06 | UI | Baja | Destello del tema claro al cargar en modo oscuro |
| U-07 | UI | Baja | Contraste insuficiente de `--dim` sobre `--canvas` |
| U-08 | UI | Baja | Íconos decorativos sin `aria-hidden` |
| U-09 | UI | Baja | `Field` sin error por campo ni `aria-describedby` |
| Q-01 | Calidad | **Alta** | Sin tests, sin linter, sin formateador y sin CI del frontend |
| Q-02 | Calidad | Media | Sin React Fast Refresh ni `StrictMode` |
| Q-03 | Calidad | Baja | Variables de entorno dispersas y una sin documentar |
| Q-04 | Calidad | Media | El demo está activado por defecto si no se configura |
| Q-05 | Calidad | Baja | `key={index}` en listas |

---

### 4.1 Estructura y responsabilidades

#### E-01 · Archivos con varias pantallas y varios dominios — **Alta**

**Evidencia.**
- [offers.jsx:13-399](../src/offers.jsx#L13-L399): `OfferCard`, `Offers`, `OfferDetail`, `OfferEditor` y `Companies`. Son cinco pantallas, y una de ellas (empresas) ni siquiera es del dominio de ofertas.
- [process.jsx:10-179](../src/process.jsx#L10-L179) son entrevistas y [process.jsx:181-362](../src/process.jsx#L181-L362) son convenios: dos dominios en un solo archivo.
- [dashboard.jsx](../src/dashboard.jsx): inicio del estudiante, panel del administrador, empleabilidad y notificaciones.
- [applications.jsx:201-280](../src/applications.jsx#L201-L280): la propuesta de prácticas (`Proposal`, `ProposalForm`) pertenece al módulo `convenios` del backend ([convenios/urls.py:10-14](../../FisConecta-Backend/convenios/urls.py#L10-L14)), pero vive en postulaciones.

**Por qué es un problema.** Para cambiar una pantalla hay que abrir un archivo de 400 líneas y localizarla entre otras. Dos personas que trabajan en pantallas distintas chocan en el mismo archivo (conflictos de *merge*). Tampoco se puede dividir el paquete por pantalla, y los nombres (`process.jsx`, `dashboard.jsx`) no indican qué contienen.

**Recomendación.** Organizar por funcionalidad (sección 6): un archivo por pantalla dentro de `features/<dominio>/pages/` y los componentes de cada pantalla en `components/`. La propuesta pasa a `features/convenios/`.

#### E-02 · Componentes que mezclan los dos roles — **Media**

**Evidencia.**
- Contando `admin ?`, `admin &&` y `!admin` hay unas 65 expresiones condicionales por rol: 19 en `offers.jsx`, 18 en `applications.jsx`, 18 en `process.jsx` y 10 en `App.jsx`.
- [offers.jsx:65-124](../src/offers.jsx#L65-L124): `Offers` muestra tarjetas con filtros al estudiante y, al administrador, una tabla con métricas y pestañas. Comparten muy poco.
  ```jsx
  {offers.length ? (admin ? <div className="table-wrap"><table>…</table></div> : <div className="offer-grid">…</div>)
  ```
- [offers.jsx:196-210](../src/offers.jsx#L196-L210): el panel lateral del detalle es completamente distinto para cada rol.

**Por qué es un problema.** Cada cambio para un rol obliga a revisar que no se rompa el otro. Además, las pantallas del administrador y del estudiante evolucionan por separado en el prototipo (escritorio frente a móvil).

**Recomendación.** Usar páginas separadas cuando la pantalla es distinta (por ejemplo `OffersPage` para el estudiante y `AdminOffersPage`) y, cuando la pantalla es la misma con acciones distintas, componentes por rol (`OfferAdminActions` frente a `ApplyPanel`).

#### E-03 · Dependencias cruzadas y capa de UI acoplada a la API — **Media**

**Evidencia.** Ver la sección 3.3: [ui.jsx:4-5](../src/ui.jsx#L4-L5) importa `request`, `safeUrl` y `labels`, y además [ui.jsx:2](../src/ui.jsx#L2) importa `useOutletContext` del router. Por otro lado, [dashboard.jsx:6](../src/dashboard.jsx#L6) importa `OfferCard` desde `offers.jsx` y [applications.jsx:6](../src/applications.jsx#L6) importa `InterviewSchedule` desde `process.jsx`.

**Por qué es un problema.** Los componentes "de base" no se pueden probar sin montar el router y la API. Cuando se muevan los archivos, estas importaciones cruzadas son las que fallan primero.

**Recomendación.** Mantener `shared/ui` puramente visual (sin API ni router). Llevar `AttachmentLink` a `shared/files/`. Las importaciones entre funcionalidades se hacen solo a través de su `index.js` público y respetando las reglas de la sección 6.2.

#### E-04 · Estado global pasado por el contexto del `<Outlet>` — **Media**

**Evidencia.**
- [App.jsx:175](../src/App.jsx#L175):
  ```jsx
  <Outlet context={{ admin, user: session.user, demo: session.demo, notify, refreshNotifications: bell.reload }} />
  ```
- [ui.jsx:7-9](../src/ui.jsx#L7-L9) (`useWorkspace = useOutletContext`) y [App.jsx:119-121](../src/App.jsx#L119-L121), un `AdminOutlet` que existe solo para reenviar el contexto al nivel anidado `/admin`.

**Por qué es un problema.** La sesión, los avisos y la campana se comparten "por accidente" a través del router. Cualquier componente que no se pinte dentro de ese `<Outlet>` (un modal en un portal, un test o una ruta nueva sin `AdminOutlet`) recibe `undefined`. Además, el objeto se recrea en cada render (ver S-03).

**Recomendación.** Usar proveedores explícitos: `AuthProvider` (con `useSession()`), `ToastProvider` (con `useToast()`) y el contador de notificaciones como consulta de TanStack Query (`useUnreadCount()`), que se invalida sin pasar funciones de un componente a otro.

#### E-05 · `App.jsx` concentra demasiadas responsabilidades — **Media**

**Evidencia.** En [App.jsx](../src/App.jsx) conviven el estado de sesión ([39-43](../src/App.jsx#L39-L43)), el tema ([44, 49-52](../src/App.jsx#L44-L52)), los avisos ([45, 58-62](../src/App.jsx#L58-L62)), el evento de sesión terminada ([53-57](../src/App.jsx#L53-L57)), la tabla de rutas ([88-116](../src/App.jsx#L88-L116)), el diseño completo ([123-182](../src/App.jsx#L123-L182)) y las pantallas de ingreso y registro ([184-246](../src/App.jsx#L184-L246)).

**Por qué es un problema.** Es el archivo que más se toca y el que más conflictos genera. Tampoco se pueden probar las partes por separado.

**Recomendación.** Separar en `app/providers.jsx`, `app/router.jsx`, `app/layouts/AppShell.jsx` y `features/auth/pages/{LoginPage,RegisterPage}.jsx` (sección 6.4).

#### E-06 · Código duplicado — **Media**

| Duplicación | Evidencia |
|---|---|
| Descarga de un blob con `createObjectURL` | [ui.jsx:81-89](../src/ui.jsx#L81-L89) y [process.jsx:43-53](../src/process.jsx#L43-L53), casi idénticos. |
| Patrón "modal + formulario + `useAction` + `ErrorBlock` + botones" | 9 modales: [dashboard.jsx:145](../src/dashboard.jsx#L145), [offers.jsx:221](../src/offers.jsx#L221), [offers.jsx:379](../src/offers.jsx#L379), [applications.jsx:188](../src/applications.jsx#L188), [applications.jsx:242](../src/applications.jsx#L242), [applications.jsx:264](../src/applications.jsx#L264), [process.jsx:118](../src/process.jsx#L118), [process.jsx:158](../src/process.jsx#L158), [process.jsx:341](../src/process.jsx#L341). |
| Patrón "filtro de estado + página + `useLoad` + tabla + `Empty` + `Pagination`" | `Applications`, `Candidates`, `Interviews`, `Agreements` y `Notifications` repiten la misma estructura ([applications.jsx:9-40](../src/applications.jsx#L9-L40), [process.jsx:183-207](../src/process.jsx#L183-L207)…). |
| Normalizar "texto u objeto" | [applications.jsx:130-133](../src/applications.jsx#L130-L133): `typeof item === 'string' ? item : item.nombre`, repetido cuatro veces. |
| Historial con línea de tiempo | `Timeline` ([applications.jsx:160-168](../src/applications.jsx#L160-L168)) y el historial del convenio ([process.jsx:274-276](../src/process.jsx#L274-L276)) pintan lo mismo de dos formas distintas. |

**Recomendación.** Crear `shared/api/files.js` con `downloadBlob()`, un `FormModal` (título, `onSubmit`, ocupado, error y botones), un hook `useListParams()` para filtros y página en la URL, y reutilizar `Timeline` en los dos historiales.

#### E-07 · Líneas muy largas y JSX denso — **Media**

**Evidencia.** 70 líneas de JS/JSX pasan de 160 caracteres, y la más larga tiene 238 ([App.jsx:236](../src/App.jsx#L236)). Hay ternarios anidados dentro del JSX, por ejemplo [App.jsx:89-91](../src/App.jsx#L89-L91), [offers.jsx:111-124](../src/offers.jsx#L111-L124) o [App.jsx:41](../src/App.jsx#L41):
```js
if (saved?.demo && !demoEnabled || demoOnly && !saved?.demo) return null;
```

**Por qué es un problema.** Cuesta leer y revisar. Los *diffs* de Git muestran una línea entera modificada cuando solo cambió un atributo. Además, mezclar `&&` y `||` sin paréntesis invita a errores de precedencia.

**Recomendación.** Usar Prettier (`printWidth` de 100 a 120). Extraer los subcomponentes en lugar de anidar ternarios. Activar la regla `no-mixed-operators` de ESLint.

---

### 4.2 Navegación

**Cómo funciona hoy.** Se usa React Router 6 con `<Routes>` declarativas en [App.jsx:88-116](../src/App.jsx#L88-L116), dentro de `BrowserRouter` o `HashRouter` según `VITE_HASH_ROUTER` y `VITE_DEMO_ONLY` ([main.jsx:6-9](../src/main.jsx#L6-L9)). Una ruta "de diseño" pinta `Shell` si hay sesión o redirige a `/ingresar`. Los roles se controlan con ternarios en cada ruta: `/ofertas`, `/postulaciones` y `/perfil` redirigen al administrador, y `/admin/*` redirige al estudiante. El detalle de una oferta, una postulación, una entrevista o un convenio y las notificaciones son rutas compartidas, y cada página decide qué mostrar según `admin`. El menú lateral se arma con dos arreglos ([App.jsx:19-29](../src/App.jsx#L19-L29)). Las rutas existentes son:

```
/ingresar  /registro
/  /ofertas  /ofertas/:id  /postulaciones  /postulaciones/:id  /perfil
/entrevistas  /entrevistas/:id  /convenios  /convenios/:id  /notificaciones
/admin  /admin/ofertas  /admin/ofertas/nueva  /admin/ofertas/:id/editar  /admin/ofertas/:id/candidatos
/admin/postulaciones  /admin/empresas  /admin/reportes
```

#### N-01 · Enlaces de notificación a rutas que no existen — **Alta**

**Evidencia.** El backend guarda en `Notificacion.enlace` rutas del frontend:
- [convenios/services.py:71](../../FisConecta-Backend/convenios/services.py#L71) y [:145](../../FisConecta-Backend/convenios/services.py#L145): `enlace=f"/admin/convenios/{convenio.pk}"`
- [entrevistas/services.py:29](../../FisConecta-Backend/entrevistas/services.py#L29): `enlace=f"/admin/entrevistas/{entrevista.pk}"`

El frontend solo define `/convenios/:id` y `/entrevistas/:id` ([App.jsx:99-102](../src/App.jsx#L99-L102)). Dentro de `/admin` no existen ni `convenios` ni `entrevistas` ([App.jsx:104-113](../src/App.jsx#L104-L113)), así que el botón "Abrir" de la notificación ([dashboard.jsx:187](../src/dashboard.jsx#L187)) lleva a la ruta comodín "Página no encontrada" ([App.jsx:114](../src/App.jsx#L114)).

**Por qué es un problema.** Es un error visible. Afecta justo a las notificaciones de coordinación de "convenio enviado a validación" y de entrevistas.

**Recomendación.** Hay que decidir una sola fuente de las rutas (ver la sección 8). Lo más rápido es añadir en el router `/admin/convenios/:id` y `/admin/entrevistas/:id`, que pinten el detalle existente o redirijan a él. A medio plazo conviene un contrato explícito entre backend y frontend, por ejemplo que el backend envíe `{tipo, id}` y el frontend construya la URL.

#### N-02 · Se pierde el destino al iniciar sesión — **Media**

**Evidencia.**
- [App.jsx:92](../src/App.jsx#L92): `<Route element={shell || <Navigate to="/ingresar" replace />}>` redirige sin guardar la ubicación original (`state.from`).
- [App.jsx:77](../src/App.jsx#L77): después de ingresar siempre se va a `/admin` o a `/`.
- [App.jsx:54](../src/App.jsx#L54): cuando la sesión caduca tampoco se recuerda dónde estaba el usuario.

**Por qué es un problema.** El *deep-linking* solo funciona con la sesión abierta. Como la sesión vive en `sessionStorage` (por pestaña, ver A-04), al pegar un enlace en una pestaña nueva el usuario termina en la página de inicio y no en el enlace.

**Recomendación.** Crear un `RequireAuth` que redirija con `state={{ from: location }}` y que, después de ingresar, navegue a `from` si existe y está permitido para el rol.

#### N-03 · Filtros y paginación en estado local en 7 listados — **Media**

**Evidencia.**

| Pantalla | Estado local |
|---|---|
| Postulaciones | [applications.jsx:11-12](../src/applications.jsx#L11-L12) `useState('')`, `useState(1)` |
| Candidatos | [applications.jsx:44-45](../src/applications.jsx#L44-L45) |
| Entrevistas | [process.jsx:12-13](../src/process.jsx#L12-L13) |
| Convenios | [process.jsx:185-186](../src/process.jsx#L185-L186) |
| Notificaciones | [dashboard.jsx:162-163](../src/dashboard.jsx#L162-L163) |
| Empleabilidad | [dashboard.jsx:80-82](../src/dashboard.jsx#L80-L82) |
| Empresas | [offers.jsx:340-342](../src/offers.jsx#L340-L342) |

En cambio, `Offers` sí guarda los filtros en la URL con `useSearchParams` ([offers.jsx:37-43](../src/offers.jsx#L37-L43)).

**Por qué es un problema.** Si un administrador filtra los candidatos "En revisión", abre uno y pulsa "atrás", vuelve a la lista sin filtro y en la página 1. Al recargar pasa lo mismo, y tampoco se puede compartir un enlace a una vista filtrada.

**Recomendación.** Crear un hook `useListParams(defaults)` encima de `useSearchParams` y aplicarlo a los 7 listados, como ya hace `Offers`.

#### N-04 · Guardas por rol dispersas en ternarios — **Media**

**Evidencia.** [App.jsx:93-104](../src/App.jsx#L93-L104):
```jsx
<Route path="ofertas" element={admin ? <Navigate to="/admin/ofertas" replace /> : <Offers />} />
<Route path="perfil" element={admin ? <Navigate to="/admin" replace /> : <StudentProfile />} />
<Route path="admin" element={admin ? <AdminOutlet /> : <Navigate to="/" replace />}>
```

**Por qué es un problema.** Cada ruta nueva tiene que acordarse de su ternario. No hay un lugar único que diga qué rol ve qué. Funciona porque el backend también protege (con 403 o filtrando por usuario), pero la experiencia de un estudiante que abre una URL de administrador depende de que alguien haya escrito el ternario correcto.

**Recomendación.** Crear `RequireRole role="administrador"` y `RequireRole role="estudiante"` como rutas de diseño que agrupen sus hijas, y definir los menús desde la misma configuración de rutas.

#### N-05 · `HashRouter` en producción por falta de una ruta comodín en Django — **Baja**

**Evidencia.** [Dockerfile:6](../../Dockerfile#L6) compila con `VITE_HASH_ROUTER=true` porque [production_urls.py:31](../../FisConecta-Backend/config/production_urls.py#L31) solo sirve `index.html` en `path("", frontend)`. Una URL como `/ofertas/3` daría 404 en Django. El [README del frontend](../README.md) (línea 14) dice que el servidor "debe reenviar las rutas de la SPA a `index.html`", pero Django no lo hace.

**Por qué es un problema.** Las URLs quedan como `https://…/#/ofertas/3`, que se ven peor, y no se puede usar `ScrollRestoration` del *data router* con *hash* de forma fiable. Además, el comportamiento en local (`BrowserRouter`) es distinto al de producción.

**Recomendación.** Añadir en Django un `re_path` comodín que excluya `api/`, `admin/`, `static/` y `health/` y sirva `index.html`, y usar `BrowserRouter` también en producción. Es un cambio pequeño en el backend (ver la sección 8).

#### N-06 · Scroll y foco al cambiar de pantalla — **Baja**

**Evidencia.** [App.jsx:63](../src/App.jsx#L63): `useEffect(() => { window.scrollTo(0, 0); }, [location.pathname]);`

**Por qué es un problema.** Al pulsar "atrás" la página vuelve arriba en lugar de restaurar la posición. Además, el foco no se mueve al contenido nuevo, así que un lector de pantalla no anuncia el cambio de página.

**Recomendación.** Usar `<ScrollRestoration />` del *data router* y llevar el foco al `<h1>` o a `#contenido` en cada navegación.

#### N-07 · Enlaces "Volver" con destino fijo y título de pestaña estático — **Baja**

**Evidencia.**
- [applications.jsx:109](../src/applications.jsx#L109): el administrador siempre vuelve a "candidatos de la oferta", aunque haya llegado desde `/admin/postulaciones`.
- [App.jsx:132-135](../src/App.jsx#L132-L135) calcula a mano la miga de pan con un `find` sobre el menú invertido.
- `document.title` nunca cambia ([index.html:9](../index.html#L9)).

**Recomendación.** Declarar `handle: { crumb, title }` en cada ruta y derivar de ahí la miga de pan y el título de la pestaña. Para "Volver", usar `navigate(-1)` cuando hay historial interno y el destino fijo como respaldo.

---

### 4.3 Capa de API (`api.js`)

**Cómo funciona hoy.**

- **Cliente HTTP:** `fetch` nativo dentro de `send()` ([api.js:47-74](../src/api.js#L47-L74)). La URL base es `import.meta.env.VITE_API_BASE_URL || '/api/v1'` ([api.js:3](../src/api.js#L3)). En desarrollo, Vite reenvía `/api` a Django.
- **JWT:** la sesión `{access, refresh, user}` se guarda en `sessionStorage` con la clave `fisconecta-session` ([api.js:4-24](../src/api.js#L4-L24)), con una copia en una variable del módulo. `request()` añade `Authorization: Bearer`, y ante un 401 refresca una sola vez y reintenta. Si el refresco falla con 400, 401 o 403, borra la sesión y lanza el evento `fisconecta-session-ended`, que `App` escucha para ir a `/ingresar`. El cierre de sesión envía el *refresh* a `auth/logout/` para incluirlo en la lista negra ([api.js:129-141](../src/api.js#L129-L141)).

```mermaid
sequenceDiagram
  participant P as Pantalla
  participant R as request()
  participant D as Django
  P->>R: request('ofertas/')
  R->>D: GET con access caducado
  D-->>R: 401
  R->>D: POST auth/token/refresh/ (una sola vez aunque haya varios 401)
  D-->>R: {access, refresh} rotado
  R->>D: GET con access nuevo
  D-->>R: 200
  R-->>P: datos
  Note over R,D: Si el refresh responde 400, 401 o 403, se borra la sesión y se lanza 'fisconecta-session-ended'
```

- **Errores:** `ApiError(status, payload)` conserva `status` y `code`, y construye el mensaje con `formatErrors()` ([api.js:26-45](../src/api.js#L26-L45)). Comportamiento por código:

| Código | Qué envía el backend | Qué hace el frontend hoy |
|---|---|---|
| 0 (red) | — | Mensaje fijo: "Comprueba que el backend esté iniciado" ([api.js:60](../src/api.js#L60)). |
| 400 | `{campo: [mensajes]}` (validación de DRF) | Lo aplana a `"fecha limite: …"` en un *banner* al final del formulario. No marca el campo. |
| 401 | `{detail, code: "token_not_valid"}` (simplejwt) | Refresca y reintenta. Si falla, cierra la sesión. Bien resuelto. |
| 403 | `{detail}` | Solo muestra el mensaje. No hay redirección ni pantalla propia. |
| 404 | `{detail}` | Muestra un *banner* de error con "Reintentar" ([ui.jsx:126](../src/ui.jsx#L126)), que no sirve. Solo en un caso se usa como control de flujo ([applications.jsx:209](../src/applications.jsx#L209)). |
| 409 | `{codigo, detalle}` ([config/excepciones.py:14-21](../../FisConecta-Backend/config/excepciones.py#L14-L21)) | Muestra `detalle`. `codigo` se guarda en `error.code`, **pero ningún componente lo usa**. |
| 422 | `{codigo, detalle}`, y `detalle` puede ser una lista o `{mensaje, faltan}` | Lo aplana a una frase. Se pierde la lista `faltan` de `perfil_incompleto`. |
| 5xx o no JSON | HTML | "La API no respondió correctamente. Comprueba la conexión con Django." ([api.js:67-69](../src/api.js#L67-L69)) |

- **Multipart:** si el cuerpo es `FormData`, no se fija `Content-Type`, así que el navegador pone el *boundary* correcto ([api.js:50](../src/api.js#L50), [:57](../src/api.js#L57)). Se usa para el CV ([profile.jsx:62-74](../src/profile.jsx#L62-L74)), los PDF del convenio ([process.jsx:328-332](../src/process.jsx#L328-L332)) y el CSV de egresados ([dashboard.jsx:139-142](../src/dashboard.jsx#L139-L142)).

#### A-01 · `api.js` mezcla cinco responsabilidades y depende del demo — **Alta**

**Evidencia.** En 183 líneas conviven el transporte (`send`), la sesión (`readSession`, `setSession`), la autenticación (`signIn`, `signOut`, `signInDemo`), la paginación (`query`, `rows`, `getAll`), utilidades de URL (`safeUrl`, `privateUploadPath`) y el desvío al demo:
```js
// api.js:99-101
if (original?.demo && !options.public) {
  return demoRequest(path, options, original.user, ApiError);
}
```

**Por qué es un problema.** Es el módulo más crítico (si falla, nadie entra) y el más difícil de probar, porque arrastra el demo y el estado global del módulo. Además, impide sacar el demo del paquete (D-01).

**Recomendación.** Dividirlo en `shared/api/httpClient.js` (transporte y refresco), `shared/api/errors.js`, `shared/api/pagination.js`, `shared/api/files.js` y `features/auth/{session.js, api/authApi.js}`. El demo se inyecta como un "transporte alternativo" cargado con `import()` dinámico, o con MSW (fase 7).

#### A-02 · Los errores se aplanan a texto — **Media**

**Evidencia.** `super(formatErrors(payload) || …)` en [api.js:41](../src/api.js#L41) descarta el `payload`. Las ramas de [api.js:33-36](../src/api.js#L33-L36) convierten `{titulo: ["…"]}` en el texto `"titulo: …"`. `error.code` no se lee en ningún componente: la única comprobación de error es `error.status === 404` en [applications.jsx:209](../src/applications.jsx#L209).

**Por qué es un problema.**
1. En formularios largos (oferta, perfil, convenio) el usuario lee "horas semanales: Máximo 30 horas semanales." al final de la página y tiene que buscar el campo.
2. El backend responde a una postulación incompleta con `{codigo: "perfil_incompleto", detalle: {mensaje, faltan: ["GitHub", …]}}` ([postulaciones/services.py:47-50](../../FisConecta-Backend/postulaciones/services.py#L47-L50)). La UI podría mostrar la lista con un enlace a "Mi perfil", pero solo recibe una frase.
3. No se puede reaccionar a un `codigo` concreto: por ejemplo, `ya_postulaste` debería llevar a "Ver mi postulación".

**Recomendación.** `ApiError` debería exponer `status`, `code`, `detail`, `fieldErrors` (un mapa de campo a mensaje, solo para 400) y `payload`. Hay que añadir una prop `error` a `Field` y un helper `errorFor(name)`. Para 409 y 422, decidir por `code` dónde mostrar el mensaje.

#### A-03 · La sesión tiene dos fuentes de verdad y un evento global — **Media**

**Evidencia.** La sesión vive en la variable del módulo `let session` ([api.js:5](../src/api.js#L5)) y en el estado de React `useState(() => currentSession())` ([App.jsx:39-43](../src/App.jsx#L39-L43)). Se sincronizan a mano después de cada ingreso (`setCurrent(currentSession())`, [App.jsx:70](../src/App.jsx#L70) y [:76](../src/App.jsx#L76)) y con un evento del navegador:
```js
window.dispatchEvent(new Event('fisconecta-session-ended')); // api.js:88
window.addEventListener('fisconecta-session-ended', end);    // App.jsx:55
```
Hay un caso borde: si el demo está desactivado y `sessionStorage` contiene una sesión demo antigua, `App` arranca sin sesión ([App.jsx:41](../src/App.jsx#L41)), pero `api.js` sigue teniendo la sesión demo en memoria.

**Recomendación.** Un `AuthProvider` debe ser el dueño de la sesión. El cliente HTTP recibe `getTokens()`, `setTokens()` y `onSessionExpired()` por inyección, sin eventos globales.

#### A-04 · Tokens en `sessionStorage` — **Media**

**Evidencia.** [api.js:10](../src/api.js#L10) y [:22](../src/api.js#L22): `sessionStorage.setItem(sessionKey, JSON.stringify(value))`, donde `value` incluye el *refresh* de 7 días.

**Por qué es un problema.** Cualquier script que se ejecute en la página puede leer el *refresh token* y usarlo hasta 7 días. Hoy el riesgo es bajo, porque no hay `dangerouslySetInnerHTML` y los enlaces están saneados, pero basta una dependencia comprometida. A favor: `sessionStorage` se borra al cerrar la pestaña y no se comparte entre pestañas, lo que evita carreras con la rotación de tokens.

**Recomendación.** A corto plazo, mantener `sessionStorage` y documentar la decisión. A medio plazo, guardar el *access* solo en memoria y el *refresh* en una cookie `httpOnly; Secure; SameSite=Strict`, lo que requiere cambios en el backend (sección 8). Conviene añadir también una cabecera CSP en Django.

#### A-05 · Sin manejo transversal de 403 y 404 — **Media**

**Evidencia.** `Loaded` ([ui.jsx:125-129](../src/ui.jsx#L125-L129)) trata todos los errores igual: `<ErrorBlock error={state.error} retry={state.reload} />`. Al abrir `/convenios/999` aparece un *banner* "No encontrado." con un botón "Reintentar" que siempre fallará.

**Recomendación.** Usar un componente `QueryState` o `errorElement` de ruta que distinga entre 404 (pantalla "No encontramos este registro" con un enlace al listado), 403 ("No tienes acceso", con enlace al inicio de tu rol) y el resto (*banner* con reintento).

#### A-06 · `getAll` secuencial para contar (sobrecarga) — **Media**

**Evidencia.** `getAll` recorre las páginas una tras otra ([api.js:155-164](../src/api.js#L155-L164)). La pantalla de gestión de ofertas lo usa para contar:
```js
// offers.jsx:48-50
request('panel/indicadores/'), getAll('ofertas/'), getAll('postulaciones/'),
```
Con esos datos calcula el conteo por pestaña ([offers.jsx:101](../src/offers.jsx#L101)) y el número de candidatos por fila ([offers.jsx:116](../src/offers.jsx#L116)). Con 500 postulaciones son 25 peticiones seguidas para la lista y 25 más para las ofertas, cada vez que se abre la pantalla.

**Por qué es un problema.** El coste crece con los datos y descarga información personal de todas las postulaciones solo para contarlas. Además, el backend ya tiene `GET /ofertas/{id}/postulaciones/resumen/` ([postulaciones/urls.py:12](../../FisConecta-Backend/postulaciones/urls.py#L12)), que no se usa.

**Recomendación.** Pedir al backend un campo `num_postulaciones` (anotado con `Count`) en `OfertaListaSerializer` y conteos por estado en `panel/indicadores/`. Mientras tanto, mostrar el conteo solo de la página visible. `getAll` debe quedar únicamente para los catálogos (que no están paginados) y las empresas.

#### A-07 · Rutas de la API como texto dentro de los componentes — **Baja**

**Evidencia.** Hay 21 llamadas a `useLoad` con rutas escritas a mano dentro del JSX. Un ejemplo de la complejidad que esto genera, en [offers.jsx:158](../src/offers.jsx#L158):
```js
request(`ofertas/${offer.id}/${type ? type + '/' : ''}`, { method: type ? 'POST' : 'DELETE' });
```

**Recomendación.** Crear un módulo `api/<feature>Api.js` por funcionalidad con funciones con nombre (`publishOffer(id)`, `deleteDraft(id)`). Así los componentes no conocen ni las rutas ni los métodos HTTP.

#### A-08 · Subidas y descargas: lógica duplicada y diferencias entre desarrollo y producción — **Baja**

**Evidencia.**
- La descarga de blobs está duplicada (E-06).
- Solo el CV se valida en el cliente ([profile.jsx:65](../src/profile.jsx#L65)). Los PDF del convenio no tienen límite de tamaño en el cliente ([process.jsx:347-348](../src/process.jsx#L347-L348)).
- No se muestra el progreso de subida, porque `fetch` no lo ofrece.
- `privateUploadPath` ([api.js:176-183](../src/api.js#L176-L183)) solo reconoce `/api/v1/archivos/…`, ruta que existe únicamente en producción ([production_urls.py:33](../../FisConecta-Backend/config/production_urls.py#L33)). En desarrollo los PDF se abren desde `/media/` sin token ([config/urls.py:45-46](../../FisConecta-Backend/config/urls.py#L45-L46)).

**Por qué es un problema.** La ruta protegida de descarga, la importante, solo se ejerce en producción.

**Recomendación.** Unificar en `shared/api/files.js` y probar las descargas privadas con la imagen de Docker en cada fase que toque archivos. El progreso puede esperar: con 5 MB no es crítico.

#### A-09 · Mensajes técnicos para el usuario final — **Baja**

**Evidencia.** [api.js:60](../src/api.js#L60): "Comprueba que el backend esté iniciado". [api.js:68](../src/api.js#L68): "Comprueba la conexión con Django".

**Recomendación.** Usar mensajes para estudiantes ("No pudimos conectar. Revisa tu conexión e inténtalo de nuevo.") y dejar el detalle técnico para la consola en desarrollo.

---

### 4.4 Datos demo (`demo.js`)

**Cómo funciona hoy.**
1. En la pantalla de ingreso, los botones "Estudiante" y "Administrador" ([App.jsx:238-242](../src/App.jsx#L238-L242)) llaman a `signInDemo(rol)`, que crea la sesión `{demo: true, user}` sin tokens ([api.js:120-127](../src/api.js#L120-L127)).
2. Desde entonces, `request()` envía **todas** las peticiones (salvo las `public`) a `demoRequest()` ([api.js:99-101](../src/api.js#L99-L101)).
3. `demoRequest` ([demo.js:123-375](../src/demo.js#L123-L375)) es un mini-backend: separa la URL en `[resource, id, action, child, operation]`, aplica reglas y guarda todo en `localStorage['fisconecta-demo-v1']` ([demo.js:3](../src/demo.js#L3), [:132](../src/demo.js#L132)).
4. Hay dos interruptores, ambos en tiempo de compilación: `VITE_ENABLE_DEMO` muestra u oculta los botones (activo por defecto, ver Q-04) y `VITE_DEMO_ONLY` compila una demo estática (solo demo, `HashRouter` y sin registro).
5. Dentro del demo, la barra "Ver como estudiante o administrador" cambia de rol ([App.jsx:171-174](../src/App.jsx#L171-L174)).

**Qué pantallas no usan la API.** Ninguna. Todas pasan por `request()`, así que el mock es transparente al nivel del transporte, lo cual es una buena idea en sí. El único contenido fijo en componentes es el texto de la pantalla de ingreso, la plantilla CSV ([dashboard.jsx:150-151](../src/dashboard.jsx#L150-L151)) y el "ejemplo de Figma" del editor de ofertas ([offers.jsx:284-294](../src/offers.jsx#L284-L294)).

**Qué no cubre el demo.** La importación CSV responde con un error a propósito ([demo.js:360](../src/demo.js#L360)), el `.ics` sale vacío ([demo.js:295](../src/demo.js#L295)), `estudiantes/{id}/perfil/` y `auth/registro/` no existen y cualquier ruta desconocida da 404 ([demo.js:374](../src/demo.js#L374)).

#### D-01 · El demo está acoplado y siempre se empaqueta — **Alta**

**Evidencia.** `import { demoRequest } from './demo.js';` es una importación estática en [api.js:1](../src/api.js#L1). El `dist/` actual contiene las cadenas `fisconecta-demo-v1`, `Valentina` y `Andina Soft`. `VITE_ENABLE_DEMO=false` solo oculta los botones ([App.jsx:238](../src/App.jsx#L238)), pero no saca el código: el Dockerfile ([:6](../../Dockerfile#L6)) compila con ese valor y el demo sigue dentro.

**Por qué es un problema.** Son unos 22 kB de código fuente en el paquete de producción que ningún usuario real usa. Además, cualquier cambio en `request()` tiene que considerar el modo demo.

**Recomendación.** Primero, cargar el demo con `import()` dinámico detrás de una constante de compilación (`if (import.meta.env.VITE_ENABLE_DEMO === 'true')`), para que Vite lo elimine cuando sea falsa. Después, según la decisión de la sección 8, eliminarlo o migrarlo a MSW.

#### D-02 · El demo reimplementa reglas del backend y ya diverge — **Alta**

**Evidencia.**

| Regla | Demo | Backend (fuente de verdad) | ¿Coinciden? |
|---|---|---|---|
| "Cierra pronto" | `cierra_pronto: days <= 5` ([demo.js:62](../src/demo.js#L62)) | `0 <= self.dias_restantes <= 7` ([ofertas/models.py:79](../../FisConecta-Backend/ofertas/models.py#L79)) | **No** |
| Checklist del convenio | 2 reglas: cinco documentos y documentos aprobados ([demo.js:306-309](../src/demo.js#L306-L309)) | 8 reglas: jornada (6 h y 30 h), subvención mínima según la RMV, 360 h, fechas, seguro, tutores, documentos e inicio ([convenios/validadores.py:38-94](../../FisConecta-Backend/convenios/validadores.py#L38-L94)) | **No**: en el demo nunca se ven la RMV, las 360 h ni la jornada |
| Horas diarias del convenio | `horas_semanales / 5` ([demo.js:277](../src/demo.js#L277)) | Es un campo propio, validado a 6 h como máximo | No |
| Publicar una oferta | Funciones, requisitos y fecha futura ([demo.js:208-210](../src/demo.js#L208-L210)) | Además: ≤30 h si es preprofesional y empresa activa ([ofertas/models.py:87-101](../../FisConecta-Backend/ofertas/models.py#L87-L101)) | Parcial |
| Etiqueta del estado `activa` | `labels.activa = 'Publicada'` | `"Activa"` ([ofertas/models.py:23](../../FisConecta-Backend/ofertas/models.py#L23)) | No |
| Completitud del perfil | Pesos 20/15/20/15/10/20 ([demo.js:67-81](../src/demo.js#L67-L81)) | Los mismos pesos ([perfiles/models.py:68-85](../../FisConecta-Backend/perfiles/models.py#L68-L85)) | Sí, pero duplicado |
| Requisitos para postular | Datos académicos, tecnologías y GitHub ([demo.js:180](../src/demo.js#L180)) | `OBLIGATORIAS_PARA_POSTULAR` ([perfiles/models.py:97](../../FisConecta-Backend/perfiles/models.py#L97)) | Sí, pero duplicado |
| Entrevistas abiertas | Lista escrita a mano ([demo.js:293](../src/demo.js#L293)) | `Entrevista.ABIERTAS` ([entrevistas/models.py:33](../../FisConecta-Backend/entrevistas/models.py#L33)) | Sí, pero duplicado |

**Por qué es un problema.** En una exposición, el demo enseña reglas que no son las del sistema real: por ejemplo, un convenio se aprueba sin cumplir la subvención mínima. Cada cambio de regla en Django exige acordarse de cambiar `demo.js`, y nada avisa si no se hace.

**Recomendación.** Ver la decisión 2 de la sección 8. El backend ya tiene comandos que cargan datos de demostración en la base real (`preparar_cuentas_prueba` y `cargar_portal_demo`, en [start-render.sh:8-9](../../FisConecta-Backend/start-render.sh#L8-L9)). Con ellos, una demo contra el backend real muestra las reglas verdaderas sin mantener un segundo backend en JavaScript.

#### D-03 · La UI real conoce detalles del demo — **Media**

**Evidencia.**
- [profile.jsx:144-145](../src/profile.jsx#L144-L145): `(cv || profile.cv_demo) && …`, un campo que solo existe en el demo.
- [offers.jsx:298](../src/offers.jsx#L298): `{demo && !offer && <Button … onClick={fillExample}>Cargar ejemplo de Figma</Button>}`.
- [dashboard.jsx:94](../src/dashboard.jsx#L94): `action={!demo && <Button …>Importar CSV</Button>}`.
- [App.jsx:171-174](../src/App.jsx#L171-L174): la barra del demo dentro del `Shell`.

**Recomendación.** Reunir todo lo específico del demo en `mocks/` o `features/auth/demo/` y exponerlo con un único `isDemo` desde el `AuthProvider`. Hay que eliminar `cv_demo`: el demo debería devolver `cv_url` como la API real.

#### D-04 · El almacén del demo no tiene reinicio ni migración — **Baja**

**Evidencia.** La clave es fija (`fisconecta-demo-v1`, [demo.js:3](../src/demo.js#L3)) y `load()` devuelve lo guardado aunque `seed()` haya cambiado ([demo.js:47-53](../src/demo.js#L47-L53)). El [README](../README.md) (línea 26) recomienda "publica una oferta nueva con un título diferente" para repetir la exposición.

**Recomendación.** Si el demo se conserva, añadir un botón "Reiniciar demostración" y cambiar la versión de la clave cuando cambie la semilla.

---

### 4.5 `domain.js` y reglas de negocio

**Qué contiene** ([domain.js](../src/domain.js)):
- Líneas 1-13: `labels`, 47 etiquetas de estados, tipos y modalidades.
- Líneas 15-25: `modalities`, `offerTypes`, `applicationStates`, `openStates` y `documentTypes`.
- Líneas 27-56: utilidades (`option`, `dataOptions`, `fullName`, `companyName`, `initials`, `numberOrNull`, `dateOffset`, `formatDate`, `currency` y `limaIso`).

**Comparación con el backend.** Esta tabla incluye también las reglas que están copiadas en otros archivos.

| Regla o constante | Frontend | Backend | ¿Coincide? |
|---|---|---|---|
| Estados de la postulación | [domain.js:17](../src/domain.js#L17) más `'retirada'` añadida a mano ([applications.jsx:21](../src/applications.jsx#L21), [:58](../src/applications.jsx#L58)) | [postulaciones/models.py:8-14](../../FisConecta-Backend/postulaciones/models.py#L8-L14) | Sí (copia) |
| Estados abiertos de la postulación | `openStates = applicationStates.slice(0, 3)` ([domain.js:18](../src/domain.js#L18)) | `ABIERTOS` ([postulaciones/models.py:19](../../FisConecta-Backend/postulaciones/models.py#L19)) | Sí (copia frágil: depende del orden del arreglo) |
| Retroceder exige comentario | `isBackward` ([applications.jsx:175](../src/applications.jsx#L175)) | `ORDEN` ([postulaciones/models.py:17](../../FisConecta-Backend/postulaciones/models.py#L17)) y [services.py:92-96](../../FisConecta-Backend/postulaciones/services.py#L92-L96) | Sí (copia) |
| Estados abiertos de la entrevista | [process.jsx:8](../src/process.jsx#L8) | [entrevistas/models.py:33](../../FisConecta-Backend/entrevistas/models.py#L33) | Sí (copia) |
| Estados del convenio | [process.jsx:181](../src/process.jsx#L181) | [convenios/models.py:36-42](../../FisConecta-Backend/convenios/models.py#L36-L42) | Sí (copia) |
| Convenio editable | `['borrador', 'observado']` ([process.jsx:227](../src/process.jsx#L227)) | `EDITABLES` ([convenios/models.py:45](../../FisConecta-Backend/convenios/models.py#L45)) | Sí (copia) |
| Campos del convenio que edita el estudiante | `studentFields` ([process.jsx:300-303](../src/process.jsx#L300-L303)) | `CAMPOS_ESTUDIANTE` ([convenios/serializers.py:105-106](../../FisConecta-Backend/convenios/serializers.py#L105-L106)) | Sí (copia) |
| Campos editables de una oferta publicada | `activeFields` ([offers.jsx:234](../src/offers.jsx#L234)) | `CAMPOS_EDITABLES_SI_ACTIVA` ([ofertas/models.py:37](../../FisConecta-Backend/ofertas/models.py#L37)) | Sí (copia) |
| Jornada máxima de 30 h semanales | `max={30}` en [offers.jsx:314](../src/offers.jsx#L314), [applications.jsx:271](../src/applications.jsx#L271) y [profile.jsx:122](../src/profile.jsx#L122) | `JORNADA_MAX_SEMANAL = 30` ([settings.py:124](../../FisConecta-Backend/config/settings.py#L124)) | Sí (número mágico ×3) |
| Jornada máxima de 6 h diarias | No está | `JORNADA_MAX_DIARIA = 6` ([settings.py:123](../../FisConecta-Backend/config/settings.py#L123)) | ✓ Solo en el backend |
| RMV de S/ 1230 y subvención mínima | No está | `RMV_VIGENTE = 1230` ([settings.py:121](../../FisConecta-Backend/config/settings.py#L121)) y [validadores.py:14-18](../../FisConecta-Backend/convenios/validadores.py#L14-L18) | ✓ Solo en el backend |
| 360 horas mínimas | No está | `HORAS_MINIMAS_PRACTICA = 360` ([settings.py:122](../../FisConecta-Backend/config/settings.py#L122)) | ✓ Solo en el backend |
| Ley 28518 | No se menciona | [validadores.py:1](../../FisConecta-Backend/convenios/validadores.py#L1) | ✓ Solo en el backend |
| CV en PDF de hasta 5 MB | [profile.jsx:65](../src/profile.jsx#L65) | [perfiles/serializers.py:11](../../FisConecta-Backend/perfiles/serializers.py#L11), [:88-91](../../FisConecta-Backend/perfiles/serializers.py#L88-L91) | Sí (copia) |
| Máximo 3 áreas de interés | `maximum={3}` ([profile.jsx:104](../src/profile.jsx#L104)) | `MAX_AREAS = 3` ([perfiles/serializers.py:10](../../FisConecta-Backend/perfiles/serializers.py#L10)) | Sí (copia) |
| Al menos 3 tecnologías | Texto en [profile.jsx:105](../src/profile.jsx#L105) | [perfiles/models.py:81](../../FisConecta-Backend/perfiles/models.py#L81) | Sí (texto) |
| Dominio `@uncp.edu.pe` | [App.jsx:194](../src/App.jsx#L194) | `DOMINIO_INSTITUCIONAL` ([cuentas/serializers.py:11](../../FisConecta-Backend/cuentas/serializers.py#L11)) | Sí (copia) |
| Tamaño de página 20 | [ui.jsx:175-176](../src/ui.jsx#L175-L176) | `PAGE_SIZE: 20` ([settings.py:105](../../FisConecta-Backend/config/settings.py#L105)) | Sí (número mágico) |
| Etiqueta de `activa` | `'Publicada'` ([domain.js:4](../src/domain.js#L4)) | `"Activa"` | **No** |
| Tipos de documento | `'Convenio firmado'`, `'Ficha RUC'` ([domain.js:19-25](../src/domain.js#L19-L25)) | `"Convenio firmado por el estudiante y la empresa"`, `"Ficha RUC de la empresa"` ([convenios/models.py:106-110](../../FisConecta-Backend/convenios/models.py#L106-L110)) | **No** |
| `pendiente` | `'Pendiente'` | `"Pendiente de respuesta"` (propuesta) y `"Pendiente de revisión"` (documento) | **No** |

**Conclusión.** Las reglas legales (Ley 28518, RMV, 360 h, 6 h) **no** están duplicadas en el código real. El frontend pinta el checklist que calcula el backend, que es lo correcto. Lo que sí se duplica son las listas de estados, los campos editables, los límites de los formularios y las etiquetas. El demo duplica bastante más (D-02).

#### R-01 · Etiquetas duplicadas y distintas a las del backend — **Media**

**Evidencia.** El backend ya envía `estado_nombre`, `tipo_nombre` y `modalidad_nombre` en casi todos los serializadores (`ofertas`, `postulaciones`, `entrevistas` y `convenios`). Pero `Badge` usa `labels[state]` ([ui.jsx:139](../src/ui.jsx#L139)) y el listado de postulaciones pinta `<Badge state={item.estado} />` ([applications.jsx:30](../src/applications.jsx#L30)) aunque `item.estado_nombre` existe.

**Por qué es un problema.** La misma oferta aparece como "Publicada" en una pantalla del frontend y como "Activa" en el *admin* de Django, en los correos y en el panel (`postulaciones_por_estado[].nombre`).

**Recomendación.** Crear `StatusBadge({ value, label })`, donde `label` sale del campo `*_nombre` del backend y el componente solo decide el color. `labels` queda únicamente para las opciones de filtros, hasta que exista un endpoint de opciones (R-02).

#### R-02 · Listas de estados y campos copiadas del backend — **Media**

**Evidencia.** Las filas "Sí (copia)" de la tabla anterior.

**Por qué es un problema.** Si se añade un estado nuevo en Django (por ejemplo `en_pausa`), los filtros, colores y botones del frontend no lo conocerán y nadie lo detectará.

**Recomendación.** A corto plazo, centralizar cada lista en `features/<dominio>/constants.js` con un comentario que diga de qué constante del backend es espejo, y añadir un test que compare con el esquema OpenAPI (`/api/schema/`), que ya publica los `enum`. A medio plazo, que el backend exponga las opciones (un endpoint de opciones o los `enum` del esquema) y que el frontend las consuma (decisión en la sección 8).

#### R-03 · Límites de validación copiados (30 h, 5 MB, 3 áreas) — **Baja**

**Evidencia.** La tabla anterior.

**Por qué es un problema.** Como validación previa para mejorar la experiencia es aceptable (evita subir 20 MB para recibir un error), pero son números mágicos repartidos por los componentes.

**Recomendación.** Ponerlos en un único `shared/config/limits.js` con un comentario que apunte a `settings.py`. Si el backend expone su configuración, leerla de ahí.

#### R-04 · Formateo mezclado con dominio — **Baja**

**Evidencia.** `formatDate`, `currency`, `limaIso` y `dateOffset` ([domain.js:34-56](../src/domain.js#L34-L56)) son utilidades genéricas, no reglas de negocio.

**Recomendación.** Moverlas a `shared/lib/format.js` y `shared/lib/dates.js`, con tests (son funciones puras y fáciles de probar).

---

### 4.6 Estado

**Cómo funciona hoy.**
- **Estado local:** `useState` en cada pantalla y formulario.
- **Datos del servidor:** `useLoad(key, load)` ([ui.jsx:11-31](../src/ui.jsx#L11-L31)) vuelve a cargar cuando cambia `key`, conserva los datos anteriores si la clave no cambia y expone `reload()`.
- **Mutaciones:** `useAction()` ([ui.jsx:33-53](../src/ui.jsx#L33-L53)) gestiona `busy`, `error` y el candado contra doble envío.
- **"Global":** sesión, tema y avisos en `App`, repartidos por el contexto del `<Outlet>` (E-04).
- No se usan `useMemo`, `useCallback`, `memo`, `createContext` ni `useContext` en ningún archivo.

#### S-01 · Sin caché compartida de datos del servidor — **Media**

**Evidencia.**

| Dato | Se pide en |
|---|---|
| `catalogos/areas/` | [offers.jsx:45](../src/offers.jsx#L45), [offers.jsx:240](../src/offers.jsx#L240), [profile.jsx:10](../src/profile.jsx#L10) |
| `estudiantes/me/perfil/` | [dashboard.jsx:13](../src/dashboard.jsx#L13) (solo para el porcentaje), [profile.jsx:10](../src/profile.jsx#L10) |
| `panel/indicadores/` | [dashboard.jsx:49](../src/dashboard.jsx#L49), [offers.jsx:49](../src/offers.jsx#L49) |
| `notificaciones/no-leidas/` | [App.jsx:130](../src/App.jsx#L130), en **cada cambio de ruta** (`useLoad(location.pathname, …)`) |

Al ir de Ofertas a Detalle y volver, se pide todo de nuevo y aparece el *spinner*.

**Recomendación.** TanStack Query, con claves como `['ofertas', filtros]`, `['oferta', id]`, `['catalogos', 'areas']` (`staleTime` largo) y `['notificaciones', 'no-leidas']` (`refetchInterval` de unos 60 s y al volver a la pestaña, en lugar de en cada navegación).

#### S-02 · Invalidación manual y datos que quedan obsoletos — **Media**

**Evidencia.**
- La clave de las métricas de gestión de ofertas nunca cambia: `useLoad('metricas-ofertas', …)` ([offers.jsx:46](../src/offers.jsx#L46)). Después de publicar o cerrar una oferta, los conteos de las pestañas siguen siendo los anteriores hasta que se vuelve a montar la pantalla.
- La campana se actualiza pasando `refreshNotifications` por el contexto ([App.jsx:175](../src/App.jsx#L175), [dashboard.jsx:172](../src/dashboard.jsx#L172)). Si una acción en otra pantalla genera una notificación, el contador no se entera.
- Cada mutación termina en `reload()` dentro de la propia pantalla (unas 15 llamadas).

**Recomendación.** Usar `useMutation` con `onSuccess: () => queryClient.invalidateQueries({ queryKey: ['ofertas'] })`.

#### S-03 · Re-renderizados innecesarios — **Baja**

**Evidencia.**
- [App.jsx:67](../src/App.jsx#L67) (`const theme = { dark, toggleTheme: … }`) y [App.jsx:85-86](../src/App.jsx#L85-L86) (`notify={(text) => setNotice({ text })}`) crean objetos y funciones nuevos en cada render. Como `notice` vive en `App`, cada aviso vuelve a pintar el árbol completo, incluida la página actual.
- Los formularios grandes guardan todo en un solo objeto (`ProfileForm` en [profile.jsx:33-40](../src/profile.jsx#L33-L40), `OfferForm` en [offers.jsx:255-259](../src/offers.jsx#L255-L259)), así que cada tecla vuelve a pintar el formulario entero y, en el editor, también la vista previa `OfferCard`.

**Por qué es un problema.** No se midió el impacto y hoy probablemente no se nota. Es un riesgo cuando crezcan las pantallas.

**Recomendación.** Los proveedores separados (E-04) resuelven lo primero. Para lo segundo, `react-hook-form` (inputs no controlados) si se adopta, o al menos separar las secciones en componentes con `memo`.

#### S-04 · Estados de carga y error: uniformes pero básicos — **Baja**

**Evidencia.** `Loaded` ([ui.jsx:125-129](../src/ui.jsx#L125-L129)) es uniforme y está bien, pero trata `data == null` como "cargando", siempre muestra un *spinner* centrado y no distingue entre 404 y 403 (A-05). `useAction` se traga la excepción y devuelve `undefined` ([ui.jsx:44-46](../src/ui.jsx#L44-L46)), de modo que quien lo llama no sabe si la acción tuvo éxito. Además, se usa un 404 como control de flujo para saber si existe una propuesta ([applications.jsx:207-210](../src/applications.jsx#L207-L210)).

**Recomendación.** Usar `QueryState` con *skeletons* por pantalla y `useMutation`, que devuelve `isSuccess` y `mutateAsync`.

---

### 4.7 UI y estilos

**Componentes de `ui.jsx` y su reutilización.**

| Componente | ¿Reutilizable? | Observación |
|---|---|---|
| `Brand`, `PageHeader`, `BackLink`, `Banner`, `Loading`, `Empty`, `Metric` | ✓ | Son presentacionales y no tienen dependencias. Se mueven tal cual a `shared/ui`. |
| `Button`, `LinkButton` | ✓ | Tienen variantes, estado ocupado, ícono y `type="button"` por defecto. Muy bien. |
| `ErrorBlock` | ✓ | Usa `role="alert"` mediante `Banner`. Falta distinguir los tipos de error (A-05). |
| `Field` | ✓ con mejoras | La etiqueta envuelve el input (accesible) y marca los obligatorios. Le falta una prop `error` y no vincula el `hint` con `aria-describedby` (U-09). |
| `SelectChips` | ✓ | Usa `fieldset` y `legend` y limita el máximo. |
| `Modal` | ✓ | Usa `<dialog>` nativo y gestiona Esc con `onCancel`. Podría usar `aria-labelledby` en vez de `aria-label`. |
| `Pagination` | ✓ con mejoras | El tamaño de página de 20 está fijo ([ui.jsx:175-176](../src/ui.jsx#L175-L176)). |
| `Badge` | Parcial | Mezcla presentación (color) con dominio (`labels`). Ver R-01. |
| `Loaded` | Parcial | Es un patrón *render prop*. Se reemplaza por `QueryState`. |
| `AttachmentLink` | ✗ | Hace HTTP. Va a `shared/files/`. |
| `confirmAction` | Parcial | Envuelve `window.confirm`, que es accesible pero no sigue el diseño. Se puede cambiar más adelante por un `ConfirmDialog`. |
| `useWorkspace`, `useLoad`, `useAction`, `updateField` | — | No son UI: son hooks y utilidades de formulario. |

**Organización de `styles.css`.**
- Líneas 1-3: directivas de Tailwind.
- Líneas 5-60: tokens de color claro y oscuro.
- Líneas 62-75: base.
- Líneas 77-102: primitivas (botones y *badges*).
- Líneas 104-152: diseño general (barra lateral, barra superior y contenido).
- Líneas 154-260: estilos de pantallas (métricas, ofertas, detalle y tablas).
- Líneas 262-306: formularios, checklist, línea de tiempo y notificaciones.
- Líneas 308-326: retroalimentación (carga, vacío, *banner*, aviso y modal).
- Líneas 328-350: pantalla de ingreso.
- Líneas 352-418: cuatro *media queries*.
- Líneas 420-422: `prefers-reduced-motion`.

**Accesibilidad básica: lo que ya está bien.**
- `lang="es-PE"` ([index.html:2](../index.html#L2)) y enlace para saltar al contenido ([App.jsx:139-142](../src/App.jsx#L139-L142)).
- Etiquetas en todos los campos, mediante `<label>` o `aria-label` en los buscadores, y `aria-label` en todos los botones que solo tienen ícono ([App.jsx:33](../src/App.jsx#L33), [:143](../src/App.jsx#L143), [:158](../src/App.jsx#L158), [:164](../src/App.jsx#L164), [:180](../src/App.jsx#L180); [offers.jsx:104](../src/offers.jsx#L104), [:119](../src/offers.jsx#L119)).
- Foco visible ([styles.css:66](../src/styles.css#L66)), `role="status"` en los avisos y la carga, `role="alert"` en los errores y `<progress>` con `aria-label`.
- Encabezado de tabla para lectores de pantalla ([applications.jsx:27](../src/applications.jsx#L27)) y movimiento reducido ([styles.css:420-422](../src/styles.css#L420-L422)).
- No hay `<img>`, así que no hay `alt` que falte: todos los gráficos son íconos SVG.

#### U-01 · Un único CSS global de 422 líneas — **Media**

**Evidencia.** Todas las clases son globales (`.surface`, `.field`, `.tab`…). Las *media queries* están al final del archivo ([styles.css:352-418](../src/styles.css#L352-L418)), lejos del componente al que afectan. Por ejemplo, la tabla responsive de postulaciones se define en [styles.css:403-413](../src/styles.css#L403-L413).

**Por qué es un problema.** Al cambiar `.mini-row` puede romperse el panel, el detalle de la postulación y los documentos del convenio, y nada lo indica. Además, hay que saltar entre el JSX y el final del CSS.

**Recomendación.** Dividirlo en `styles/tokens.css`, `base.css` y `layout.css`, y llevar los estilos de cada componente o pantalla a su carpeta, con CSS Modules (Vite los soporta sin dependencias) o como archivos `.css` junto al componente. Las *media queries* deben ir junto a la regla que modifican.

#### U-02 · Tokens incompletos (espaciado, tipografía, radios) — **Media**

**Evidencia.**
- Los colores tienen tokens ([styles.css:5-60](../src/styles.css#L5-L60)), pero quedan 43 colores hexadecimales escritos a mano fuera de `:root`. Por ejemplo, `.nav-link.nav-active { background: #275bb7 }` ([styles.css:115](../src/styles.css#L115)) repite `--primary`, y el verde de la barra de progreso `#24858b` ([:288-289](../src/styles.css#L288-L289)) no es ningún token.
- Hay **39 valores distintos de `font-size`** y **12 de `border-radius`**.
- No hay escala de espaciado: se usan 7px, 9px, 11px, 13px, 15px, 17px…

**Por qué es un problema.** Es imposible garantizar que la UI siga al Figma, y cambiar un radio o un tamaño de letra global exige buscar a mano.

**Recomendación.** Extraer las escalas del Figma (si me pasas el enlace puedo leer sus variables) y definir `--space-1…8`, `--radius-sm/md/lg`, `--text-xs…3xl` y `--font-sans/display`. Después, sustituir los valores sueltos.

#### U-03 · Tailwind a medias y tipografía del diseño sin cargar — **Media**

**Evidencia.**
- Tailwind está configurado ([tailwind.config.js](../tailwind.config.js)) y genera su CSS base, pero en el JSX se usan solo 15 utilidades (`flex`, `flex-wrap`, `gap-2`, `items-center`, `text-sm`…) unas 52 veces. El resto son clases propias.
- `tailwind.config.js:5` declara `DM Sans` y `Manrope`, pero ninguna regla usa `font-display`, no hay `@font-face` ni `<link>` a las fuentes, y `:root` pone `"Segoe UI"` primero ([styles.css:31](../src/styles.css#L31)).

**Por qué es un problema.** Hay dos sistemas de estilos que no se hablan. En Linux, Android y macOS, Segoe UI y DM Sans no están instaladas, así que se usa la fuente del sistema y no la del prototipo.

**Recomendación.** Decidir (sección 8). Mi recomendación por defecto es conservar el CSS propio con tokens y CSS Modules y, o bien quitar Tailwind, o bien usarlo de verdad como sistema principal. Sea cual sea la decisión, hay que cargar las fuentes del Figma (alojadas en el propio proyecto) y poner la fuente del diseño primero en la pila.

#### U-04 · Identidad visual inconsistente — **Baja**

**Evidencia.** `theme-color="#f5f7f4"` ([index.html:6](../index.html#L6)) y el favicon `#184a38`/`#ddf497` ([public/favicon.svg:2-3](../public/favicon.svg#L2-L3)) son de una paleta verde. La interfaz es azul (`--primary: #275bb7`, `--canvas: #f1f5fa`).

**Recomendación.** Alinear ambos con los tokens actuales o con los del Figma.

#### U-05 · Responsive: la lista de convenios no se adapta al móvil — **Media**

**Evidencia.**
- Los puntos de corte son de escritorio hacia abajo: 1100, 920, 760 y 520 px ([styles.css:352-418](../src/styles.css#L352-L418)).
- En las pantallas móviles del estudiante del prototipo:
  - Ofertas pasa a una columna a 520 px.
  - El detalle pasa a una columna a 920 px.
  - El formulario del perfil pasa a una columna a 520 px.
  - Las postulaciones se convierten en tarjetas a 520 px ([styles.css:403-413](../src/styles.css#L403-L413)).
  - Las entrevistas ya son tarjetas.
  - **La lista de convenios sigue siendo una tabla** ([process.jsx:195-202](../src/process.jsx#L195-L202)), con desplazamiento horizontal.
- Las tablas del administrador también se desplazan en horizontal, lo cual es aceptable porque el prototipo móvil es solo para el estudiante.

**Recomendación.** Cuando se cree el componente de listado compartido (fase 5), darle una vista de tarjetas para móvil y aplicarla a los convenios.

#### U-06 · Destello del tema claro al cargar en modo oscuro — **Baja**

**Evidencia.** El tema se aplica en un `useEffect` ([App.jsx:49-52](../src/App.jsx#L49-L52)), después del primer pintado.

**Recomendación.** Añadir un script de dos líneas en `index.html` que lea `localStorage['fisconecta-theme']` y fije `data-theme` antes de que React monte.

#### U-07 · Contraste insuficiente de `--dim` sobre `--canvas` — **Baja**

**Evidencia.** Calculado con la fórmula de WCAG, `#63768f` sobre `#f1f5fa` da **4,25:1**, por debajo del 4,5:1 que pide el nivel AA. Afecta al pie de página (12 px, [styles.css:137](../src/styles.css#L137)) y a la fecha de las notificaciones ([styles.css:306](../src/styles.css#L306)). El resto de pares revisados (texto atenuado, *badges*, botones, barra lateral y modo oscuro) están entre 4,65:1 y 11,6:1.

**Recomendación.** Oscurecer `--dim` a un valor como `#596b83`, que supera 4,5:1 sobre el fondo.

#### U-08 · Íconos decorativos sin `aria-hidden` — **Baja**

**Evidencia.** `Button` y `Banner` ponen `aria-hidden="true"` ([ui.jsx:64](../src/ui.jsx#L64), [:109](../src/ui.jsx#L109)), pero `Metric` ([ui.jsx:144](../src/ui.jsx#L144)), los íconos del menú ([App.jsx:149](../src/App.jsx#L149)) y la mayoría de los íconos de las pantallas no lo hacen. lucide-react 0.468 no lo añade por defecto.

**Recomendación.** Envolver los íconos en un componente `Icon` que ponga `aria-hidden` por defecto, o actualizar lucide a una versión que lo haga.

#### U-09 · `Field` sin error por campo ni `aria-describedby` — **Baja**

**Evidencia.** [ui.jsx:151-159](../src/ui.jsx#L151-L159): el `hint` es un `<small>` sin `id` y no existe la prop `error`.

**Recomendación.** Usar `useId()` para enlazar el `hint` y el error con `aria-describedby`, y añadir `aria-invalid` cuando haya error. Va de la mano con A-02.

---

### 4.8 Calidad y seguridad

**Seguridad: lo que está bien.**
- Hay **0** `console.log`, **0** `dangerouslySetInnerHTML` y **0** secretos en el código. Solo existe `.env.example`, con comentarios, y `.gitignore` excluye los `.env` ([.gitignore:3-5](../.gitignore#L3-L5)).
- Las URL externas pasan por `safeUrl()`, que solo admite `http` y `https`, así que se bloquean los enlaces `javascript:` ([api.js:166-174](../src/api.js#L166-L174)).
- Los 5 `target="_blank"` llevan `rel="noreferrer"`.
- Los enlaces de notificación solo se siguen si son rutas internas: `/^(\/)(?!\/)/` ([dashboard.jsx:187](../src/dashboard.jsx#L187)).
- Los archivos privados se descargan con la cabecera `Authorization` como blob, y no con un enlace directo ([ui.jsx:78-89](../src/ui.jsx#L78-L89)).
- Por mejorar: los tokens están en `sessionStorage` (A-04) y no hay cabecera CSP.

#### Q-01 · Sin tests, sin linter, sin formateador y sin CI del frontend — **Alta**

**Evidencia.** Solo hay tres scripts ([package.json:6-10](../package.json#L6-L10)). No hay dependencias de ESLint, Prettier, Vitest ni Testing Library ([package.json:17-22](../package.json#L17-L22)). El workflow solo trabaja en `FisConecta-Backend` ([test.yml:10-12](../../.github/workflows/test.yml#L10-L12)). En contraste, el backend tiene 61 tests.

**Por qué es un problema.** La refactorización propuesta mueve casi todo el código. Sin tests, cada fase se verifica solo a mano. Sin lint, los errores de hooks (dependencias de `useEffect`) y las importaciones rotas tras mover archivos se descubren en el navegador.

**Recomendación.** Es la fase 1 del plan. Primero tests "de caracterización" que fijen el comportamiento actual de `api.js` y `domain.js`, y después de los componentes base.

#### Q-02 · Sin React Fast Refresh ni `StrictMode` — **Media**

**Evidencia.** No está `@vitejs/plugin-react` ([package.json:17-22](../package.json#L17-L22)) y el JSX lo transforma esbuild ([vite.config.js:9](../vite.config.js#L9)). `createRoot(…).render(<Router><App /></Router>)` no usa `<StrictMode>` ([main.jsx:9](../src/main.jsx#L9)).

**Por qué es un problema.** Cada cambio recarga la página completa y se pierde lo escrito en un formulario o el modal abierto, lo que hace lento el trabajo. Sin `StrictMode` no aparecen los avisos de efectos mal limpiados.

**Recomendación.** Añadir `@vitejs/plugin-react` y `<StrictMode>` en la fase 1 y verificar que `Modal` (con `showModal` y `close` en el efecto) se comporta bien con el doble montaje.

#### Q-03 · Variables de entorno dispersas y una sin documentar — **Baja**

**Evidencia.** `import.meta.env` se lee en [api.js:3](../src/api.js#L3), [App.jsx:16-17](../src/App.jsx#L16-L17) y [main.jsx:6](../src/main.jsx#L6). `VITE_HASH_ROUTER` no está en [.env.example](../.env.example).

**Recomendación.** Crear `shared/config/env.js` como único lector, con valores por defecto explícitos, y documentar todas las variables.

#### Q-04 · El demo está activado por defecto si no se configura — **Media**

**Evidencia.** [App.jsx:17](../src/App.jsx#L17): `const demoEnabled = demoOnly || import.meta.env.VITE_ENABLE_DEMO !== 'false';`

**Por qué es un problema.** Cualquier compilación que olvide la variable (otro servidor u otra persona del equipo) publica los botones de demostración. El Dockerfile sí la fija ([Dockerfile:6](../../Dockerfile#L6)).

**Recomendación.** Invertir el valor por defecto (`=== 'true'`) y activarlo solo en `.env.development` o en la compilación de demostración.

#### Q-05 · `key={index}` en listas — **Baja**

**Evidencia.** [applications.jsx:162](../src/applications.jsx#L162), [offers.jsx:190](../src/offers.jsx#L190), [process.jsx:253](../src/process.jsx#L253) y [process.jsx:275](../src/process.jsx#L275).

**Por qué es un problema.** Son listas que no se reordenan, así que hoy no causa errores. Se menciona para que el linter no lo marque como algo nuevo.

**Recomendación.** Usar `creado_en` u otro identificador estable cuando exista.

---

## 5. Cobertura de endpoints

**Leyenda.**
- **Usado:** la pantalla lo consume.
- **Usado ⚠️:** lo consume, con una observación.
- **Faltante:** existe en el backend, la pantalla lo necesita y no lo usa.
- **No necesario:** existe en el backend, pero no hace falta en esa pantalla.
- La columna **Demo** indica si `demo.js` lo simula.

Todas las rutas llevan el prefijo `/api/v1/`. Los endpoints salen de los `urls.py` y de las acciones `@action` de los *viewsets* del backend.

### 5.1 Autenticación y diseño general

| Pantalla | Endpoint | Estado | Dónde | Demo |
|---|---|---|---|---|
| Ingreso | `POST auth/token/` | Usado | [api.js:114](../src/api.js#L114) | No (usa `signInDemo`) |
| Ingreso | `GET auth/me/` | Usado | [api.js:115](../src/api.js#L115) | Sí |
| Registro | `POST auth/registro/` | Usado | [App.jsx:195](../src/App.jsx#L195) | No |
| (transversal) | `POST auth/token/refresh/` | Usado | [api.js:79](../src/api.js#L79) | — |
| Cerrar sesión | `POST auth/logout/` | Usado | [api.js:134](../src/api.js#L134) | — |
| Mi cuenta | `PATCH auth/me/` (teléfono, nombre) | **Faltante** (no hay pantalla de cuenta) | — | No |
| Barra superior | `GET notificaciones/no-leidas/` | Usado ⚠️ se pide en cada navegación (S-01) | [App.jsx:130](../src/App.jsx#L130) | Sí |

### 5.2 Estudiante

| Pantalla (prototipo) | Endpoint | Estado | Dónde | Demo |
|---|---|---|---|---|
| Inicio | `GET postulaciones/resumen/` | Usado | [dashboard.jsx:13](../src/dashboard.jsx#L13) | Sí |
| Inicio | `GET estudiantes/me/perfil/` | Usado ⚠️ solo para el porcentaje; `estudiantes/me/perfil/completitud/` es más liviano | [dashboard.jsx:13](../src/dashboard.jsx#L13) | Sí |
| Inicio | `GET ofertas/?ordering=-publicada_en` | Usado | [dashboard.jsx:14](../src/dashboard.jsx#L14) | Sí |
| Inicio | `GET entrevistas/?proximas=true` | Usado | [dashboard.jsx:14](../src/dashboard.jsx#L14) | Sí |
| **Ofertas** | `GET ofertas/?search&area&modalidad&ubicacion&page` | Usado | [offers.jsx:43-44](../src/offers.jsx#L43-L44) | Sí |
| Ofertas | Filtros `tipo` y `cierra_antes_de` ([ofertas/filters.py:16](../../FisConecta-Backend/ofertas/filters.py#L16)) | **Faltante**: no se puede filtrar práctica preprofesional, profesional o empleo | — | Parcial |
| Ofertas | `GET catalogos/areas/` | Usado | [offers.jsx:45](../src/offers.jsx#L45) | Sí |
| **Detalle de oferta** | `GET ofertas/{id}/` | Usado | [offers.jsx:137](../src/offers.jsx#L137) | Sí |
| Detalle de oferta | `GET postulaciones/?oferta={id}` | Usado | [offers.jsx:138](../src/offers.jsx#L138) | Sí |
| Detalle de oferta | `POST ofertas/{id}/postular/` | Usado ⚠️ los 422 `perfil_incompleto` y 409 `ya_postulaste` se muestran como texto (A-02) | [offers.jsx:168](../src/offers.jsx#L168) | Sí |
| **Mi perfil** | `GET` y `PATCH estudiantes/me/perfil/` | Usado | [profile.jsx:10](../src/profile.jsx#L10), [:49](../src/profile.jsx#L49) | Sí |
| Mi perfil | `POST estudiantes/me/cv/` (multipart) | Usado | [profile.jsx:68](../src/profile.jsx#L68) | Sí |
| Mi perfil | `DELETE estudiantes/me/cv/` | Usado | [profile.jsx:79](../src/profile.jsx#L79) | Sí |
| Mi perfil | `POST estudiantes/me/github/verificar/` | Usado | [profile.jsx:87](../src/profile.jsx#L87) | Sí |
| Mi perfil | `GET catalogos/areas/` y `GET catalogos/tecnologias/` | Usado | [profile.jsx:10](../src/profile.jsx#L10) | Sí |
| Mi perfil | `GET estudiantes/me/perfil/completitud/` | No necesario (viene dentro del perfil) | — | Sí |
| **Mis postulaciones** | `GET postulaciones/?estado&page` | Usado | [applications.jsx:13-14](../src/applications.jsx#L13-L14) | Sí |
| Detalle de postulación | `GET postulaciones/{id}/` | Usado | [applications.jsx:86](../src/applications.jsx#L86) | Sí |
| Detalle de postulación | `POST postulaciones/{id}/retirar/` | Usado | [applications.jsx:181](../src/applications.jsx#L181) | Sí |
| Detalle de postulación | `GET postulaciones/{id}/propuesta/` | Usado ⚠️ el 404 se usa como "no hay propuesta" | [applications.jsx:207-210](../src/applications.jsx#L207-L210) | Sí |
| Detalle de postulación | `POST postulaciones/{id}/propuesta/aceptar/` y `rechazar/` | Usado | [applications.jsx:214](../src/applications.jsx#L214) | Sí |
| **Entrevistas** | `GET entrevistas/?proximas&page` | Usado | [process.jsx:14-15](../src/process.jsx#L14-L15) | Sí |
| Entrevistas | Filtros `estado` y `tipo` ([entrevistas/views.py:49](../../FisConecta-Backend/entrevistas/views.py#L49)) | Faltante (opcional) | — | No |
| Detalle de entrevista | `GET entrevistas/{id}/` | Usado | [process.jsx:36](../src/process.jsx#L36) | Sí |
| Detalle de entrevista | `GET entrevistas/{id}/calendario/` (blob `.ics`) | Usado | [process.jsx:45](../src/process.jsx#L45) | Sí (vacío) |
| Detalle de entrevista | `POST entrevistas/{id}/confirmar/` y `solicitar-reprogramacion/` | Usado | [process.jsx:39](../src/process.jsx#L39) | Sí |
| **Convenio** | `GET convenios/?estado&page` | Usado | [process.jsx:187-188](../src/process.jsx#L187-L188) | Sí |
| Detalle de convenio | `GET convenios/{id}/`, `validacion/` e `historial/` | Usado | [process.jsx:213](../src/process.jsx#L213) | Sí (checklist reducido, D-02) |
| Detalle de convenio | `PATCH convenios/{id}/` | Usado | [process.jsx:327](../src/process.jsx#L327) | Sí |
| Detalle de convenio | `POST convenios/{id}/documentos/` (multipart PDF) | Usado | [process.jsx:328-332](../src/process.jsx#L328-L332) | Sí |
| Detalle de convenio | `DELETE convenios/{id}/documentos/{doc}/` | Usado | [process.jsx:269](../src/process.jsx#L269) | Sí |
| Detalle de convenio | `POST convenios/{id}/enviar-a-validacion/` | Usado | [process.jsx:283](../src/process.jsx#L283) | Sí |
| Detalle de convenio | `GET convenios/{id}/documentos/` | No necesario (viene en el detalle) | — | Sí |
| Detalle de convenio | `GET archivos/{name}/` (solo producción) | Usado | [ui.jsx:78-82](../src/ui.jsx#L78-L82) | No |

### 5.3 Administrador (coordinación)

| Pantalla (prototipo) | Endpoint | Estado | Dónde | Demo |
|---|---|---|---|---|
| **Panel de indicadores** | `GET panel/indicadores/` | Usado ⚠️ no muestra `postulaciones_nuevas_7_dias` ni `entrevistas_proximas_7_dias`, que el backend ya calcula ([reportes/services.py:36-39](../../FisConecta-Backend/reportes/services.py#L36-L39)) | [dashboard.jsx:49](../src/dashboard.jsx#L49) | Parcial |
| **Gestión de ofertas** | `GET ofertas/?estado&search&page` | Usado | [offers.jsx:43-44](../src/offers.jsx#L43-L44) | Sí |
| Gestión de ofertas | `GET panel/indicadores/` | Usado ⚠️ se repite con el panel | [offers.jsx:49](../src/offers.jsx#L49) | Sí |
| Gestión de ofertas | `getAll('ofertas/')` + `getAll('postulaciones/')` | Usado ⚠️ sobrecarga para contar (A-06) | [offers.jsx:49](../src/offers.jsx#L49) | Sí |
| Gestión de ofertas | `GET ofertas/{id}/postulaciones/resumen/` | **Faltante** | — | Parcial |
| Editor de ofertas | `POST ofertas/` y `PATCH ofertas/{id}/` | Usado | [offers.jsx:276](../src/offers.jsx#L276) | Sí |
| Editor de ofertas | `GET empresas/` y `GET catalogos/areas/` | Usado ⚠️ el área se empareja **por nombre** porque el detalle no devuelve su id ([offers.jsx:258](../src/offers.jsx#L258)) | [offers.jsx:240](../src/offers.jsx#L240) | Sí |
| Detalle de oferta | `POST ofertas/{id}/publicar/`, `cerrar/`, `duplicar/` y `DELETE ofertas/{id}/` | Usado | [offers.jsx:158](../src/offers.jsx#L158), [:278](../src/offers.jsx#L278) | Sí |
| **Candidatos** | `GET ofertas/{id}/` | Usado | [applications.jsx:46](../src/applications.jsx#L46) | Sí |
| Candidatos | `GET ofertas/{id}/postulaciones/?estado&search&page` | Usado | [applications.jsx:47-48](../src/applications.jsx#L47-L48) | Sí |
| Candidatos | `GET ofertas/{id}/postulaciones/resumen/` (conteo por estado y `nuevas_7_dias`, pensado para "Proceso de selección" y "+N nuevos", según [postulaciones/views.py:120](../../FisConecta-Backend/postulaciones/views.py#L120)) | **Faltante** | — | Parcial |
| Detalle de candidato | `GET postulaciones/{id}/perfil-enviado/` | Usado | [applications.jsx:86](../src/applications.jsx#L86) | Sí |
| Detalle de candidato | `POST postulaciones/{id}/marcar-vista/` | Usado | [applications.jsx:102](../src/applications.jsx#L102) | Sí |
| Detalle de candidato | `POST postulaciones/{id}/cambiar-estado/` | Usado | [applications.jsx:181](../src/applications.jsx#L181) | Sí |
| Detalle de candidato | `POST postulaciones/{id}/entrevistas/` | Usado | [process.jsx:111](../src/process.jsx#L111) | Sí |
| Detalle de candidato | `POST postulaciones/{id}/propuesta/` | Usado | [applications.jsx:260](../src/applications.jsx#L260) | Sí |
| Detalle de candidato | `GET estudiantes/{usuario_id}/perfil/` (perfil **actual**, no la copia de cuando postuló) | **Faltante** (útil para ver el CV actualizado) | — | No |
| Postulaciones (todas) | `GET postulaciones/?estado&page` | Usado ⚠️ el serializador no incluye al estudiante, así que la tabla del administrador no muestra quién postuló ([postulaciones/serializers.py:26](../../FisConecta-Backend/postulaciones/serializers.py#L26)) | [applications.jsx:13-14](../src/applications.jsx#L13-L14) | Sí |
| Entrevistas (administrador) | `POST entrevistas/{id}/reprogramar/`, `cancelar/`, `no-asistio/` y `resultado/` | Usado | [process.jsx:39](../src/process.jsx#L39) | Sí |
| Convenios (administrador) | `POST convenios/{id}/documentos/{doc}/revisar/` | Usado | [process.jsx:334](../src/process.jsx#L334) | Sí |
| Convenios (administrador) | `POST convenios/{id}/observar/`, `aprobar/`, `rechazar/` y `finalizar/` | Usado | [process.jsx:285-290](../src/process.jsx#L285-L290), [:336-338](../src/process.jsx#L336-L338) | Sí |
| Convenios (administrador) | Búsqueda `?search=` ([convenios/views.py:83-84](../../FisConecta-Backend/convenios/views.py#L83-L84)) | Faltante (opcional) | — | No |
| Empresas | `GET`, `POST` y `PATCH empresas/` | Usado | [offers.jsx:344](../src/offers.jsx#L344), [:373](../src/offers.jsx#L373) | Sí |
| Catálogos | `POST`, `PATCH` y `DELETE catalogos/areas/` y `catalogos/tecnologias/` | **Faltante** (no hay pantalla; hoy solo se gestionan desde el *admin* de Django) | — | No |
| **Empleabilidad** | `GET empleabilidad/indicadores/` | Usado ⚠️ no muestra `trabajan_en_su_area` ni `por_sector` ([reportes/services.py:72](../../FisConecta-Backend/reportes/services.py#L72), [:88-94](../../FisConecta-Backend/reportes/services.py#L88-L94)) | [dashboard.jsx:88](../src/dashboard.jsx#L88) | Sí |
| Empleabilidad | `GET empleabilidad/por-especialidad/` y `por-periodo/` | Usado | [dashboard.jsx:88](../src/dashboard.jsx#L88) | Sí |
| Empleabilidad | `POST empleabilidad/importar/` (multipart CSV) | Usado | [dashboard.jsx:142](../src/dashboard.jsx#L142) | No (error a propósito) |

### 5.4 Compartidas

| Pantalla | Endpoint | Estado | Dónde | Demo |
|---|---|---|---|---|
| Notificaciones | `GET notificaciones/?leida&page` | Usado | [dashboard.jsx:164-165](../src/dashboard.jsx#L164-L165) | Sí |
| Notificaciones | `POST notificaciones/{id}/leer/` y `leer-todas/` | Usado | [dashboard.jsx:169](../src/dashboard.jsx#L169) | Sí |
| Notificaciones | Seguir `enlace` | Usado ⚠️ hay enlaces rotos (N-01) | [dashboard.jsx:187](../src/dashboard.jsx#L187) | — |
| (herramientas) | `GET /api/schema/` (OpenAPI, fuera de `/api/v1/`) | No se usa; serviría para generar tipos y comprobar enums (R-02) | — | — |

### 5.5 Lo que el frontend necesita y el backend no envía

| Necesidad | Evidencia | Propuesta para el backend |
|---|---|---|
| Número de postulaciones por oferta en el listado del administrador | [offers.jsx:116](../src/offers.jsx#L116) | Anotar `num_postulaciones` en `OfertaListaSerializer` |
| Id del área en el detalle de la oferta (para editarla) | [offers.jsx:258](../src/offers.jsx#L258), que empareja `item.nombre === offer.area` | Añadir `area_id` (o `area: {id, nombre}`) a `OfertaDetalleSerializer` |
| Nombre del estudiante en el listado general de postulaciones del administrador | [postulaciones/serializers.py:26](../../FisConecta-Backend/postulaciones/serializers.py#L26) | Usar un serializador de administrador que incluya `estudiante` |
| Rutas de notificación coherentes con el router | N-01 | Usar las rutas existentes o acordar `/admin/convenios/:id` y `/admin/entrevistas/:id` |
| Opciones de los `choices` (estados, tipos, modalidades) | R-02 | Un endpoint de opciones o los `enum` del esquema OpenAPI |

---

## 6. Arquitectura propuesta

### 6.1 Árbol de carpetas objetivo

La organización es **por funcionalidad** (*feature-based*). Cada funcionalidad agrupa sus páginas, componentes, llamadas a la API y hooks. Las de dominio (ofertas, postulaciones…) contienen las partes del estudiante y del administrador de ese dominio. `admin/` agrupa solo las pantallas que existen únicamente para coordinación.

```
FisConecta-Frontend/
├─ index.html                       # + script anti-destello del tema; + fuentes
├─ src/
│  ├─ main.jsx                      # solo: createRoot + <StrictMode><AppProviders><AppRouter/></AppProviders>
│  ├─ app/
│  │  ├─ providers.jsx              # QueryClientProvider, AuthProvider, ThemeProvider, ToastProvider
│  │  ├─ router.jsx                 # createBrowserRouter: tabla única de rutas, lazy(), handle {crumb, title}
│  │  ├─ navigation.js              # menús por rol (hoy App.jsx:19-29)
│  │  ├─ guards/
│  │  │  ├─ RequireAuth.jsx         # redirige a /ingresar con state.from
│  │  │  └─ RequireRole.jsx         # estudiante | administrador
│  │  └─ layouts/
│  │     ├─ AppShell.jsx            # barra lateral + barra superior + <Outlet/> + barra demo
│  │     ├─ Sidebar.jsx
│  │     ├─ Topbar.jsx
│  │     ├─ AuthLayout.jsx          # panel "story" + formulario
│  │     └─ NotFoundPage.jsx
│  ├─ features/
│  │  ├─ auth/
│  │  │  ├─ pages/        LoginPage.jsx · RegisterPage.jsx
│  │  │  ├─ components/   AuthStory.jsx · DemoAccess.jsx
│  │  │  ├─ api/          authApi.js            # login, me, registro, logout
│  │  │  ├─ session.js                          # lectura y escritura del almacenamiento de tokens
│  │  │  ├─ AuthProvider.jsx                    # dueño de la sesión; useSession()
│  │  │  └─ index.js                            # API pública de la feature
│  │  ├─ inicio/
│  │  │  ├─ pages/        StudentHomePage.jsx
│  │  │  └─ components/   ProfileCallout.jsx · UpcomingInterview.jsx
│  │  ├─ ofertas/
│  │  │  ├─ pages/        OffersPage.jsx · OfferDetailPage.jsx
│  │  │  ├─ components/   OfferCard.jsx · OfferFilters.jsx · OfferDescription.jsx · CompanyCard.jsx
│  │  │  │                estudiante/ApplyPanel.jsx · estudiante/ApplyModal.jsx
│  │  │  │                admin/OfferAdminActions.jsx
│  │  │  ├─ api/          ofertasApi.js
│  │  │  ├─ hooks/        useOffers.js · useOffer.js · useOfferMutations.js
│  │  │  ├─ constants.js                        # modalidades, tipos (espejo del backend)
│  │  │  └─ index.js
│  │  ├─ perfil/
│  │  │  ├─ pages/        ProfilePage.jsx
│  │  │  ├─ components/   AcademicSection.jsx · StackSection.jsx · GithubSection.jsx
│  │  │  │                AvailabilitySection.jsx · CvPanel.jsx · CompletenessPanel.jsx
│  │  │  ├─ api/          perfilApi.js
│  │  │  └─ hooks/        useMyProfile.js
│  │  ├─ postulaciones/
│  │  │  ├─ pages/        ApplicationsPage.jsx · ApplicationDetailPage.jsx
│  │  │  ├─ components/   ApplicationsTable.jsx · InterviewsPanel.jsx
│  │  │  │                estudiante/WithdrawModal.jsx
│  │  │  │                admin/StatusFormModal.jsx · admin/SubmittedProfileCard.jsx
│  │  │  ├─ api/          postulacionesApi.js
│  │  │  ├─ hooks/
│  │  │  ├─ constants.js
│  │  │  └─ index.js
│  │  ├─ entrevistas/
│  │  │  ├─ pages/        InterviewsPage.jsx · InterviewDetailPage.jsx
│  │  │  ├─ components/   InterviewCard.jsx · admin/ScheduleInterviewModal.jsx · InterviewActionModal.jsx
│  │  │  ├─ api/          entrevistasApi.js
│  │  │  └─ index.js
│  │  ├─ convenios/
│  │  │  ├─ pages/        AgreementsPage.jsx · AgreementDetailPage.jsx
│  │  │  ├─ components/   ProposalPanel.jsx · admin/ProposalFormModal.jsx · AgreementDataCard.jsx
│  │  │  │                DocumentList.jsx · ValidationChecklist.jsx · AgreementFormModal.jsx
│  │  │  ├─ api/          conveniosApi.js                    # incluye propuesta (backend: app convenios)
│  │  │  ├─ constants.js
│  │  │  └─ index.js
│  │  ├─ notificaciones/
│  │  │  ├─ pages/        NotificationsPage.jsx
│  │  │  ├─ components/   NotificationBell.jsx
│  │  │  ├─ api/          notificacionesApi.js
│  │  │  └─ hooks/        useUnreadCount.js
│  │  ├─ catalogos/                                         # datos de referencia compartidos
│  │  │  ├─ api/          catalogosApi.js
│  │  │  └─ hooks/        useAreas.js · useTechnologies.js
│  │  └─ admin/
│  │     ├─ panel/          pages/AdminHomePage.jsx
│  │     ├─ ofertas/        pages/AdminOffersPage.jsx · pages/OfferEditorPage.jsx
│  │     │                  components/OffersTable.jsx · OfferForm.jsx · OfferPreview.jsx
│  │     ├─ candidatos/     pages/CandidatesPage.jsx · components/CandidatesTable.jsx
│  │     ├─ empresas/       pages/CompaniesPage.jsx · components/CompanyFormModal.jsx · api/empresasApi.js
│  │     └─ empleabilidad/  pages/EmployabilityPage.jsx · components/ImportGraduatesModal.jsx · api/reportesApi.js
│  ├─ shared/
│  │  ├─ api/      httpClient.js · errors.js · pagination.js · files.js · queryClient.js
│  │  ├─ ui/       Button.jsx · LinkButton.jsx · StatusBadge.jsx · Badge.jsx · Banner.jsx · ErrorBlock.jsx
│  │  │            Loading.jsx · Empty.jsx · QueryState.jsx · Metric.jsx · Field.jsx · SelectChips.jsx
│  │  │            Pagination.jsx · Modal.jsx · FormModal.jsx · PageHeader.jsx · BackLink.jsx · Brand.jsx
│  │  │            Timeline.jsx · ThemeToggle.jsx · Toast.jsx · Icon.jsx · index.js
│  │  ├─ files/    AttachmentLink.jsx                       # usa shared/api/files
│  │  ├─ hooks/    useListParams.js                         # filtros y página en la URL
│  │  ├─ lib/      dates.js · format.js · strings.js · forms.js · options.js
│  │  └─ config/   env.js · limits.js                       # únicos lectores de import.meta.env y límites
│  ├─ mocks/                                                # solo si se conserva el demo (decisión 2)
│  │  ├─ seed.js · handlers.js · browser.js                 # MSW; se carga con import() dinámico
│  ├─ styles/
│  │  ├─ tokens.css · base.css · layout.css · index.css
│  └─ test/
│     ├─ setup.js · server.js (MSW) · render.jsx (render con providers)
├─ eslint.config.js · .prettierrc · .nvmrc · vitest (en vite.config.js)
```

**Rutas propuestas.** Mantienen las URL actuales y añaden las que el backend ya usa:

```
/ingresar  /registro
(estudiante)     /  /ofertas  /ofertas/:id  /postulaciones  /postulaciones/:id  /perfil
(ambos roles)    /entrevistas  /entrevistas/:id  /convenios  /convenios/:id  /notificaciones
(administrador)  /admin  /admin/ofertas  /admin/ofertas/nueva  /admin/ofertas/:id  /admin/ofertas/:id/editar
                 /admin/ofertas/:id/candidatos  /admin/postulaciones  /admin/postulaciones/:id
                 /admin/entrevistas/:id  /admin/convenios/:id   ← arregla N-01
                 /admin/empresas  /admin/empleabilidad (alias de /admin/reportes)
```

### 6.2 Reglas de dependencias entre capas

| Capa | Puede importar | No puede importar |
|---|---|---|
| `app/` | `features/*` (su `index.js` o sus páginas), `shared/*`, y `mocks/` solo con `import()` dinámico | — |
| `features/admin/*` | El `index.js` de las features de dominio y `shared/*` | `app/` y los archivos internos de otras features |
| `features/<dominio>/*` | `shared/*` y el `index.js` de otra feature de dominio, **sin ciclos** | `app/`, `features/admin/*` y `mocks/` |
| `shared/ui` | `react`, `lucide-react`, `shared/lib` | `shared/api`, `features/*`, `app/` y `react-router` (salvo `LinkButton` y `BackLink`, que reciben `to`) |
| `shared/files`, `shared/hooks` | `shared/api`, `shared/ui`, `shared/lib` y `react-router` | `features/*`, `app/` |
| `shared/api` | `shared/config`, `shared/lib` | React, `features/*`, `app/` |
| `shared/lib`, `shared/config` | Nada del proyecto (funciones puras) | Todo lo demás |
| `mocks/` | `shared/lib` | `features/*`, `app/` |

```mermaid
flowchart TD
  app["app/"] --> admin["features/admin/*"]
  app --> dom["features/&lt;dominio&gt;/*"]
  app --> shared
  admin --> dom
  admin --> shared
  dom --> shared
  dom -. "solo index.js, sin ciclos" .-> dom
  app -. "import() dinámico" .-> mocks["mocks/"]
  subgraph shared["shared/"]
    files["files · hooks"] --> sapi["api"]
    files --> sui["ui"]
    sui --> lib["lib · config"]
    sapi --> lib
  end
```

**Cómo hacerlas cumplir sin dependencias extra.** Con la regla nativa `no-restricted-imports` de ESLint, configurada por carpeta:

```js
// eslint.config.js (extracto ilustrativo)
{
  files: ['src/shared/**'],
  rules: { 'no-restricted-imports': ['error', { patterns: ['**/features/**', '**/app/**'] }] },
},
{
  files: ['src/shared/ui/**'],
  rules: { 'no-restricted-imports': ['error', { patterns: ['**/shared/api/**', '**/features/**', '**/app/**'] }] },
},
{
  files: ['src/features/!(admin)/**'],
  rules: { 'no-restricted-imports': ['error', { patterns: ['**/features/admin/**', '**/app/**', '**/mocks/**'] }] },
},
```

### 6.3 Librerías recomendadas

Criterio: usar pocas dependencias, aprovechar lo que ya existe y no añadir nada que duplique al backend.

| Necesidad | Recomendación | ¿Ya existe? | Justificación |
|---|---|---|---|
| Router | **react-router-dom 6.30** con `createBrowserRouter` | **Sí** | Ya está instalado. El *data router* aporta `ScrollRestoration`, `lazy()` por ruta (división del paquete), `errorElement` (404 y 403) y `handle` (migas y título). La migración a v7 puede esperar. |
| Cliente HTTP con JWT | **`fetch` con un *wrapper* propio** (`shared/api/httpClient.js`) | **Sí** (en `api.js`) | El refresco con una sola petición en vuelo ya funciona y ocupa unas 50 líneas. axios sumaría unos 13 kB comprimidos para obtener lo mismo. Basta con reorganizarlo y añadir *hooks* tipo interceptor (`onUnauthorized`, `onSessionExpired`). |
| Datos del servidor | **@tanstack/react-query v5** | **No** (nueva, la única de ejecución) | Resuelve S-01, S-02, S-04 y A-06: caché por clave, invalidación tras mutaciones, deduplicación, reintentos, `refetchInterval` para la campana y estados `isPending` e `isError`. Sustituye a `useLoad`, `useAction` y `reload()`. Pesa unos 13 kB comprimidos. Los *loaders* del router (sin dependencia) son una alternativa, pero no tienen caché compartida ni invalidación fina. |
| Formularios | **Ninguna al principio**. `react-hook-form` es opcional en las fases 4 y 5. | **No** | Con `ApiError.fieldErrors` y `Field error` se cubre el 80 % (A-02 y U-09). RHF compensa si los formularios crecen: menos re-renderizados (S-03), `setError` con los errores del servidor y control de cambios sin guardar. |
| Validación en el cliente | **No usar zod ni yup para reglas de negocio** | — | Duplicaría el backend (R-02 y R-03). Basta con los atributos HTML (`required`, `max`, `accept`) y los errores 400 y 422 del servidor. |
| Lint | **eslint 9** + `@eslint/js` + `eslint-plugin-react-hooks` + `eslint-plugin-react-refresh` + `globals` | **No** (desarrollo) | Detecta dependencias de hooks mal puestas e importaciones rotas tras mover archivos, y aplica las reglas de la sección 6.2. |
| Formato | **prettier** | **No** (desarrollo) | Resuelve E-07 y acaba con las discusiones de estilo en las revisiones. |
| Recarga rápida | **@vitejs/plugin-react** | **No** (desarrollo) | Fast Refresh (Q-02). |
| Tests | **vitest** + **jsdom** + **@testing-library/react** + **@testing-library/user-event** + **@testing-library/jest-dom** | **No** (desarrollo) | Vitest reutiliza la configuración de Vite, así que no hay que configurar Babel ni Jest. Testing Library prueba como lo haría el usuario. |
| Mock de la API | **msw** | **No** (desarrollo) | Intercepta `fetch` en los tests sin tocar el código. También puede reemplazar a `demo.js` si se conserva el demo (decisión 2). |
| Íconos | **lucide-react** | **Sí** | Mantenerlo. Opcionalmente, actualizarlo para tener `aria-hidden` por defecto. |
| Estilos | **Tailwind 3.4** o solo CSS con tokens y CSS Modules | **Sí** | Ver la decisión 3. CSS Modules no requiere dependencias (Vite lo soporta de serie). |

**Resumen.** La única dependencia nueva de ejecución es `@tanstack/react-query` (y opcionalmente `react-hook-form`). El resto son herramientas de desarrollo que no llegan al navegador.

**Ejemplo ilustrativo** de cómo queda una funcionalidad (no es código final):

```js
// features/ofertas/api/ofertasApi.js
import { http } from '@/shared/api/httpClient';
export const ofertasApi = {
  list: (params) => http.get('ofertas/', { params }),
  get: (id) => http.get(`ofertas/${id}/`),
  apply: (id) => http.post(`ofertas/${id}/postular/`),
  publish: (id) => http.post(`ofertas/${id}/publicar/`),
};

// features/ofertas/hooks/useOffers.js
export const useOffers = (params) =>
  useQuery({ queryKey: ['ofertas', params], queryFn: () => ofertasApi.list(params), placeholderData: keepPreviousData });

export function usePublishOffer() {
  const qc = useQueryClient();
  return useMutation({ mutationFn: ofertasApi.publish, onSuccess: () => qc.invalidateQueries({ queryKey: ['ofertas'] }) });
}
```

### 6.4 Correspondencia "archivo actual → nueva ubicación"

#### `main.jsx`
| Parte | Líneas | Nueva ubicación |
|---|---|---|
| Elección de `BrowserRouter` o `HashRouter` | 6-7 | `app/router.jsx` (lee `shared/config/env.js`) |
| `createRoot(...).render` | 9 | `src/main.jsx` con `<StrictMode>` y `AppProviders` |
| `import './styles.css'` | 4 | `import './styles/index.css'` |

#### `App.jsx`
| Parte | Líneas | Nueva ubicación |
|---|---|---|
| `demoOnly` y `demoEnabled` | 16-17 | `shared/config/env.js` |
| `coordinatorNav` y `studentNav` | 19-29 | `app/navigation.js` |
| `ThemeButton` | 31-36 | `shared/ui/ThemeToggle.jsx` y el estado en `app/providers.jsx` (`ThemeProvider`) |
| Estado `session`, `enter`, `leave`, `enterDemo` y el evento de sesión terminada | 39-43, 53-57, 68-84 | `features/auth/AuthProvider.jsx` (`useSession()`) |
| Estado `dark` y su efecto | 44, 49-52 | `ThemeProvider` y el script de `index.html` (U-06) |
| Estado `notice`, su temporizador y el aviso | 45, 58-62, 179-180 | `ToastProvider` y `shared/ui/Toast.jsx` (`useToast()`) |
| `scrollTo` en cada ruta | 63 | `<ScrollRestoration/>` en `app/router.jsx` |
| Tabla `<Routes>` y guardas por rol | 88-116 | `app/router.jsx`, `app/guards/RequireAuth.jsx` y `RequireRole.jsx` |
| `AdminOutlet` | 119-121 | Se elimina (lo sustituye `RequireRole`) |
| `Shell`: barra lateral | 144-154 | `app/layouts/Sidebar.jsx` |
| `Shell`: barra superior y miga de pan | 156-169, 132-135 | `app/layouts/Topbar.jsx` (miga desde `handle`) |
| `Shell`: campana (`useLoad` de no leídas) | 130-131, 164-166 | `features/notificaciones/components/NotificationBell.jsx` y `hooks/useUnreadCount.js` |
| `Shell`: barra demo | 171-174 | `features/auth/components/DemoBar.jsx` (o `mocks/`) |
| `Shell`: contenedor y pie | 138-143, 170, 176 | `app/layouts/AppShell.jsx` |
| `Auth`: panel "story" | 200-210 | `features/auth/components/AuthStory.jsx` y `app/layouts/AuthLayout.jsx` |
| `Auth`: formulario de ingreso | 189-193, 222-236 | `features/auth/pages/LoginPage.jsx` |
| `Auth`: formulario de registro | 194-196, 223-229 | `features/auth/pages/RegisterPage.jsx` |
| `Auth`: botones demo | 238-242 | `features/auth/components/DemoAccess.jsx` |

#### `api.js`
| Parte | Líneas | Nueva ubicación |
|---|---|---|
| `base` | 3 | `shared/config/env.js` (`API_BASE_URL`) |
| `sessionKey`, `readSession`, `currentSession`, `setSession` | 4-24 | `features/auth/session.js` |
| `formatErrors`, `ApiError` | 26-45 | `shared/api/errors.js` (con `fieldErrors`, `code` y `payload`) |
| `send`, `accessAfterRefresh`, `request` (sin la rama demo) | 47-111 | `shared/api/httpClient.js` |
| Rama demo de `request` | 99-101 | Transporte inyectado desde `app/` con `import('../mocks/...')`, o MSW |
| `signIn`, `signOut` | 113-118, 129-141 | `features/auth/api/authApi.js` |
| `signInDemo` | 120-127 | `mocks/` o `features/auth/demo.js` |
| `query`, `rows`, `getAll` | 143-164 | `shared/api/pagination.js` |
| `safeUrl`, `privateUploadPath` | 166-183 | `shared/api/files.js` (junto a `downloadBlob`) |

#### `demo.js`
| Parte | Líneas | Nueva ubicación |
|---|---|---|
| `seed()` | 8-45 | `mocks/seed.js` (o se elimina, según la decisión 2) |
| `load`, `save` y la clave | 3, 47-53, 132 | `mocks/store.js` |
| DTO y reglas (`offerDto`, `completion`, `profileDto`, `appDto`…) | 55-121 | `mocks/handlers.js` (o se elimina) |
| `demoRequest` (enrutado por recurso) | 123-375 | `mocks/handlers.js` como `http.get('/api/v1/ofertas/', …)` de MSW (o se elimina) |

#### `domain.js`
| Parte | Líneas | Nueva ubicación |
|---|---|---|
| `labels` | 1-13 | Casi todo desaparece (se usa `*_nombre`, R-01). Las opciones de los filtros pasan a cada `features/*/constants.js` |
| `modalities`, `offerTypes` | 15-16 | `features/ofertas/constants.js` |
| `applicationStates`, `openStates` | 17-18 | `features/postulaciones/constants.js` |
| `documentTypes` | 19-25 | `features/convenios/constants.js` |
| `option`, `dataOptions` | 27-28 | `shared/lib/options.js` |
| `fullName`, `initials` | 29, 31 | `shared/lib/strings.js` |
| `companyName` | 30 | `features/ofertas/lib.js` |
| `numberOrNull` | 32 | `shared/lib/forms.js` |
| `dateOffset`, `formatDate`, `limaIso` | 34-49, 54-56 | `shared/lib/dates.js` |
| `currency` | 51-52 | `shared/lib/format.js` |

#### `ui.jsx`
| Parte | Líneas | Nueva ubicación |
|---|---|---|
| `useWorkspace` | 7-9 | Se elimina (lo sustituyen `useSession()`, `useToast()` y `useUnreadCount()`) |
| `useLoad` | 11-31 | Temporalmente en `shared/hooks/useLoad.js`; luego lo sustituye `useQuery` |
| `useAction` | 33-53 | Temporalmente en `shared/hooks/useAction.js`; luego lo sustituye `useMutation` |
| `Brand`, `Button`, `LinkButton`, `PageHeader`, `BackLink`, `Banner`, `ErrorBlock`, `Loading`, `Empty`, `Metric`, `SelectChips`, `Pagination`, `Modal` | 55-71, 97-123, 142-149, 161-196 | `shared/ui/<Componente>.jsx`, uno por archivo |
| `AttachmentLink` | 73-95 | `shared/files/AttachmentLink.jsx` |
| `Loaded` | 125-129 | `shared/ui/QueryState.jsx` |
| `Badge` | 131-140 | `shared/ui/Badge.jsx` (presentacional) y `shared/ui/StatusBadge.jsx` (mapa de colores) |
| `Field` | 151-159 | `shared/ui/Field.jsx` (con `error` y `aria-describedby`) |
| `confirmAction` | 198-200 | `shared/ui/ConfirmDialog.jsx` (o se mantiene) |
| `updateField` | 202-207 | `shared/lib/forms.js` |

#### `dashboard.jsx`
| Parte | Líneas | Nueva ubicación |
|---|---|---|
| `StudentHome` | 9-45 | `features/inicio/pages/StudentHomePage.jsx` y sus componentes |
| `AdminHome` | 47-76 | `features/admin/panel/pages/AdminHomePage.jsx` |
| `Reports` | 78-129 | `features/admin/empleabilidad/pages/EmployabilityPage.jsx` |
| `ImportGraduates` | 131-158 | `features/admin/empleabilidad/components/ImportGraduatesModal.jsx` |
| `Notifications` | 160-193 | `features/notificaciones/pages/NotificationsPage.jsx` |

#### `offers.jsx`
| Parte | Líneas | Nueva ubicación |
|---|---|---|
| `blankFilters`, `tabs` y las constantes de rutas | 8-11 | `features/ofertas/constants.js` y `features/admin/ofertas/constants.js` |
| `OfferCard` | 13-33 | `features/ofertas/components/OfferCard.jsx` |
| `Offers`, rama del estudiante | 35-130 | `features/ofertas/pages/OffersPage.jsx` y `components/OfferFilters.jsx` |
| `Offers`, rama del administrador | 35-130 | `features/admin/ofertas/pages/AdminOffersPage.jsx` y `components/OffersTable.jsx` |
| `OfferDetail` y `OfferDescription` (contenido) | 132-195, 212-219 | `features/ofertas/pages/OfferDetailPage.jsx`, `components/OfferDescription.jsx` y `CompanyCard.jsx` |
| Panel del administrador del detalle y `runOfferAction` | 156-164, 196-204 | `features/ofertas/components/admin/OfferAdminActions.jsx` |
| Panel del estudiante y modal de postular | 166-172, 205-210, 221-226 | `features/ofertas/components/estudiante/ApplyPanel.jsx` y `ApplyModal.jsx` |
| `offerDefaults`, `activeFields`, `OfferEditor`, `OfferForm` | 230-332 | `features/admin/ofertas/pages/OfferEditorPage.jsx`, `components/OfferForm.jsx` y `OfferPreview.jsx` |
| `fillExample` ("Cargar ejemplo de Figma") | 284-294 | `mocks/` (o se elimina) |
| `companyDefaults`, `Companies`, `CompanyForm` | 334-399 | `features/admin/empresas/pages/CompaniesPage.jsx` y `components/CompanyFormModal.jsx` |

#### `applications.jsx`
| Parte | Líneas | Nueva ubicación |
|---|---|---|
| `Applications` | 9-40 | `features/postulaciones/pages/ApplicationsPage.jsx` y `components/ApplicationsTable.jsx` |
| `Candidates` | 42-79 | `features/admin/candidatos/pages/CandidatesPage.jsx` |
| `ApplicationDetail` y `ApplicationBody` | 81-158 | `features/postulaciones/pages/ApplicationDetailPage.jsx` (más `/admin/postulaciones/:id`) |
| Tarjeta "Perfil enviado" | 121-138 | `features/postulaciones/components/admin/SubmittedProfileCard.jsx` |
| Panel de entrevistas de la postulación | 141-147 | `features/postulaciones/components/InterviewsPanel.jsx` |
| `Timeline` | 160-168 | `shared/ui/Timeline.jsx` (también para el historial del convenio) |
| `StatusForm` (cambiar estado o retirar) | 170-199 | `features/postulaciones/components/admin/StatusFormModal.jsx` y `estudiante/WithdrawModal.jsx` |
| `Proposal` | 201-249 | `features/convenios/components/ProposalPanel.jsx` |
| `ProposalForm` | 251-280 | `features/convenios/components/admin/ProposalFormModal.jsx` |

#### `process.jsx`
| Parte | Líneas | Nueva ubicación |
|---|---|---|
| `interviewOpen` | 8 | `features/entrevistas/constants.js` |
| `Interviews` | 10-30 | `features/entrevistas/pages/InterviewsPage.jsx` y `components/InterviewCard.jsx` |
| `InterviewDetail` | 32-99 | `features/entrevistas/pages/InterviewDetailPage.jsx` (la descarga pasa a `downloadBlob`) |
| `InterviewSchedule` | 101-134 | `features/entrevistas/components/admin/ScheduleInterviewModal.jsx` (se exporta en `index.js`) |
| `InterviewAction` | 136-179 | `features/entrevistas/components/InterviewActionModal.jsx` |
| `agreementStates` | 181 | `features/convenios/constants.js` |
| `Agreements` | 183-207 | `features/convenios/pages/AgreementsPage.jsx` |
| `AgreementDetail` y `AgreementBody` | 209-298 | `features/convenios/pages/AgreementDetailPage.jsx`, `components/AgreementDataCard.jsx`, `DocumentList.jsx` y `ValidationChecklist.jsx` |
| `studentFields`, `adminFields` | 300-310 | `features/convenios/constants.js` |
| `AgreementForm` | 312-362 | `features/convenios/components/AgreementFormModal.jsx` (o varios modales pequeños) |

#### `profile.jsx`
| Parte | Líneas | Nueva ubicación |
|---|---|---|
| `StudentProfile` | 7-18 | `features/perfil/pages/ProfilePage.jsx` |
| `Section` | 20-24 | `shared/ui/FormSection.jsx` |
| `ProfileForm`: datos académicos | 95-102 | `features/perfil/components/AcademicSection.jsx` |
| `ProfileForm`: intereses y stack | 103-106 | `features/perfil/components/StackSection.jsx` |
| `ProfileForm`: GitHub y `verify` | 85-91, 107-118 | `features/perfil/components/GithubSection.jsx` |
| `ProfileForm`: disponibilidad | 119-127 | `features/perfil/components/AvailabilitySection.jsx` |
| Panel de completitud | 132-141 | `features/perfil/components/CompletenessPanel.jsx` |
| Panel del CV, `upload` y `remove` | 62-83, 142-152 | `features/perfil/components/CvPanel.jsx` |

#### `styles.css`
| Parte | Líneas | Nueva ubicación |
|---|---|---|
| Directivas `@tailwind` | 1-3 | `styles/index.css` (o se eliminan, según la decisión 3) |
| Tokens claro y oscuro | 5-60 | `styles/tokens.css` (más las escalas de espaciado, radios y tipografía) |
| `@layer base` | 62-75 | `styles/base.css` |
| `.btn`, `.badge`, `.icon-button`, `.text-link`… | 77-102 | Junto a cada componente de `shared/ui/` (CSS Module) |
| Barra lateral, barra superior, `.content`, pie y barra demo | 104-152 | `app/layouts/*.module.css` |
| Métricas, ofertas, detalle y tablas | 154-260 | Junto a cada pantalla o componente |
| Formularios, checklist, línea de tiempo y notificaciones | 262-306 | `shared/ui/Field`, `Timeline` y `NotificationsPage` |
| Carga, vacío, *banner*, aviso y modal | 308-326 | `shared/ui/*` |
| Pantalla de ingreso | 328-350 | `app/layouts/AuthLayout.module.css` y `features/auth/*` |
| *Media queries* | 352-418 | Repartidas junto a cada regla que modifican |
| `prefers-reduced-motion` | 420-422 | `styles/base.css` |

---

## 7. Plan de migración incremental

Cada fase deja la aplicación funcionando y se puede integrar sola (una o varias PR). Se sigue el orden sugerido. Recomiendo **no mezclar cambios de comportamiento con movimientos de archivos en el mismo commit**: primero mover (`git mv`, conserva la historia) y después cambiar.

### Lista de pruebas de humo (manuales)

Cada fase indica cuáles de estas pruebas hacer. Se ejecutan con Django en local (`python manage.py runserver`) y `npm run dev`, salvo que la fase diga otra cosa.

| ID | Prueba |
|---|---|
| H1 | Ingresar como estudiante y como administrador (API real) y cerrar sesión. |
| H2 | Registro: correo `@uncp.edu.pe` correcto y error con otro dominio. |
| H3 | Estudiante: Inicio → Ofertas (buscar, filtrar por área y modalidad, paginar) → Detalle → "Postular" (con "atrás" se cierra el modal) → enviar. |
| H4 | Mi perfil: guardar, subir un CV en PDF, quitarlo y verificar GitHub. Probar también un archivo de más de 5 MB. |
| H5 | Mis postulaciones → detalle → retirar. |
| H6 | Administrador: Panel. Ofertas: pestañas y conteos, publicar (borrador y publicar), editar una oferta activa (solo los campos permitidos), duplicar, cerrar y eliminar un borrador. |
| H7 | Administrador: Candidatos → filtrar → detalle → marcar como visto → cambiar estado (retroceder pide comentario) → programar una entrevista. |
| H8 | Entrevistas: el estudiante confirma y solicita reprogramación; el administrador reprograma, registra el resultado y marca ausencia; se descarga el `.ics`. |
| H9 | Propuesta: el administrador la crea y el estudiante la acepta, lo que genera el convenio (y la rechaza en otro caso). |
| H10 | Convenio: completar datos, subir los 5 PDF, quitar uno y enviar a validación. El administrador revisa los documentos, observa, aprueba, rechaza y finaliza, y abre un PDF. |
| H11 | Notificaciones: contador de la campana, listado, solo no leídas, marcar una o todas como leídas y "Abrir" (incluidas las de convenio y entrevista del administrador). |
| H12 | Empleabilidad: filtros, pestañas por especialidad y periodo, e importar un CSV válido y otro con errores. |
| H13 | Empresas: registrar (RUC duplicado da error), editar y desactivar. |
| H14 | Modo demo con los dos roles y "Ver como…" (mientras exista). |
| H15 | Sesión caducada: cambiar `access` en `sessionStorage` (DevTools → Application) por un valor inválido → la siguiente acción funciona (refresco). Cambiar también `refresh` → vuelve a `/ingresar`. |
| H16 | Móvil (DevTools a 375 px): menú lateral, ofertas, detalle, perfil, postulaciones, entrevistas y convenio. |
| H17 | Modo oscuro en las pantallas principales. |
| H18 | Producción: `docker build -t fisconecta .` y `docker run` con `DATABASE_URL` → abrir PDF privados (CV y convenio) y comprobar las rutas profundas. |

### Fase 1 · Base de herramientas (lint, formato, tests y CI)

- **Objetivo:** tener una red de seguridad antes de mover código, sin cambiar el comportamiento.
- **Tareas:**
  1. Añadir `@vitejs/plugin-react` (Fast Refresh) y `<StrictMode>` (Q-02).
  2. Configurar ESLint 9 (`eslint.config.js` con `react-hooks` y `react-refresh`). Empezar con las reglas como *warning* donde hoy fallen.
  3. Añadir Prettier (`.prettierrc` con `printWidth: 110`). **El reformateo va en un commit aparte**, registrado en `.git-blame-ignore-revs`, y coordinado con el equipo para evitar conflictos.
  4. Configurar Vitest con jsdom, Testing Library y `src/test/setup.js`.
  5. Añadir los scripts `lint`, `format`, `format:check`, `test` y `test:watch`, más `.nvmrc` con `22` (igual que el Dockerfile).
  6. Añadir un *job* `frontend` en `.github/workflows/` con `npm ci`, `lint`, `test` y `build`.
  7. Escribir **tests de caracterización** que fijen el comportamiento actual:
     - `ApiError` y `formatErrors` con cada forma de error (400 por campo, `{codigo, detalle}`, `{mensaje, faltan}` y `fila`).
     - `query`, `rows` y `safeUrl`.
     - `formatDate`, `limaIso` y `currency` (zona de Lima).
     - `request()` con `fetch` simulado: un 401 refresca y reintenta; tres 401 simultáneos generan **un solo** refresco; si el refresco falla, se borra la sesión y se lanza el evento.
     - Componentes base: `Button` ocupado, `Field` obligatorio y `Modal` se cierra con Esc.
- **Archivos afectados:** `package.json`, `package-lock.json`, `vite.config.js`, `src/main.jsx` (`StrictMode`) y los nuevos `eslint.config.js`, `.prettierrc`, `.nvmrc`, `src/test/*`, `src/**/*.test.{js,jsx}` y `.github/workflows/frontend.yml`. En `src/`, solo el formato.
- **Riesgo:** bajo. El plugin de React cambia la transformación de JSX (al mismo *runtime* automático). `StrictMode` monta los efectos dos veces en desarrollo, así que hay que vigilar el `Modal` y `useLoad`.
- **Cómo verificar:** `npm run lint` sin errores (se permiten *warnings*), `npm test` en verde, `npm run build` sin errores y un tamaño de paquete similar (unos 298 kB). Pruebas de humo H1, H3, H6, H14 y H17. Comprobar que al editar un componente **no** se recarga la página.

### Fase 2 · Capa de API y autenticación

- **Objetivo:** separar el transporte, los errores, la sesión y el demo, y tener errores estructurados y un dueño único de la sesión (A-01, A-02, A-03, A-05, A-08, A-09, D-01 y Q-03).
- **Tareas:**
  1. Crear `shared/config/env.js` y cambiar el valor por defecto del demo (Q-04, según la decisión 2).
  2. Crear `shared/api/errors.js`: `ApiError` con `status`, `code`, `detail`, `fieldErrors` y `payload`, mensajes para personas, y `isNotFound()`, `isForbidden()` e `isConflict()`.
  3. Crear `shared/api/httpClient.js`: el `send` y el refresco actuales con callbacks inyectados (`getTokens`, `setTokens` y `onSessionExpired`) en lugar del evento `window`.
  4. Crear `shared/api/pagination.js` y `shared/api/files.js` (`downloadBlob` unifica las dos descargas).
  5. Crear `features/auth/session.js`, `api/authApi.js` y `AuthProvider.jsx` (`useSession()`).
  6. El demo pasa a ser un transporte alternativo cargado con `import()` dinámico detrás de `env.demoEnabled`.
  7. **Mantener `src/api.js` como fachada** que reexporta lo nuevo, para no tocar todavía las pantallas.
  8. Instalar `@tanstack/react-query` y montar `QueryClientProvider` (todavía sin usarlo).
  9. Añadir `error` a `Field` (U-09) y usar `fieldErrors` en un formulario piloto (el editor de ofertas).
- **Archivos afectados:** `src/api.js` (queda como fachada), `src/App.jsx` (usa `AuthProvider`), `src/main.jsx`, `src/ui.jsx` (`Field` y `AttachmentLink`), `src/process.jsx` (descarga del `.ics`), `src/offers.jsx` (formulario piloto) y los nuevos `shared/api/*`, `shared/config/*` y `features/auth/*`.
- **Riesgo:** medio-alto. Si el refresco o el cierre de sesión fallan, nadie puede entrar. Se mitiga con tests del cliente (concurrencia, rotación, refresco fallido y respuestas 204, blob y FormData) y probando con la imagen de Docker antes de integrar.
- **Cómo verificar:** `npm test` (tests nuevos de `httpClient` y `errors`), `npm run build` y `grep -c "fisconecta-demo" dist/assets/*.js`, que debe dar 0 si se compila con el demo desactivado. Pruebas de humo H1, H2, H4 (multipart y error de 5 MB), H8 (`.ics`), H10 (PDF), H14, H15 y H18. Probar también postular con el perfil incompleto: debe verse la lista de lo que falta, no una frase.

### Fase 3 · Router y navegación

- **Objetivo:** una tabla única de rutas con guardas por rol, *deep-linking* que funcione, filtros en la URL y el arreglo de los enlaces rotos (N-01 a N-07).
- **Tareas:**
  1. Crear `app/router.jsx` con `createBrowserRouter` (ya incluido en la versión instalada), `app/layouts/AppShell.jsx`, `AuthLayout.jsx` y `NotFoundPage.jsx`.
  2. Crear `RequireAuth` (con `state.from`) y `RequireRole`.
  3. Añadir `handle: { crumb, title }` a las rutas y actualizar `document.title`.
  4. Añadir `<ScrollRestoration/>` y mover el foco a `#contenido` al navegar.
  5. Añadir las rutas `/admin/convenios/:id` y `/admin/entrevistas/:id` (N-01).
  6. Crear `useListParams()` y aplicarlo a los 7 listados (N-03).
  7. Cargar las páginas con `lazy()` para dividir el paquete.
  8. Usar `errorElement` para 404 y 403 (A-05).
  9. Si se acepta la decisión 7, añadir la ruta comodín en Django y quitar `VITE_HASH_ROUTER`.
- **Archivos afectados:** `src/main.jsx`, `src/App.jsx` (se vacía hacia `app/`), los listados de `applications.jsx`, `process.jsx`, `dashboard.jsx` y `offers.jsx` (Empresas), los nuevos `app/*` y `shared/hooks/useListParams.js`. Opcionalmente, `FisConecta-Backend/config/production_urls.py` y el `Dockerfile`.
- **Riesgo:** medio. Todas las URL pasan por aquí. Se mitiga con una tabla de rutas probada por rol (abajo) y tests de las guardas con `createMemoryRouter`.
- **Cómo verificar:**
  - `npm test` (tests de `RequireAuth` y `RequireRole`).
  - `npm run build`: en `dist/assets/` debe haber varios fragmentos (*chunks*) y no uno solo.
  - Recorrer **cada ruta** de la sección 6.1 con tres perfiles (sin sesión, estudiante y administrador) y anotar el resultado esperado.
  - Abrir `/convenios/1` sin sesión → ingresar → debe volver a `/convenios/1`.
  - Filtrar candidatos → abrir uno → "atrás" → el filtro sigue. Recargar con filtros → se mantienen.
  - Pruebas de humo H11 (enlaces de notificación del administrador), H3, H7 y H18 (rutas profundas en producción).

### Fase 4 · Mover las pantallas por funcionalidad (y datos del servidor)

- **Objetivo:** cada pantalla en su funcionalidad, roles separados, TanStack Query en lugar de `useLoad` y `useAction`, y eliminar `useWorkspace` (E-01 a E-06, S-01 a S-04 y A-06 a A-07).
- **Orden sugerido**, de menor a mayor riesgo, con una PR por funcionalidad:
  1. `notificaciones` (incluye la campana con `refetchInterval`)
  2. `perfil`
  3. `entrevistas`
  4. `convenios` (más la propuesta, que se mueve desde `applications.jsx`)
  5. `postulaciones`
  6. `ofertas`
  7. `admin/*` (panel, gestión de ofertas, candidatos, empresas y empleabilidad)
  8. `inicio`
- **Pasos dentro de cada funcionalidad:**
  - (a) **Commit A, solo movimiento:** `git mv` y dividir en archivos sin cambiar la lógica. El archivo viejo reexporta lo movido mientras dure la transición.
  - (b) Crear `api/<feature>Api.js` con funciones con nombre.
  - (c) **Commit B:** `useQuery` y `useMutation` con claves e invalidación.
  - (d) Separar los componentes por rol (`estudiante/` y `admin/`).
  - (e) Tests de la funcionalidad con MSW: lista, detalle y una mutación con su error 422.
  - (f) Activar como `error` las reglas de límites de ESLint para esa carpeta.
- **Peticiones al backend en esta fase** (opcionales pero recomendadas, sección 5.5): `num_postulaciones` en las ofertas, `area_id` en el detalle y el estudiante en el listado de postulaciones del administrador.
- **Archivos afectados:** todo `src/*.jsx` hacia `features/*`. Al final de la fase desaparecen `dashboard.jsx`, `offers.jsx`, `applications.jsx`, `process.jsx` y `profile.jsx`.
- **Riesgo:** medio. Hay mucho volumen, pero los cambios son mecánicos. Separar el movimiento del cambio de lógica permite revisar cada parte con facilidad. Hay que coordinar con el equipo quién toca qué funcionalidad para evitar conflictos.
- **Cómo verificar:**
  - Por cada funcionalidad: `npm run lint`, `npm test` y `npm run build`, más sus pruebas de humo (notificaciones H11; perfil H4; entrevistas H8; convenios H9 y H10; postulaciones H5 y H7; ofertas H3 y H6; administración H6, H7, H12 y H13).
  - En la pestaña Network: ir de Ofertas a Detalle y volver **no** vuelve a pedir la lista; el catálogo de áreas se pide una sola vez por sesión; abrir "Gestión de ofertas" ya no lanza N peticiones de `postulaciones/?page=…`.

### Fase 5 · Componentes de UI compartidos

- **Objetivo:** que `shared/ui` tenga un componente por archivo, sin API ni dominio, accesible y con los patrones repetidos extraídos (E-06, R-01, U-08 y U-09).
- **Tareas:**
  1. Dividir `ui.jsx` en `shared/ui/*`.
  2. Crear `StatusBadge` (etiqueta del backend y color local).
  3. Crear `FormModal` y reemplazar los 9 modales.
  4. Crear `QueryState` (carga con *skeleton*, vacío, 404, 403 y error).
  5. Crear un patrón de listado (filtros, tabla o tarjetas en móvil, vacío y paginación) y aplicarlo a los 6 listados.
  6. Hacer que `Pagination` reciba `pageSize`.
  7. Usar `Timeline` también para el historial del convenio.
  8. Crear `Icon` con `aria-hidden` por defecto.
  9. Opcionalmente, crear `ConfirmDialog`.
  10. Escribir tests de cada componente.
- **Archivos afectados:** `src/ui.jsx` (desaparece), `shared/ui/*` y las pantallas que usan modales y listados.
- **Riesgo:** bajo-medio. Pueden aparecer regresiones visuales en los modales.
- **Cómo verificar:** `npm test` (tests de componentes), `npm run lint` (`shared/ui` no importa API ni features). Pruebas de humo H3, H6, H7, H10, H13, H16 y H17. Navegar solo con teclado (Tab, Shift+Tab, Esc) por un modal y un formulario.

### Fase 6 · Estilos

- **Objetivo:** tokens completos alineados con el Figma, CSS organizado junto a sus componentes, la decisión sobre Tailwind, las fuentes del diseño, el responsive del estudiante y el contraste (U-01 a U-07).
- **Tareas:**
  1. Crear `styles/tokens.css`: color, más los 43 colores sueltos convertidos en tokens, escalas de espaciado, radios y tipografía, sombras y `z-index`.
  2. Crear `styles/base.css` y `styles/layout.css`.
  3. Mover los estilos de componentes y pantallas a CSS Modules.
  4. Aplicar la decisión 3 (quitar Tailwind o adoptarlo).
  5. Cargar las fuentes del diseño (alojadas en el proyecto) y ponerlas primero en la pila.
  6. Alinear `theme-color` y el favicon.
  7. Añadir el script anti-destello del tema.
  8. Crear la vista de tarjetas de convenios para móvil.
  9. Ajustar `--dim` para el contraste.
- **Archivos afectados:** `src/styles.css` (desaparece), `styles/*`, los `*.module.css` junto a los componentes, `index.html`, `public/favicon.svg` y `tailwind.config.js` y `postcss.config.js` (según la decisión).
- **Riesgo:** medio. Las regresiones visuales son difíciles de ver sin tests visuales. Se mitiga con **capturas antes y después** de cada pantalla en 1440, 820 y 375 px, en modo claro y oscuro, comparadas a mano o con una herramienta de diferencias de imagen.
- **Cómo verificar:** comparar las capturas, revisar la puntuación de accesibilidad de Lighthouse (DevTools) en Ofertas, Perfil y Convenio, y `npm run build` (tamaño del CSS). Pruebas de humo H16 y H17. Recorrer las pantallas móviles del prototipo junto al Figma.

### Fase 7 · Quitar (o aislar) los mocks

- **Objetivo:** que el paquete de producción no contenga el demo y que las reglas no se dupliquen (D-01 a D-04 y Q-04).
- **Tareas según la decisión 2:**
  - **(a) Eliminar:** borrar `demo.js` y `signInDemo`, la barra y los botones del demo, `cv_demo`, `fillExample`, `VITE_DEMO_ONLY` y `VITE_ENABLE_DEMO`. Las demostraciones se hacen contra el backend con `cargar_portal_demo` y `preparar_cuentas_prueba`.
  - **(b) Aislar con MSW:** convertir `demoRequest` en *handlers* de MSW en `mocks/`, reutilizables en los tests, cargados solo con `VITE_ENABLE_DEMO=true`, con un botón "Reiniciar demostración" y un test que compare los `enum` de los *handlers* con `/api/schema/`.
- **Archivos afectados:** `src/demo.js` (se elimina o pasa a `mocks/`), `features/auth/*`, `app/providers.jsx`, `.env.example`, el README del frontend y el `Dockerfile`.
- **Riesgo:** bajo si la fase 2 ya aisló el demo. Medio si todavía se usa para exposiciones, porque hay que preparar la alternativa antes.
- **Cómo verificar:** `npm run build` y `grep -l "fisconecta-demo\|Andina Soft" dist/assets/*.js` sin resultados; el paquete debe ser más pequeño. Pruebas de humo H1 a H13 contra la API real y H18. Si se elige (b), también H14 con `VITE_ENABLE_DEMO=true`.

---

## 8. Riesgos y decisiones pendientes

### 8.1 Decisiones que necesito que tomes antes de empezar

| # | Pregunta | Opciones | Mi recomendación |
|---|---|---|---|
| 1 | ¿Migrar a TypeScript ahora o después? | (a) Ahora, antes de mover; (b) Después de la fase 4; (c) Nunca, con JSDoc | **(b)**. Migrar mientras se mueve todo duplica el riesgo. Mientras tanto, JSDoc y `checkJs` en un `jsconfig.json` (sin dependencias). Al migrar, generar los tipos de la API desde `/api/schema/` con `openapi-typescript` y empezar por `shared/`. |
| 2 | ¿Mantener el modo demo? | (a) Eliminarlo; (b) Aislarlo con MSW; (c) Dejarlo como está | Depende de si todavía se usa en exposiciones sin servidor. Si hay servidor (Render), **(a)**: el backend ya carga datos de demostración reales (`cargar_portal_demo`) y muestra las reglas verdaderas. Si hace falta una demo sin servidor, **(b)**. |
| 3 | ¿Tailwind sí o no? | (a) Quitarlo y usar CSS con tokens y CSS Modules; (b) Adoptarlo como sistema principal; (c) Dejarlo como está | Si el curso no lo exige, **(a)**: hoy el 95 % del estilo es CSS propio. Si el curso exige Tailwind (el README dice "React y Tailwind"), **(b)**, con los tokens en `tailwind.config.js`. |
| 4 | ¿Adoptar TanStack Query? | Sí o no (alternativa: *loaders* de React Router) | **Sí**. Es la única dependencia nueva de ejecución y resuelve el área peor calificada (Estado). |
| 5 | ¿`react-hook-form`? | Sí ahora, después o no | **Después**, solo si los formularios de oferta, perfil o convenio siguen siendo incómodos tras A-02. |
| 6 | ¿Dónde guardar los tokens? | (a) `sessionStorage` (hoy); (b) *access* en memoria y *refresh* en cookie `httpOnly` | **(a) por ahora**, documentado. **(b)** cuando haya tiempo en el backend: necesita una vista de refresco que lea la cookie, `SameSite`, CSRF y CORS con credenciales. |
| 7 | ¿`BrowserRouter` en producción? | Añadir una ruta comodín en Django o seguir con `HashRouter` | **Ruta comodín en Django** (unas 3 líneas en `production_urls.py`), para tener URLs limpias y el mismo comportamiento en desarrollo y en producción. |
| 8 | ¿Quién define las rutas de las notificaciones? | (a) El backend envía rutas del frontend (hoy); (b) El backend envía `{tipo, id}` y el frontend construye la URL | **(a) arreglando N-01** a corto plazo. **(b)** si el frontend va a cambiar de rutas a menudo. |
| 9 | ¿Cambios en el backend que necesita el frontend? | Sección 5.5: conteo de postulaciones, `area_id`, estudiante en el listado del administrador, opciones de los `choices` y enlaces de notificación | ¿Los hago yo en este repositorio cuando lleguemos a cada fase o los coordinas con quien lleva el backend? Además, `corsheaders` está en `INSTALLED_APPS`, pero **`CorsMiddleware` no está en `MIDDLEWARE`** ([settings.py:65-73](../../FisConecta-Backend/config/settings.py#L65-L73)). Si algún día el frontend se sirve desde otro dominio (`VITE_API_BASE_URL`), las peticiones fallarán. |
| 10 | ¿Fuente de verdad del diseño? | Enlace al archivo de Figma | Si me lo compartes, puedo leer sus variables (colores, tipografía, espaciado) para la fase 6 y comparar las pantallas móviles. |
| 11 | ¿Qué nivel de tests? | Unitarios e integración (Vitest y MSW) o además E2E (Playwright) | **Unitarios e integración** en estas fases. E2E después, para 3 flujos críticos: postular, convenio y cambio de estado. |
| 12 | ¿Reformatear todo con Prettier en un commit? | Sí, coordinado, o reformatear solo lo que se toque | **Sí, en un commit aparte y coordinado**: avisar al equipo para que integre sus ramas antes y registrar el commit en `.git-blame-ignore-revs`. |
| 13 | ¿Versión oficial de Node? | 20, 22 o 24 | **22**, la del Dockerfile, con `.nvmrc`. En local tienes 24, que también funciona, pero CI y Docker deben coincidir. |
| 14 | ¿Idioma de los nombres? | Hoy los componentes están en inglés (`Offers`) y los datos en español (`estado`, `oferta`) | Propongo **carpetas de funcionalidad en español** (coinciden con las apps de Django y con las URL) y **componentes y hooks en inglés** (como hoy). Lo importante es fijarlo por escrito. |

### 8.2 Riesgos del plan

| Riesgo | Probabilidad | Impacto | Mitigación |
|---|---|---|---|
| Un error en el refresco del JWT deja a todos fuera | Media | Alto | Tests de concurrencia en la fase 1 antes de tocar nada, la prueba H15 en cada fase y probar con Docker (H18) antes de integrar la fase 2. |
| Conflictos de *merge* con otros miembros del equipo durante las fases 1 y 4 | Alta | Medio | Anunciar el reformateo, una PR por funcionalidad, separar el movimiento del cambio y repartir las funcionalidades. |
| Regresiones visuales al reorganizar el CSS | Media | Medio | Capturas antes y después por pantalla y tamaño (fase 6). Hacer las fases 5 y 6 después de la 4, cuando la estructura ya es estable. |
| Divergencias entre backend y frontend en estados y etiquetas | Media | Medio | Usar `*_nombre`, centralizar las constantes y un test contra `/api/schema/` (R-01 y R-02). |
| Exposición o entrega del curso en mitad de la migración | — | Alto | Cada fase deja la aplicación funcionando. No integrar una fase a medias en la rama de la entrega. Si se usa el demo para exponer, posponer la fase 7. |
| Que el alcance crezca ("ya que estamos…") | Alta | Medio | Cada PR resuelve solo los IDs de su fase. Las ideas nuevas se anotan como hallazgos nuevos. |
| El paquete crece con las dependencias nuevas | Baja | Bajo | Solo TanStack Query (unos 13 kB comprimidos) llega al navegador. La división por rutas (fase 3) y quitar el demo (fase 7) lo compensan con creces. |
