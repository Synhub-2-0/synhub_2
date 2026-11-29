"""Datos de prueba de SynHub para una demo en vivo, cargados solo por la API REST.

Con el backend levantado (por ejemplo `.\\scripts\\run-backend.ps1`):

    python scripts/seed-data.py [URL_BASE]      # por defecto http://localhost:8080/api/v1

Pensado para un entorno vacío (por ejemplo producción): crea usuarios nuevos y no toca datos ajenos. Si un nombre de
usuario o correo ya existe y no entra con la contraseña de la demo, se detiene en lugar de reutilizarlo. Volver a
correrlo es seguro: reutiliza lo que creó una corrida anterior (las tareas se buscan por título dentro del grupo).
Solo usa la biblioteca estándar.

    python scripts/seed-data.py https://<dominio>/api/v1      # contra producción

Imágenes sin derechos: avatares de DiceBear, estilo Notionists (CC0 1.0, dominio público), y fotos de grupo de Unsplash
(licencia Unsplash: uso libre, también comercial, sin atribución obligatoria).

Usuarios: todos con la contraseña  demo1234  (solo minúsculas y números, fácil de escribir a mano).

    usuario   nombre            Desarrollo Web   Marketing Digital
    ana       Ana Torres        LÍDER            miembro          -> lidera un grupo y es integrante del otro
    bruno     Bruno Díaz        -                LÍDER
    carla     Carla Ríos        miembro          -
    diego     Diego Paredes     miembro          -
    elena     Elena Castro      miembro          -
    fabio     Fabio Salas       miembro          -
    gina      Gina Vargas       -                miembro
    hugo      Hugo Medina       -                miembro
    ines      Inés Rojas        -                miembro
    jorge     Jorge Campos      -                miembro

Cada grupo tiene 4 integrantes sin contar a su líder (Marketing Digital suma además a `ana`).

Invitaciones pendientes (para aceptar o rechazar en vivo):  gina -> Desarrollo Web,  carla -> Marketing Digital.

Estados de las tareas (cada grupo los trae todos):

    progress      En progreso: el integrante puede entregarla o pedir una modificación en vivo
    hold          En espera (el líder la reanuda)
    completed     Completada por el líder, sin entrega
    submitted     Entrega PENDING -> aparece en Validaciones (aprobar / rechazar)
    approved      Entrega aprobada -> DONE           rejected   Entrega rechazada -> vuelve a En progreso (+1 reagendado)
    modification  Solicitud de modificación PENDING (tarea en espera): el líder la edita o la deniega en Validaciones
    modification_denied  Modificación denegada -> vuelve a En progreso
    expired       Fecha límite pasada: el planificador la vence en <= 60 s y crea su aviso EXPIRED en Validaciones
                  (el líder la reanuda con una nueva fecha)
    rejected_approved / rejected_twice   Rechazada una o dos veces y aprobada después -> DONE (historial)

Validaciones activas al terminar (y tras <= 60 s, las vencidas):
    Desarrollo Web (ana):      2 entregas, 1 modificación, 3 vencidas
    Marketing Digital (bruno): 2 entregas (una de ana), 1 modificación, 2 vencidas

Fechas límite: se cuentan desde DEMO_AT (exposición: 2 de diciembre de 2026, 21:00 de Lima), no desde la corrida.
Las tareas "expired" quedan vencidas antes de la demo y las que "vencen hoy" vencen 2-3 h después de las 21:00. Si se
corre el mismo día, conviene hacerlo antes de la hora de inicio para que ninguna fecha "futura" ya esté vencida.

"Desarrollo Web" tiene 21 tareas para mostrar la paginación del tablero (20 por página). Una tarea sin clasificación en
cada grupo permite mostrar la clasificación con IA al editarla.

Métricas: el último paso (seed_metrics_history) retrocede por SQL (`psql`, credenciales DATABASE_* del entorno o del
`.env` de la raíz) la creación y el tiempo activo de las tareas cerradas y vencidas, para que el "cierre promedio" no
salga en 0 días. Cada integrante tiene un ritmo distinto (MEMBER_PACE) para comparar perfiles en la productividad
individual. Si no hay `psql`, el paso se salta y lo avisa.

Planes: ambos líderes quedan en Gratis (2 grupos activos). Para mostrar el límite del plan en vivo, `ana` crea dos
grupos más: el tercero pide subir de plan (pantalla "Mi plan").
"""
import glob
import http.cookiejar
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone

