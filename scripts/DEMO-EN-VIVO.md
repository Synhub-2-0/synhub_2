# Demo en vivo de SynHub: datos de prueba y guía

Guía para cargar los datos de la exposición con [`seed-data.py`](seed-data.py) en el entorno de **producción** (vacío) y
para recorrer todas las funciones durante la demo.

- **Exposición:** miércoles 2 de diciembre de 2026, 21:00 (hora de Lima, UTC-5).
- **Contraseña de todos los usuarios:** `demo1234`.

---

## 1. Qué crea el script

### Usuarios

| Usuario | Nombre | Desarrollo Web | Marketing Digital |
|---|---|---|---|
| `ana` | Ana Torres | **Líder** | Miembro |
| `bruno` | Bruno Díaz | – | **Líder** |
| `carla` | Carla Ríos | Miembro | *invitación pendiente* |
| `diego` | Diego Paredes | Miembro | – |
| `elena` | Elena Castro | Miembro | – |
| `fabio` | Fabio Salas | Miembro | – |
| `gina` | Gina Vargas | *invitación pendiente* | Miembro |
| `hugo` | Hugo Medina | – | Miembro |
| `ines` | Inés Rojas | – | Miembro |
| `jorge` | Jorge Campos | – | Miembro |

Cada grupo tiene 4 integrantes sin contar a su líder; Marketing Digital suma además a `ana`. Los correos son
`<usuario>@synhub.test` y todos quedan en el plan **Gratis**.

### Grupos y tareas

| | Desarrollo Web | Marketing Digital |
|---|---|---|
| Tareas | 21 (se ve la paginación: 20 por página) | 16 |
| Entregas por validar | Endpoint de autenticación (diego), Pruebas de regresión (elena) | Informe de analítica (**ana**), Campaña de lanzamiento (gina) |
| Modificación pendiente | Optimizar consultas lentas (fabio) | Video promocional (jorge) |
| Vencidas (avisos en Validaciones) | Documentar la API, Página de preguntas frecuentes, Auditoría de rendimiento | Landing de campaña, Concurso en Instagram |
| Vence la noche de la demo | Revisar logs de producción (fabio), 3 dic 00:00 | Publicaciones de redes (hugo), 2 dic 23:00 |
| En espera | Migración de esquema | Encuesta a clientes |
| Sin clasificación (para la IA) | Optimizar consultas lentas | Estrategia de influencers |

También hay tareas completadas, terminadas (con su entrega aprobada), rechazadas una o dos veces y reagendadas, que
alimentan las métricas.

### Imágenes (sin derechos)

- **Avatares:** DiceBear, estilo *Notionists*, licencia **CC0 1.0** (dominio público). El servicio web de DiceBear es
  gratuito para uso no comercial; si SynHub se usara comercialmente, habría que descargar los SVG y servirlos desde la app.
- **Fotos de grupo:** Unsplash, con la licencia de Unsplash: uso gratuito, también comercial, sin atribución obligatoria.
  - Desarrollo Web: laptop con código, de Christopher Gower (`photo-1498050108023-c5249f4df085`).
  - Marketing Digital: "Marketing Strategy", de Campaign Creators (`photo-1533750349088-cd871a92f312`).

---

## 2. Consideraciones para producción

### Antes de correrlo

1. **Python 3** (solo biblioteca estándar; no hay que instalar nada). En Windows sirve `py` o `python`.
2. **La URL de la API de producción:** el dominio de CloudFront o el que use la web, seguido de `/api/v1`. CloudFront
   reenvía `/api/*` al backend.
3. **Verificar que el backend responde:** `https://<dominio>/actuator/health` debe devolver `{"status":"UP"}`.

### Cuándo correrlo

Las fechas límite **no** se cuentan desde la hora en que se corre el script, sino desde `DEMO_AT` (2 de diciembre de 2026,
21:00 de Lima). Por eso puede correrse días antes:

| Tarea vencida | Vence |
|---|---|
| Página de preguntas frecuentes | 29 nov, 21:00 |
| Concurso en Instagram | 30 nov, 09:00 |
| Documentar la API | 30 nov, 21:00 |
| Auditoría de rendimiento | 1 dic, 15:00 |
| Landing de campaña | 1 dic, 21:00 |

- **Recomendado:** el 1 de diciembre o la mañana del 2 de diciembre. Así hay tiempo de revisar todo y corregir.
- El planificador del backend revisa cada 60 s y vence las tareas cuya fecha pasó. Para eso, el backend de producción
  tiene que estar encendido; si estuvo apagado, las vence al minuto de volver a levantarse.
- Si se corre **después** de las 21:00 del 2 de diciembre, el script cuenta desde el momento en que se corre.
- Si cambia la fecha o la hora de la exposición, ajusta la constante `DEMO_AT` al inicio de `seed-data.py`.

### Seguridad de los datos

- **No reutiliza usuarios ajenos.** Si un nombre de usuario o un correo ya existe y no entra con `demo1234`, el script se
  detiene sin modificar nada. En ese caso, cambia los nombres en `USERS`.
- **Se puede volver a correr.** Reconoce los usuarios, grupos y tareas que creó antes (las tareas, por título dentro de
  su grupo) y no duplica nada.
- **El paso SQL de métricas solo toca las tareas de los dos grupos de la demo.**

### Historial de métricas (paso opcional con `psql`)

La API cierra las tareas segundos después de crearlas, así que el "cierre promedio" saldría en 0 días. El último paso
del script corrige eso con SQL directo en la base de datos, usando `psql`.

- Lee la conexión de las variables `DATABASE_URL`, `DATABASE_USERNAME` y `DATABASE_PASSWORD` del entorno o, si faltan,
  del `.env` de la raíz del repo. **Ojo:** el `.env` local apunta a la base local, no a la de producción.
