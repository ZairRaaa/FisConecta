export const labels = {
  practica_preprofesional: 'Práctica preprofesional', practica_profesional: 'Práctica profesional', empleo: 'Empleo',
  presencial: 'Presencial', hibrido: 'Híbrido', remoto: 'Remoto', virtual: 'Videollamada',
  borrador: 'Borrador', activa: 'Publicada', cerrada: 'Cerrada',
  enviada: 'Enviada', en_revision: 'En revisión', entrevista: 'Entrevista', seleccionado: 'Seleccionado',
  no_seleccionado: 'No seleccionado', retirada: 'Retirada', programada: 'Programada', confirmada: 'Confirmada',
  reprogramacion_solicitada: 'Reprogramación solicitada', realizada: 'Realizada', no_asistio: 'No asistió',
  cancelada: 'Cancelada', pendiente: 'Pendiente', aceptada: 'Aceptada', rechazada: 'Rechazada',
  en_validacion: 'En validación', observado: 'Observado', aprobada: 'Aprobada', aprobado: 'Aprobado',
  rechazado: 'Rechazado', finalizado: 'Finalizado', tecnica: 'Técnica', rrhh: 'Recursos humanos', general: 'General',
  disponible: 'Disponible para prácticas', no_disponible: 'No disponible', manana: 'Mañanas', tarde: 'Tardes',
  flexible: 'Flexible', no_aprobado: 'No aprobado',
};

export const modalities = ['presencial', 'hibrido', 'remoto'];
export const offerTypes = ['practica_preprofesional', 'practica_profesional', 'empleo'];
export const applicationStates = ['enviada', 'en_revision', 'entrevista', 'seleccionado', 'no_seleccionado'];
export const openStates = applicationStates.slice(0, 3);
export const documentTypes = {
  convenio_firmado: 'Convenio firmado',
  plan_aprendizaje: 'Plan de aprendizaje',
  constancia_matricula: 'Constancia de matrícula',
  poliza_seguro: 'Póliza de seguro',
  ficha_ruc: 'Ficha RUC',
};

export const option = (value) => [value, labels[value] || value];
export const dataOptions = (items, value = 'id') => items.map((item) => [item[value], item.nombre]);
export const fullName = (user) => user.nombre_completo || [user.first_name, user.last_name].filter(Boolean).join(' ') || user.email;
export const companyName = (offer) => typeof offer.empresa === 'string' ? offer.empresa : offer.empresa?.nombre_comercial;
export const initials = (value = '') => value.trim().split(/\s+/).slice(0, 2).map((part) => part[0]).join('').toUpperCase();
export const numberOrNull = (value) => value === '' || value == null ? null : Number(value);

export function dateOffset(days = 0) {
  const date = new Date();
  date.setDate(date.getDate() + days);
  return [date.getFullYear(), String(date.getMonth() + 1).padStart(2, '0'), String(date.getDate()).padStart(2, '0')].join('-');
}

export function formatDate(value, withTime = false) {
  if (!value) return '—';
  const date = new Date(value.length === 10 ? `${value}T12:00:00-05:00` : value);
  if (!Number.isFinite(date.getTime())) return '—';
  return new Intl.DateTimeFormat('es-PE', {
    timeZone: 'America/Lima', day: 'numeric', month: 'short', ...(withTime
      ? { hour: 'numeric', minute: '2-digit' }
      : { year: 'numeric' }),
  }).format(date);
}

export const currency = (value) => value == null || value === '' ? '—'
  : new Intl.NumberFormat('es-PE', { style: 'currency', currency: 'PEN' }).format(Number(value));

export function limaIso(value) {
  return value ? `${value.slice(0, 16)}:00-05:00` : '';
}