sys.stdout.reconfigure(encoding='utf-8')

BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8080/api/v1'
PASSWORD = 'demo1234'

# Hora de la exposición (Lima, UTC-5). Las fechas límite de TASKS se cuentan desde aquí, así el script puede correrse
# días antes: lo que deba estar vencido lo vence el planificador antes de la demo y lo que "vence hoy" vence en la noche.
# Si esa hora ya pasó, se cuenta desde el momento en que se corre.
DEMO_AT = datetime(2026, 12, 2, 21, 0, tzinfo=timezone(timedelta(hours=-5)))

USERS = [
    ('ana', 'Ana', 'Torres'),
    ('bruno', 'Bruno', 'Díaz'),
    ('carla', 'Carla', 'Ríos'),
    ('diego', 'Diego', 'Paredes'),
    ('elena', 'Elena', 'Castro'),
    ('fabio', 'Fabio', 'Salas'),
    ('gina', 'Gina', 'Vargas'),
    ('hugo', 'Hugo', 'Medina'),
    ('ines', 'Inés', 'Rojas'),
    ('jorge', 'Jorge', 'Campos'),
]


def avatar_url(username):
    """Avatar ilustrado de DiceBear, estilo Notionists (CC0 1.0, dominio público): siempre el mismo para cada usuario."""
    return f'https://api.dicebear.com/9.x/notionists/svg?seed=synhub-{username}'


# Fotos de Unsplash (licencia Unsplash: uso libre, también comercial, sin atribución obligatoria).
UNSPLASH = 'https://images.unsplash.com/photo-{}?auto=format&fit=crop&w=900&q=80'

# (nombre, descripción, líder, miembros, imagen)
GROUPS = [
    ('Desarrollo Web', 'Equipo del portal web: frontend, backend y despliegue.',
     'ana', ['carla', 'diego', 'elena', 'fabio'],
     UNSPLASH.format('1498050108023-c5249f4df085')),  # laptop con código, Christopher Gower
    ('Marketing Digital', 'Campañas, redes sociales y analítica de la marca.',
     'bruno', ['gina', 'hugo', 'ines', 'jorge', 'ana'],
     UNSPLASH.format('1533750349088-cd871a92f312')),  # "Marketing Strategy", Campaign Creators
]

# Invitaciones pendientes: (grupo, quién invita, a quién).
INVITATIONS = [
    ('Desarrollo Web', 'ana', 'gina'),
    ('Marketing Digital', 'bruno', 'carla'),
]