- Contra producción, lo normal es que la base (RDS) no sea accesible desde tu PC. Entonces el script muestra
  `! Historial de métricas omitido` o `! Historial de métricas falló` y **todo lo demás queda cargado igual**. La única
  diferencia es que el cierre promedio sale cerca de 0 días.
- Si tienes acceso a la base de producción (túnel, bastión o la IP autorizada en el *security group*), define las
  variables solo en esa terminal, sin escribirlas en el `.env` ni en el repo:

  ```powershell
  $env:DATABASE_URL = "jdbc:postgresql://<host-rds>:5432/<base>"
  $env:DATABASE_USERNAME = "<usuario>"
  $env:DATABASE_PASSWORD = "<contraseña>"
  python scripts/seed-data.py https://<dominio>/api/v1
  ```

### Funciones que dependen de servicios externos

- **IA (clasificar tareas e informe del grupo):** usa Amazon Bedrock. Si en producción faltan credenciales o permisos,
  responde 503 y la web muestra el error sin bloquear lo demás. Pruébala antes de la demo.
- **Imágenes:** se cargan desde `api.dicebear.com` e `images.unsplash.com`, así que la sala necesita internet. Si no
  cargan, la web muestra una imagen por defecto o el nombre.

### Después de la demo

No hay un endpoint para borrar usuarios. Para limpiar, cada líder puede borrar su grupo desde la web
(`DELETE /groups/{id}`; el borrado es lógico). Los usuarios de la demo quedan registrados, sin grupos.

---

## 3. Cómo correrlo

Desde la raíz del repositorio:

```powershell
# 1. (Opcional) Ensayo en local, con el backend levantado
.\scripts\run-backend.ps1
python scripts/seed-data.py

# 2. Producción
python scripts/seed-data.py https://<dominio>/api/v1
```

Al terminar, el script imprime un resumen. Revisa que diga:

- `usuario creado:` para los 10 usuarios (o `usuario ya existe: … (de una corrida anterior de la demo)` si se repite).
- `tareas Desarrollo Web: 21 nuevas` y `tareas Marketing Digital: 16 nuevas`.
- Validaciones pendientes: `{'MODIFICATION': 1, 'SUBMISSION': 2}` en cada grupo (más los avisos `EXPIRED` cuando las
  tareas vencidas ya hayan vencido).
- Ninguna línea que empiece con `!`, salvo la del historial de métricas si no hay acceso a la base.

### Comprobación antes de la exposición (2 dic, ~20:00)

1. Entra como `ana` y abre **Validaciones** (`/validations`): deben aparecer 2 entregas, 1 modificación y 3 vencidas.
2. Entra como `bruno`: 2 entregas, 1 modificación y 2 vencidas.
3. Abre el detalle de cada grupo y confirma que se ven la foto, los integrantes con avatar y las métricas.
4. Prueba una vez "Sugerir con IA" en una tarea nueva y el informe del grupo.

---

## 4. Guion sugerido para la demo

Abre dos ventanas (una normal y una de incógnito) para tener al líder y a un miembro a la vez.

| # | Quién | Dónde | Qué mostrar |
|---|---|---|---|
| 1 | Nuevo usuario | `/auth/sign-up` | Registro (opcional: crear una cuenta en vivo). |
| 2 | `ana` | `/auth/sign-in`, `/home` | Inicio de sesión y panel. |
| 3 | `ana` | `/groups/leader` | Grupo que lidera (Desarrollo Web), con su código para unirse. |
| 4 | `ana` | `/groups/:id` | Detalle: integrantes, invitación pendiente a `gina` y métricas: estados, reagendados, cumplimiento de plazos (cierre promedio) y productividad por integrante (carla es la más rápida, diego la más lenta). |
| 5 | `ana` | `/tasks/leader` | Tablero con todos los estados y paginación (21 tareas). Informe del grupo con IA. |
| 6 | `ana` | `/tasks/create` | Crear una tarea y usar **Sugerir con IA** para clasificarla. |
| 7 | `ana` | `/validations` | **Aprobar** la entrega de diego y **rechazar** la de elena (vuelve a En progreso, +1 reagendado). |
| 8 | `ana` | `/validations` | Modificación de fabio: **editar la tarea** (la aprueba) o **denegarla**. |
| 9 | `ana` | `/validations` | Tarea vencida: **Reanudar** con una nueva fecha límite. |
| 10 | `carla` | `/tasks/member` | Mis tareas: **entregar** "Maquetar página de inicio" y **pedir una modificación** de "Formulario de registro". |
| 11 | `ana` | `/validations` | Aparecen las solicitudes de carla en vivo. |
| 12 | `gina` | `/groups/member` | **Aceptar** la invitación a Desarrollo Web (o rechazarla). |
| 13 | `ana` | `/groups/member`, `/tasks/member` | La otra cara de `ana`: miembro de Marketing Digital, con su entrega pendiente de "Informe de analítica" y "Calendario de contenidos" por entregar. |
| 14 | `bruno` | `/validations` | Revisar la entrega de `ana` como su líder. |
| 15 | `ana` | `/groups/leader` | Crear 2 grupos más: el tercero supera el plan Gratis (2 grupos) y lleva a **Mi plan** (`/subscription`) para subir a Pro. |
| 16 | Cualquiera | `/recorrido` | Video del recorrido guiado. |

**Si algo sale mal en vivo:**

- Una validación ya revisada no se puede volver a revisar. Usa la del otro grupo (`bruno`) o pide una nueva entrega con
  otro miembro.
- Si se gastaron las validaciones en un ensayo, volver a correr el script **no** las recrea: solo completa lo que falte.
  Para tener otra tanda, crea tareas nuevas en vivo y entrégalas con un miembro.
