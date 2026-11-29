export interface TourChapter {
  id: string;
  title: string;
  /** Segundo del video donde empieza el capítulo */
  start: number;
  description: string;
  ai?: boolean;
}

export const TOUR_VIDEO_URL = '/recorrido/synhub-recorrido.mp4';
export const TOUR_POSTER_URL = '/recorrido/poster.jpg';
export const TOUR_DURATION = 138.8;

/** Tiempos tomados de la grabación (chapters.json de la grabación). Si se regraba el video, actualizar aquí. */
export const TOUR_CHAPTERS: TourChapter[] = [
  { id: 'login', title: 'Inicio de sesión', start: 0, description: 'Alexiel, líder de varios equipos, entra con su usuario y contraseña.' },
  { id: 'panel', title: 'Panel principal', start: 9.5, description: 'Resumen de sus espacios de miembro y de líder, con los totales de grupos y tareas.' },
  { id: 'grupos', title: 'Grupos liderados', start: 15.5, description: 'Cada grupo tiene código de invitación, integrantes y su propio espacio de trabajo.' },
  { id: 'metricas', title: 'Métricas del grupo', start: 23.6, description: 'Distribución de la carga por integrante, tareas vencidas, en curso y terminadas.' },
  { id: 'tareas', title: 'Gestión de tareas', start: 29.1, description: 'Tareas del grupo con filtros por estado y etiquetas de dificultad, contexto y urgencia.' },
  { id: 'ia-crear', title: 'IA · Sugerir al crear una tarea', start: 45.1, ai: true, description: 'Al escribir la tarea, la IA propone dificultad, contexto, urgencia y etiquetas, y todo es editable.' },
  { id: 'ia-informe', title: 'IA · Informe del equipo', start: 69.2, ai: true, description: 'Con un clic la IA analiza la carga ponderada, los riesgos y propone acciones.' },
  { id: 'validaciones', title: 'Validaciones', start: 89.2, description: 'Entregas por aprobar, modificaciones pedidas y tareas vencidas que el líder reanuda.' },
  { id: 'plan', title: 'Mi plan', start: 102.1, description: 'El plan define cuántos grupos puedes liderar activos; el que excede el cupo queda bloqueado.' },
  { id: 'miembro', title: 'Vista de miembro', start: 110.9, description: 'Lucía entra y ve solo sus tareas y los grupos a los que pertenece.' },
  { id: 'cierre', title: 'Cierre de sesión', start: 133.3, description: 'Fin del recorrido.' },
];