# (título, descripción, asignado, horas hasta el vencimiento, clasificación, estado)
# clasificación = (dificultad, contexto, urgencia, etiquetas) o None
TASKS = {
    'Desarrollo Web': [
        # Tareas activas
        ('Maquetar página de inicio', 'Landing con hero, beneficios y llamada a la acción.', 'carla', 72, (2, 'FRONTEND', 'MEDIUM', 'UI, Landing'), 'progress'),
        ('Formulario de registro', 'Validaciones en vivo y mensajes de error claros.', 'carla', 96, (2, 'FRONTEND', 'LOW', 'UI, Formularios'), 'progress'),
        ('Endpoint de autenticación', 'Inicio de sesión con cookie HttpOnly y refresco.', 'diego', 48, (4, 'BACKEND', 'HIGH', 'API, Seguridad'), 'submitted'),
        ('Pruebas de regresión', 'Suite E2E de los flujos críticos.', 'elena', 60, (2, 'QA', 'MEDIUM', 'Testing'), 'submitted'),
        ('Optimizar consultas lentas', 'Revisar los índices de las tablas más grandes.', 'fabio', 30, None, 'modification'),
        ('Migración de esquema', 'Agregar columnas de auditoría con Flyway.', 'diego', 120, (3, 'DATABASE', 'MEDIUM', 'Flyway'), 'hold'),
        ('Configurar pipeline CI', 'Compilar, probar y publicar en cada merge.', 'elena', 24, (3, 'CLOUD', 'HIGH', 'CI/CD'), 'completed'),
        ('Refactor del carrito', 'Separar la lógica de precios del controlador.', 'fabio', 80, (4, 'BACKEND', 'MEDIUM', 'Refactor'), 'rejected'),
        ('Internacionalizar textos', 'Extraer los textos a archivos de idioma.', 'carla', 84, (3, 'FRONTEND', 'LOW', 'i18n'), 'modification_denied'),
        ('Documentar la API', 'Describir los endpoints públicos en Swagger.', 'elena', -48, (1, 'DOCS', 'LOW', 'Docs'), 'expired'),
        ('Revisar logs de producción', 'Buscar errores 500 de las últimas 24 horas.', 'fabio', 3, (2, 'CLOUD', 'HIGH', 'Monitoreo'), 'progress'),
        # Historial (métricas)
        ('Diseñar esquema de base de datos', 'Modelo entidad-relación del portal.', 'diego', 200, (4, 'DATABASE', 'HIGH', 'Modelado'), 'rejected_twice'),
        ('Configurar entorno de staging', 'Servidor de pruebas con datos anonimizados.', 'elena', 220, (3, 'CLOUD', 'MEDIUM', 'DevOps'), 'approved'),
        ('Formulario de contacto', 'Validaciones y envío por correo.', 'carla', 180, (1, 'FRONTEND', 'LOW', 'UI'), 'approved'),
        ('Integrar pasarela de pagos', 'Cobros con tarjeta y webhooks de confirmación.', 'fabio', 260, (5, 'BACKEND', 'HIGH', 'Pagos'), 'rejected_approved'),
        ('Corregir bugs del sprint 3', 'Cerrar los bugs abiertos del último sprint.', 'carla', 150, (2, 'QA', 'MEDIUM', 'Bugs'), 'approved'),
        ('Guía de estilos CSS', 'Variables, espaciados y convenciones de clases.', 'elena', 170, (2, 'DOCS', 'LOW', 'CSS'), 'approved'),
        ('Pruebas de carga', 'Simular 500 usuarios concurrentes en el checkout.', 'diego', 190, (3, 'QA', 'MEDIUM', 'Rendimiento'), 'approved'),
        ('Configurar dominio y SSL', 'DNS, certificado y redirección a HTTPS.', 'fabio', 140, (2, 'CLOUD', 'MEDIUM', 'Infraestructura'), 'approved'),
        ('Página de preguntas frecuentes', 'Sección FAQ con buscador.', 'diego', -72, (1, 'FRONTEND', 'LOW', 'Contenido'), 'expired'),
        ('Auditoría de rendimiento', 'Lighthouse y tiempos de respuesta de la API.', 'fabio', -30, (3, 'QA', 'MEDIUM', 'Rendimiento'), 'expired'),
    ],
    'Marketing Digital': [
        # Tareas activas
        ('Calendario de contenidos', 'Plan editorial del mes para todas las redes.', 'ana', 72, (2, 'GENERAL', 'LOW', 'Planificación'), 'progress'),
        ('Informe de analítica', 'Resumen de métricas de tráfico y conversión.', 'ana', 96, (3, 'DATABASE', 'MEDIUM', 'Analítica'), 'submitted'),
        ('Campaña de lanzamiento', 'Piezas gráficas y textos del lanzamiento.', 'gina', 48, (3, 'DESIGN', 'HIGH', 'Campaña, Diseño'), 'submitted'),
        ('Publicaciones de redes', 'Programar las publicaciones de hoy.', 'hugo', 2, (1, 'GENERAL', 'HIGH', 'Social'), 'progress'),
        ('Estrategia de influencers', 'Seleccionar perfiles y proponer colaboraciones.', 'ines', 72, None, 'progress'),
        ('Video promocional', 'Guion y edición de un video de 30 segundos.', 'jorge', 90, (4, 'DESIGN', 'HIGH', 'Video'), 'modification'),
        ('Encuesta a clientes', 'Medir satisfacción con el nuevo servicio.', 'hugo', 100, (2, 'GENERAL', 'MEDIUM', 'Encuesta'), 'hold'),
        ('Newsletter mensual', 'Novedades del mes y promociones.', 'gina', 60, (2, 'DESIGN', 'MEDIUM', 'Email'), 'rejected'),
        ('Guía de estilo de marca', 'Tono de voz, colores y tipografías.', 'ines', 120, (2, 'DOCS', 'LOW', 'Marca'), 'approved'),
        ('Landing de campaña', 'Página de captación para la campaña de verano.', 'jorge', -24, (3, 'FRONTEND', 'HIGH', 'Landing'), 'expired'),
        # Historial (métricas)
        ('Campaña de email', 'Secuencia de bienvenida para nuevos suscriptores.', 'gina', 200, (2, 'DESIGN', 'MEDIUM', 'Email'), 'approved'),
        ('Reporte trimestral de marca', 'Alcance, interacción y sentimiento del trimestre.', 'ana', 240, (3, 'GENERAL', 'MEDIUM', 'Reporte'), 'rejected_approved'),
        ('SEO on-page', 'Títulos, metadescripciones y enlaces internos.', 'ines', 170, (2, 'FRONTEND', 'LOW', 'SEO'), 'approved'),
        ('Banners para redes', 'Set de banners para Facebook e Instagram.', 'hugo', 210, (2, 'DESIGN', 'MEDIUM', 'Diseño'), 'rejected_twice'),
        ('Brief para la agencia', 'Objetivos, público y entregables de la campaña.', 'ines', 160, (1, 'DOCS', 'MEDIUM', 'Agencia'), 'approved'),
        ('Concurso en Instagram', 'Bases, premios y publicación del concurso.', 'jorge', -60, (2, 'GENERAL', 'MEDIUM', 'Social'), 'expired'),
    ],
}

# Ritmo de cada integrante (multiplica los días activos de sus tareas cerradas): menor es más rápido.
MEMBER_PACE = {'carla': 0.6, 'ines': 0.7, 'gina': 0.8, 'elena': 0.9, 'ana': 1.0, 'bruno': 1.0,
               'jorge': 1.1, 'fabio': 1.2, 'hugo': 1.4, 'diego': 1.6}


class Client:
    def __init__(self, username):
        self.username = username
        self.id = None
        self.opener = urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))

    def call(self, method, path, body=None):
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(BASE + path, data=data, method=method,
                                     headers={'Content-Type': 'application/json'})
        try:
            with self.opener.open(req) as r:
                raw = r.read().decode()
                return r.status, (json.loads(raw) if raw else None)
        except urllib.error.HTTPError as e:
            raw = e.read().decode()
            try:
                return e.code, json.loads(raw)
            except ValueError:
                return e.code, raw

    def sign_in(self):
        status, body = self.call('POST', '/authentication/sign-in',
                                 {'username': self.username, 'password': PASSWORD})
        if status != 200:
            sys.exit(f'No se pudo iniciar sesión como {self.username}: {status} {body}')
        self.id = body['id']


REQUEST_STATES = ('submitted', 'approved', 'rejected', 'rejected_approved', 'rejected_twice',
                  'modification', 'modification_denied')
# Revisiones que recibe cada entrega sucesiva, por estado: un rechazo vuelve la tarea a En progreso (+1 reagendado).
SUBMISSION_REVIEWS = {
    'submitted': [None],
    'approved': ['APPROVED'],
    'rejected': ['REJECTED'],
    'rejected_approved': ['REJECTED', 'APPROVED'],
    'rejected_twice': ['REJECTED', 'REJECTED', 'APPROVED'],
}


def ok(status):
    return status in (200, 201, 204)


def leader_of(clients, group_name):
    return clients[next(g[2] for g in GROUPS if g[0] == group_name)]


def seed_users(clients):
    for username, name, surname in USERS:
        c = Client(username)
        status, body = c.call('POST', '/authentication/sign-up', {
            'username': username, 'name': name, 'surname': surname,
            'email': f'{username}@synhub.test', 'password': PASSWORD, 'imgUrl': avatar_url(username)})
        if ok(status):
            print(f'usuario creado:    {username}')
        elif status == 409:
            # Solo se reutiliza si es de una corrida anterior de este script (entra con PASSWORD); si el usuario o el
            # correo son de otra persona, el script se detiene sin tocar nada para no mezclar datos.
            if c.call('POST', '/authentication/sign-in', {'username': username, 'password': PASSWORD})[0] != 200:
                sys.exit(f'El usuario o el correo de "{username}" ya existen y no son de la demo: no se reutilizan. '
                         'Cambia los nombres de USERS y vuelve a correr el script.')
            print(f'usuario ya existe: {username} (de una corrida anterior de la demo)')
        else:
            sys.exit(f'Registro de {username} falló: {status} {body}')
        clients[username] = c
    for c in clients.values():
        c.sign_in()


def seed_groups(clients):
    groups = {}
    for name, description, leader, members, img_url in GROUPS:
        lc = clients[leader]
        _, led = lc.call('GET', '/groups/user/role?groupRole=GROUP_LEADER')
        group = next((g for g in (led or []) if g['name'] == name), None)
        if group:
            print(f'grupo ya existe:   {name} (líder {leader})')
        else:
            status, group = lc.call('POST', '/groups', {'name': name, 'description': description, 'imgUrl': img_url})
            if not ok(status):
                sys.exit(f'Crear grupo {name} falló: {status} {group}')
            print(f'grupo creado:      {name} (líder {leader}, código {group["code"]})')
        groups[name] = group
        for m in members:
            status, body = clients[m].call('POST', '/groups/join', {'code': group['code']})
            if ok(status):
                print(f'  + {m} se unió a {name}')
            elif status != 409:
                sys.exit(f'{m} no pudo unirse a {name}: {status} {body}')
    return groups


def seed_invitations(clients, groups):
    for group_name, inviter, invited in INVITATIONS:
        status, body = clients[inviter].call(
            'POST', '/invitations', {'userId': clients[invited].id, 'groupId': groups[group_name]['id']})
        if ok(status):
            print(f'invitación:        {invited} -> {group_name}')
        elif status != 409:
            print(f'  ! invitación {invited} -> {group_name}: {status} {body}')


def apply_state(clients, leader, assignee, task, state):
    """Lleva la tarea (recién creada, EN PROGRESO) al estado pedido usando solo la API."""
    tid = task['id']
    member = clients[assignee]
    # Solo el líder cambia estados. El integrante entrega con POST /requests y el backend completa la tarea.
    if state == 'hold':
        leader.call('PUT', f'/tasks/{tid}/status?status=ON_HOLD')
    elif state == 'completed':
        leader.call('PUT', f'/tasks/{tid}/status?status=COMPLETED')
    elif state in SUBMISSION_REVIEWS:
        for attempt, verdict in enumerate(SUBMISSION_REVIEWS[state]):
            text = 'Entrega lista para revisión.' if attempt == 0 else 'Corregí lo observado, va de nuevo.'
            status, req = member.call('POST', '/requests',
                                      {'taskId': tid, 'description': text, 'requestType': 'SUBMISSION'})
            if not ok(status):
                print(f'  ! entrega de "{task["title"]}": {status} {req}')
                return
            if verdict is None:
                return
            status, body = leader.call('PUT', f'/requests/{req["id"]}/status/{verdict}')
            if not ok(status):
                print(f'  ! revisión de "{task["title"]}": {status} {body}')
                return
    elif state in ('modification', 'modification_denied'):
        # El backend deja la tarea en espera (su reloj se detiene) hasta que el líder la edite o la deniegue.
        status, req = member.call('POST', '/requests',
                                  {'taskId': tid, 'description': 'Necesito más tiempo: el alcance creció.', 'requestType': 'MODIFICATION'})
        if not ok(status):
            print(f'  ! modificación de "{task["title"]}": {status} {req}')
            return
        if state == 'modification_denied':
            status, body = leader.call('PUT', f'/requests/{req["id"]}/status/REJECTED')  # la tarea vuelve a En progreso
            if not ok(status):
                print(f'  ! denegar la modificación de "{task["title"]}": {status} {body}')


def seed_tasks(clients, groups):
    now = max(datetime.now(timezone.utc), DEMO_AT)
    for group_name, tasks in TASKS.items():
        group = groups[group_name]
        leader = leader_of(clients, group_name)
        _, existing = leader.call('GET', f'/tasks/group/{group["id"]}')
        known = {t['title']: t for t in (existing or [])}
        created = 0
        for title, description, assignee, hours, cls, state in tasks:
            if title in known:
                # Reintento: si le faltó su entrega o solicitud (p. ej. una corrida anterior falló), se completa.
                if state in REQUEST_STATES:
                    _, reqs = leader.call('GET', f'/requests/task?taskId={known[title]["id"]}')
                    if not reqs:
                        apply_state(clients, leader, assignee, known[title], state)
                continue
            body = {'title': title, 'description': description,
                    'dueDate': (now + timedelta(hours=hours)).isoformat(),
                    'userId': clients[assignee].id, 'groupId': group['id']}
            if cls:
                body.update(difficulty=cls[0], context=cls[1], urgency=cls[2], labels=cls[3])
            status, task = leader.call('POST', '/tasks', body)
            if not ok(status):
                print(f'  ! tarea "{title}" en {group_name}: {status} {task}')
                continue
            apply_state(clients, leader, assignee, task, state)
            created += 1
        print(f'tareas {group_name}: {created} nuevas, {len(known)} ya existían')


def database_settings():
    """DATABASE_URL/USERNAME/PASSWORD del entorno o, si faltan, del `.env` de la raíz del repo (como run-backend.ps1)."""
    values = {}
    env_file = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), '.env')
    if os.path.exists(env_file):
        with open(env_file, encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    key, value = line.split('=', 1)
                    values[key.strip()] = value.strip().strip('"')
    get = lambda key, default: os.environ.get(key) or values.get(key) or default
    url = get('DATABASE_URL', 'jdbc:postgresql://localhost:5432/postgres')
    m = re.match(r'jdbc:postgresql://([^:/]+)(?::(\d+))?/([^?]+)', url)
    if not m:
        return None
    return {'host': m.group(1), 'port': m.group(2) or '5432', 'db': m.group(3),
            'user': get('DATABASE_USERNAME', 'postgres'), 'password': get('DATABASE_PASSWORD', 'admin')}


def find_psql():
    found = shutil.which('psql')
    if found:
        return found
    candidates = sorted(glob.glob(r'C:\Program Files\PostgreSQL\*\bin\psql.exe'))
    return candidates[-1] if candidates else None


def seed_metrics_history(groups):
    """Retrocede en el tiempo las tareas cerradas y vencidas para que las métricas de plazos tengan valores reales.

    Solo toca las tareas de los grupos de la demo (nunca las de otros usuarios de la base) y solo las filas que aún no se
    retrocedieron (tiempo activo < 1 h o creadas después de su fecha límite): es idempotente.
    - DONE/COMPLETED: días activos = (dificultad * 0.9 + id % 4 * 0.4) * ritmo del integrante; cerradas hace 1-9 días.
    - Fecha límite pasada: creadas 3-7 días antes de vencer. Si ya están EXPIRED, el tiempo activo cubre hasta la fecha
      límite; si el planificador aún no las venció, su reloj arranca en la creación y él lo cierra al vencerlas."""
    psql, db = find_psql(), database_settings()
    if not psql or not db:
        print('\n! Historial de métricas omitido: no se encontró psql o DATABASE_URL no es de PostgreSQL.')
        return
    pace = ', '.join(f"('{u}', {p})" for u, p in MEMBER_PACE.items())
    group_ids = ', '.join(str(int(g['id'])) for g in groups.values())
    # Solo las tareas de los grupos de la demo.
    demo = f'profile_id in (select id from group_profiles where group_id in ({group_ids}))'
    sql = f"""
with pace(username, factor) as (values {pace}),
closed as (
    select t.id,
           (coalesce(t.difficulty, 2) * 0.9 + (t.id % 4) * 0.4) * coalesce(pace.factor, 1) as active_days,
           ((t.id % 9) + 1)::int as closed_days_ago
    from tasks t
    join group_profiles gp on gp.id = t.profile_id
    join users u on u.id = gp.user_id
    left join pace on pace.username = u.username
    where gp.group_id in ({group_ids}) and t.status in ('DONE', 'COMPLETED') and t.time_passed < 3600000)
update tasks t
set time_passed = (c.active_days * 86400000)::bigint,
    created_at  = now() - make_interval(secs => (c.active_days + c.closed_days_ago) * 86400),
    updated_at  = now() - make_interval(days => c.closed_days_ago)
from closed c where c.id = t.id;

update tasks
set created_at = due_date - make_interval(days => 3 + (id % 5)::int)
where {demo} and due_date < now() and created_at > due_date;

update tasks
set time_passed = extract(epoch from (due_date - created_at))::bigint * 1000
where {demo} and status = 'EXPIRED' and time_passed < 3600000;

update tasks
set active_since = created_at
where {demo} and status = 'IN_PROGRESS' and due_date < now() and active_since > due_date;

select count(*) filter (where status in ('DONE', 'COMPLETED')) || ' cerradas, '
       || count(*) filter (where due_date < now() and status <> 'DONE') || ' vencidas o por vencer'
from tasks where deleted_at is null and {demo};
"""
    env = dict(os.environ, PGPASSWORD=db['password'], PGCLIENTENCODING='UTF8', LC_MESSAGES='C')
    result = subprocess.run(
        [psql, '-h', db['host'], '-p', db['port'], '-U', db['user'], '-d', db['db'], '-w', '-q', '-t', '-A',
         '-v', 'ON_ERROR_STOP=1'],
        input=sql, text=True, capture_output=True, env=env, encoding='utf-8', errors='replace')
    if result.returncode != 0:
        print(f'\n! Historial de métricas falló: {result.stderr.strip()}')
        return
    print(f'\nhistorial de métricas: {result.stdout.strip()} (base {db["db"]})')


def summary(clients, groups):
    print('\nResumen por usuario:')
    for username, c in clients.items():
        _, led = c.call('GET', '/groups/user/role?groupRole=GROUP_LEADER')
        _, mem = c.call('GET', '/groups/user/role?groupRole=GROUP_MEMBER')
        _, plan = c.call('GET', '/subscriptions/me')
        plan_name = plan.get('planName', '?') if isinstance(plan, dict) else '?'
        print(f'  {username:6} plan {plan_name:6} líder de {[g["name"] for g in led or []]}'
              f'  miembro de {[g["name"] for g in mem or []]}')
    print('\nTareas por grupo y estado:')
    for name, group in groups.items():
        _, tasks = leader_of(clients, name).call('GET', f'/tasks/group/{group["id"]}')
        counts = {}
        for t in tasks or []:
            counts[t['status']] = counts.get(t['status'], 0) + 1
        print(f'  {name:18} {len(tasks or []):2} tareas  {counts}')
    print('\nValidaciones pendientes por grupo (bandeja del líder):')
    for name, group in groups.items():
        _, pending = leader_of(clients, name).call('GET', f'/requests/group?groupId={group["id"]}&status=PENDING')
        counts = {}
        for r in pending or []:
            counts[r['requestType']] = counts.get(r['requestType'], 0) + 1
        print(f'  {name:18} {counts or "-"}')
    print('\nLas tareas vencidas pasan a EXPIRED (y aparecen en Validaciones) en <= 60 s: lo hace el planificador.')
    print(f'\nCredenciales: usuarios {", ".join(u[0] for u in USERS)}  ·  contraseña {PASSWORD}')
    print('  líder de Desarrollo Web y miembro de Marketing Digital: ana  ·  líder de Marketing Digital: bruno')


def main():
    clients = {}
    seed_users(clients)
    groups = seed_groups(clients)
    seed_invitations(clients, groups)
    seed_tasks(clients, groups)
    seed_metrics_history(groups)
    summary(clients, groups)


main()
