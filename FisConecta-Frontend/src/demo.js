import { applicationStates, companyName, dateOffset, initials, labels, openStates } from './domain.js';

const key = 'fisconecta-demo-v1';
const now = () => new Date().toISOString();
const nextId = (items) => Math.max(0, ...items.map(({ id }) => id)) + 1;
const select = (items, value) => items.find((item) => item.id === Number(value));

function seed() {
  const areas = [
    ['Desarrollo de software', 'desarrollo-de-software'], ['Datos e IA', 'datos-e-ia'],
    ['Soporte e infraestructura', 'soporte-e-infraestructura'], ['Ciberseguridad', 'ciberseguridad'],
    ['Calidad de software', 'calidad-de-software'], ['Desarrollo frontend', 'desarrollo-frontend'],
  ].map(([nombre, slug], index) => ({ id: index + 1, nombre, slug, activo: true }));
  const technologies = ['Python', 'JavaScript', 'PostgreSQL', 'React', 'Git', 'Django', 'Java', 'Docker', 'Figma']
    .map((nombre, index) => ({ id: index + 1, nombre, activo: true }));
  const companies = ['Andina Soft', 'DataSur Analytics', 'Red Pacífico Servicios', 'Escudo Digital', 'Calidad360', 'Nexo Digital']
    .map((nombre_comercial, index) => ({
      id: index + 1, nombre_comercial, razon_social: `${nombre_comercial} S.A.C.`,
      iniciales: initials(nombre_comercial), ruc: `2012345678${index}`, ubicacion: index % 2 ? 'Lima' : 'Huancayo',
      sector: 'Tecnología', activo: true, descripcion: 'Equipo peruano que desarrolla soluciones digitales.',
    }));
  const offers = [
    ['Asistente de ciencia de datos', 2, 2, 'hibrido', 'Lima · San Isidro', 4],
    ['Analista de soporte TI junior', 3, 3, 'presencial', 'Huancayo', 12],
    ['Practicante de ciberseguridad', 4, 4, 'hibrido', 'Lima', 15],
    ['Practicante de QA y pruebas de software', 5, 5, 'remoto', 'Perú', 20],
    ['Práctica en desarrollo web', 6, 6, 'remoto', 'Perú', 23],
    ['Practicante de análisis de sistemas', 1, 1, 'hibrido', 'Huancayo', 28],
  ].map(([titulo, empresa, area, modalidad, ubicacion, days], index) => ({
    id: index + 1, titulo, empresa, area, modalidad, ubicacion, tipo: 'practica_preprofesional', estado: 'activa',
    fecha_limite: dateOffset(days), publicada_en: now(), duracion_meses: 6, horas_semanales: 30, subvencion: '1400.00',
    descripcion: 'Integra un equipo de tecnología y aplica lo aprendido en proyectos con mentoría semanal.',
    funciones: 'Participar en el equipo del proyecto.\nDocumentar los avances y realizar pruebas.',
    requisitos: 'Estudiar Ingeniería de Sistemas o una carrera afín.\nTener disponibilidad para prácticas.',
  }));
  return {
    areas, technologies, companies, offers, applications: [], notifications: [], interviews: [], proposals: [], agreements: [],
    profile: {
      codigo_estudiante: '20220001', ciclo: 9, promedio: '16.50', egreso_estimado: null,
      areas_interes_ids: [1, 2], tecnologias_ids: [1, 2, 3, 4], github_url: 'https://github.com/octocat',
      disponible_desde: dateOffset(0), horas_semanales: 30, turno: 'flexible', modalidades: ['hibrido', 'remoto'],
      estado_busqueda: 'disponible', github_verificado: false,
    },
  };
}

function load() {
  try {
    return JSON.parse(localStorage.getItem(key)) || seed();
  } catch {
    return seed();
  }
}

function offerDto(store, offer, detail = false) {
  const company = select(store.companies, offer.empresa);
  const area = select(store.areas, offer.area);
  const days = Math.round((new Date(offer.fecha_limite) - new Date(dateOffset())) / 86400000);
  return {
    ...offer, empresa: detail ? company : company?.nombre_comercial, empresa_iniciales: company?.iniciales,
    area: area?.nombre, modalidad_nombre: labels[offer.modalidad], tipo_nombre: labels[offer.tipo],
    dias_restantes: days, cierra_pronto: days <= 5,
    funciones_lista: offer.funciones?.split('\n').filter(Boolean), requisitos_lista: offer.requisitos?.split('\n').filter(Boolean),
  };
}

function completion(profile) {
  const sections = [
    ['Datos académicos', 20, Boolean(profile.codigo_estudiante && profile.ciclo && profile.promedio != null)],
    ['Áreas de interés', 15, profile.areas_interes_ids.length > 0],
    ['Tecnologías', 20, profile.tecnologias_ids.length >= 3],
    ['GitHub', 15, Boolean(profile.github_url)],
    ['Disponibilidad', 10, Boolean(profile.disponible_desde && profile.horas_semanales)],
    ['CV en PDF', 20, Boolean(profile.cv_demo)],
  ];
  return {
    completas: sections.filter(([, , done]) => done).map(([name]) => name),
    pendientes: sections.filter(([, , done]) => !done).map(([name]) => name),
    porcentaje: sections.reduce((sum, [, points, done]) => sum + (done ? points : 0), 0),
  };
}

function profileDto(store, user) {
  const profile = store.profile;
  return {
    ...profile, nombre_completo: 'Valentina Rojas', email: user.rol === 'estudiante' ? user.email : 'estudiante@demo.invalid',
    areas_interes: profile.areas_interes_ids.map((id) => select(store.areas, id)).filter(Boolean),
    tecnologias: profile.tecnologias_ids.map((id) => select(store.technologies, id)).filter(Boolean),
    completitud: completion(profile),
  };
}

function appDto(store, application) {
  return {
    ...application, oferta: offerDto(store, select(store.offers, application.oferta)),
    entrevistas: store.interviews.filter((item) => item.postulacion === application.id),
    estado_nombre: labels[application.estado],
    proximo_paso: application.estado === 'seleccionado' ? '¡Fuiste seleccionado! Revisa la propuesta.' : '',
  };
}

function changeApplication(application, estado, user, comentario = '') {
  application.historial.push({
    estado_anterior: application.estado, estado_nuevo: estado, estado_nuevo_nombre: labels[estado],
    autor: `${user.first_name} ${user.last_name}`, comentario, creado_en: now(),
  });
  application.estado = estado;
}

function notify(store, rol, titulo, cuerpo, enlace) {
  store.notifications.unshift({ id: nextId(store.notifications), rol, titulo, cuerpo, enlace, creada_en: now(), leida: false });
}

function paginated(list, search) {
  const page = Number(search.get('page') || 1);
  return { count: list.length, next: page * 20 < list.length ? 'next' : null, results: list.slice((page - 1) * 20, page * 20) };
}

function publicOffer(offer) {
  return offer.estado === 'activa' && offer.fecha_limite >= dateOffset();
}

export async function demoRequest(path, { method = 'GET', body = {} }, user, ErrorClass) {
  const url = new URL(path, 'https://demo.invalid/');
  const [resource, id, action, child, operation] = url.pathname.split('/').filter(Boolean);
  const search = url.searchParams;
  const store = load();
  const admin = user.rol === 'administrador';
  const error = (status, message) => { throw new ErrorClass(status, message); };
  const found = (value) => value ?? error(404, 'No encontramos este registro.');
  const onlyAdmin = () => { if (!admin) error(403, 'Esta acción requiere el rol de coordinación.'); };
  const save = (value) => { localStorage.setItem(key, JSON.stringify(store)); return value; };
  const filterText = (text) => !search.get('search') || text.toLowerCase().includes(search.get('search').toLowerCase());

  if (resource === 'auth' && id === 'me') return user;

  if (resource === 'catalogos') {
    return paginated(id === 'areas' ? store.areas : store.technologies, search);
  }

  if (resource === 'empresas') {
    if (method === 'GET') return id ? found(select(store.companies, id))
      : paginated(store.companies.filter((item) => (admin || item.activo) && filterText(item.nombre_comercial)), search);
    onlyAdmin();
    if (method === 'POST') {
      if (store.companies.some((item) => item.ruc === body.ruc)) error(400, 'Ya existe una empresa con ese RUC.');
      const company = { ...body, id: nextId(store.companies), iniciales: initials(body.nombre_comercial) };
      store.companies.push(company);
      return save(company);
    }
    if (method === 'PATCH') return save(Object.assign(found(select(store.companies, id)), body, { iniciales: initials(body.nombre_comercial) }));
  }

  if (resource === 'ofertas') {
    if (!id && method === 'GET') {
      const offers = store.offers.filter((offer) => {
        const dto = offerDto(store, offer);
        return (admin || publicOffer(offer))
          && filterText(`${offer.titulo} ${companyName(dto)} ${offer.descripcion}`)
          && (!search.get('area') || select(store.areas, offer.area)?.slug === search.get('area'))
          && ['modalidad', 'estado', 'tipo'].every((filter) => !search.get(filter) || offer[filter] === search.get(filter))
          && (!search.get('ubicacion') || offer.ubicacion.toLowerCase().includes(search.get('ubicacion').toLowerCase()));
      }).sort((a, b) => search.get('ordering') === '-publicada_en' ? String(b.publicada_en).localeCompare(String(a.publicada_en)) : a.fecha_limite.localeCompare(b.fecha_limite));
      return paginated(offers.map((offer) => offerDto(store, offer)), search);
    }
    if (method === 'POST' && !id) {
      onlyAdmin();
      const offer = { ...body, id: nextId(store.offers), estado: 'borrador' };
      store.offers.push(offer);
      return save(offer);
    }
    const offer = found(select(store.offers, id));
    const applications = store.applications.filter((item) => item.oferta === offer.id);
    if (!admin && !publicOffer(offer)) error(404, 'La oferta ya no está disponible.');
    if (method === 'GET' && !action) return offerDto(store, offer, true);
    if (method === 'POST' && action === 'postular') {
      if (admin) error(403, 'Solo los estudiantes pueden postular.');
      if (applications.length) error(409, { codigo: 'ya_postulaste', detalle: 'Ya postulaste a esta oferta.' });
      const profile = profileDto(store, user);
      const missing = profile.completitud.pendientes.filter((name) => ['Datos académicos', 'Tecnologías', 'GitHub'].includes(name));
      if (missing.length) error(422, { codigo: 'perfil_incompleto', detalle: { mensaje: 'Completa tu perfil antes de postular.', faltan: missing } });
      const application = {
        id: nextId(store.applications), oferta: offer.id, estudiante_id: user.id, creada_en: now(), historial: [],
        nombre: profile.nombre_completo, email: profile.email, ciclo: profile.ciclo, vista_por_empresa: false,
        tecnologias: profile.tecnologias.map(({ nombre }) => nombre), areas_interes: profile.areas_interes.map(({ nombre }) => nombre),
        github_url: profile.github_url,
        snapshot: {
          codigo_estudiante: profile.codigo_estudiante, promedio: profile.promedio, disponible_desde: profile.disponible_desde,
          horas_semanales: profile.horas_semanales, modalidades: profile.modalidades,
        },
      };
      changeApplication(application, 'enviada', user);
      store.applications.unshift(application);
      notify(store, 'administrador', 'Nueva postulación', `${application.nombre} postuló a «${offer.titulo}».`, `/admin/ofertas/${id}/candidatos`);
      return save(appDto(store, application));
    }
    onlyAdmin();
    if (action === 'postulaciones') return child === 'resumen' ? { total: applications.length }
      : paginated(applications.filter((item) => (!search.get('estado') || item.estado === search.get('estado'))
        && filterText(`${item.nombre} ${item.email} ${item.tecnologias.join(' ')}`))
        .map((item) => ({ ...item, estado_nombre: labels[item.estado] })), search);
    if (method === 'PATCH') return save(Object.assign(offer, body));
    if (method === 'DELETE' && offer.estado === 'borrador') {
      store.offers = store.offers.filter((item) => item !== offer);
      return save();
    }
    if (action === 'publicar') {
      if (offer.estado !== 'borrador' || !offer.funciones?.trim() || !offer.requisitos?.trim() || offer.fecha_limite <= dateOffset()) {
        error(422, 'Completa las funciones, los requisitos y una fecha límite futura para publicar.');
      }
      offer.estado = 'activa';
      offer.publicada_en = now();
    }
    if (action === 'cerrar') offer.estado = 'cerrada';
    if (action === 'duplicar') {
      const copy = { ...offer, id: nextId(store.offers), estado: 'borrador', fecha_limite: dateOffset(30), publicada_en: null };
      store.offers.push(copy);
      return save(copy);
    }
    return save(offerDto(store, offer, true));
  }

  if (resource === 'estudiantes') {
    if (method === 'PATCH' && action === 'perfil') Object.assign(store.profile, body);
    if (action === 'github' && method === 'POST') {
      if (!store.profile.github_url) error(422, 'Guarda un perfil de GitHub primero.');
      store.profile.github_verificado = true;
      store.profile.github_repos_publicos = 8;
    }
    if (action === 'cv') store.profile.cv_demo = method === 'POST' ? body.get('cv')?.name : null;
    const profile = profileDto(store, user);
    return method === 'GET' ? (child === 'completitud' ? profile.completitud : profile) : save(profile);
  }

  if (resource === 'postulaciones') {
    if (id === 'resumen') return {
      total: store.applications.length,
      ...Object.fromEntries([...applicationStates, 'retirada'].map((state) =>
        [state, store.applications.filter((item) => item.estado === state).length])),
    };
    if (!id) return paginated(store.applications.filter((item) => (!search.get('estado') || item.estado === search.get('estado'))
      && (!search.get('oferta') || item.oferta === Number(search.get('oferta')))).map((item) => appDto(store, item)), search);
    const application = found(select(store.applications, id));
    const offer = select(store.offers, application.oferta);
    if (!action) return appDto(store, application);
    if (action === 'perfil-enviado') return { ...application.snapshot, ...application };
    if (action === 'marcar-vista') { application.vista_por_empresa = true; return save(appDto(store, application)); }
    if (action === 'cambiar-estado' || action === 'retirar') {
      if (action === 'cambiar-estado') onlyAdmin();
      if (!openStates.includes(application.estado)) error(409, 'La postulación ya está cerrada.');
      changeApplication(application, body.estado || 'retirada', user, body.comentario || body.motivo);
      application.vista_por_empresa ||= admin;
      if (admin) notify(store, 'estudiante', 'Actualización de postulación', `«${offer.titulo}»: ${labels[application.estado]}.`, `/postulaciones/${id}`);
      return save(appDto(store, application));
    }
    if (action === 'entrevistas') {
      onlyAdmin();
      const interview = {
        id: nextId(store.interviews), postulacion: application.id, oferta: offer.titulo, estudiante: application.nombre,
        empresa: companyName(offerDto(store, offer)), estado: 'programada', ...body,
      };
      store.interviews.push(interview);
      if (application.estado !== 'entrevista') changeApplication(application, 'entrevista', user);
      return save(interview);
    }
    if (action === 'propuesta') {
      const proposal = store.proposals.find((entry) => entry.postulacion === application.id);
      if (method === 'GET') return found(proposal);
      if (child) {
        found(proposal).estado = child === 'aceptar' ? 'aceptada' : 'rechazada';
        if (child === 'aceptar') {
          proposal.convenio_id = nextId(store.agreements);
          const end = new Date(proposal.fecha_inicio + 'T12:00:00Z');
          end.setUTCMonth(end.getUTCMonth() + proposal.duracion_meses);
          store.agreements.push({
            ...proposal, id: proposal.convenio_id, estudiante: application.nombre, estado: 'borrador',
            fecha_fin: end.toISOString().slice(0, 10), horas_diarias: proposal.horas_semanales / 5, documentos: [],
            observaciones: [], historial: [],
          });
        }
        return save(proposal);
      }
      onlyAdmin();
      if (application.estado !== 'seleccionado' || proposal) error(409, 'La postulación no puede recibir otra propuesta.');
      const result = { ...body, id: nextId(store.proposals), postulacion: application.id, oferta: offer.titulo, empresa: companyName(offerDto(store, offer)), estado: 'pendiente' };
      store.proposals.push(result);
      return save(result);
    }
  }

  if (resource === 'entrevistas') {
    if (!id) return paginated(store.interviews.filter((item) => search.get('proximas') !== 'true'
      || ['programada', 'confirmada', 'reprogramacion_solicitada'].includes(item.estado) && item.inicio >= now()), search);
    const interview = found(select(store.interviews, id));
    if (action === 'calendario') return new Blob(['BEGIN:VCALENDAR\r\nVERSION:2.0\r\nEND:VCALENDAR\r\n'], { type: 'text/calendar' });
    if (method === 'GET') return interview;
    const states = { confirmar: 'confirmada', 'solicitar-reprogramacion': 'reprogramacion_solicitada', reprogramar: 'programada', cancelar: 'cancelada', 'no-asistio': 'no_asistio', resultado: 'realizada' };
    Object.assign(interview, body, { estado: states[action] || interview.estado });
    if (action === 'resultado' && body.avanzar) changeApplication(select(store.applications, interview.postulacion), body.resultado === 'aprobado' ? 'seleccionado' : 'no_seleccionado', user);
    return save(interview);
  }

  if (resource === 'convenios') {
    if (!id) return paginated(store.agreements.filter((item) => !search.get('estado') || item.estado === search.get('estado')), search);
    const agreement = found(select(store.agreements, id));
    const rules = [
      { regla: 'cinco_documentos', nombre: 'Cinco documentos requeridos', ok: agreement.documentos.length >= 5 },
      { regla: 'revision', nombre: 'Documentos aprobados', ok: agreement.documentos.length >= 5 && agreement.documentos.every((doc) => doc.estado === 'aprobado') },
    ];
    if (method === 'GET') {
      if (action === 'validacion') return { cumple_todo: rules.every((item) => item.ok), reglas: rules };
      if (action === 'historial') return agreement.historial;
      if (action === 'documentos') return agreement.documentos;
      return agreement;
    }
    if (method === 'PATCH') return save(Object.assign(agreement, body));
    if (action === 'documentos') {
      if (operation === 'revisar') return save(Object.assign(found(select(agreement.documentos, child)), body));
      if (method === 'DELETE') {
        agreement.documentos = agreement.documentos.filter((doc) => doc.id !== Number(child));
        return save();
      }
      const tipo = body.get('tipo');
      const doc = { id: nextId(agreement.documentos), tipo, estado: 'pendiente', nombre_archivo: body.get('archivo')?.name };
      agreement.documentos = agreement.documentos.filter((entry) => entry.tipo !== tipo);
      agreement.documentos.push(doc);
      return save(doc);
    }
    if (action === 'enviar-a-validacion' && !rules[0].ok) error(422, 'Sube los cinco documentos requeridos.');
    if (action === 'aprobar' && !rules[1].ok) error(422, 'Aprueba los documentos antes de validar el convenio.');
    const states = { 'enviar-a-validacion': 'en_validacion', observar: 'observado', aprobar: 'aprobado', rechazar: 'rechazado', finalizar: 'finalizado' };
    agreement.historial.push({ estado_nuevo: states[action], comentario: body.motivo || body.observaciones?.join(', '), creado_en: now() });
    return save(Object.assign(agreement, body, { estado: states[action] }));
  }

  if (resource === 'notificaciones') {
    const notifications = store.notifications.filter((item) => item.rol === user.rol);
    if (!id) return paginated(notifications.filter((item) => search.get('leida') !== 'false' || !item.leida), search);
    if (id === 'no-leidas') return { cantidad: notifications.filter((item) => !item.leida).length };
    if (id === 'leer-todas') { notifications.forEach((item) => { item.leida = true; }); return save(); }
    const notification = found(select(notifications, id));
    notification.leida = true;
    return save(notification);
  }

  if (resource === 'panel') {
    const closing = store.offers.filter((offer) => publicOffer(offer) && offerDto(store, offer).cierra_pronto);
    const candidates = store.applications.filter((item) => openStates.includes(item.estado) && publicOffer(select(store.offers, item.oferta)));
    return {
      ofertas_activas: store.offers.filter(publicOffer).length, candidatos: new Set(candidates.map((item) => item.estudiante_id)).size,
      postulaciones_sin_revisar: store.applications.filter((item) => item.estado === 'enviada').length,
      ofertas_por_vencer: closing.length,
      convenios_por_validar: store.agreements.filter((item) => item.estado === 'en_validacion').length,
      postulaciones_por_estado: [...applicationStates, 'retirada'].map((estado) =>
        ({ estado, nombre: labels[estado], total: store.applications.filter((item) => item.estado === estado).length })),
      detalle_ofertas_por_vencer: closing.map((offer) => offerDto(store, offer)),
    };
  }
  if (resource === 'empleabilidad') {
    if (id === 'importar') error(400, 'La importación CSV está disponible al conectar la API de Django.');
    const demo = { es_demo: true, aviso: 'Datos ficticios para el recorrido de demostración.' };
    const groups = [
      { especialidad: 'Desarrollo de software', periodo_egreso: '2025-I', egresados: 24, empleados: 21, tasa_empleabilidad: 87.5 },
      { especialidad: 'Datos e IA', periodo_egreso: '2025-II', egresados: 18, empleados: 14, tasa_empleabilidad: 77.8 },
      { especialidad: 'Ciberseguridad', periodo_egreso: '2026-I', egresados: 12, empleados: 9, tasa_empleabilidad: 75 },
    ].filter((item) => (!search.get('periodo') || item.periodo_egreso === search.get('periodo'))
      && (!search.get('especialidad') || item.especialidad === search.get('especialidad')));
    const graduates = groups.reduce((sum, item) => sum + item.egresados, 0);
    const employed = groups.reduce((sum, item) => sum + item.empleados, 0);
    return id === 'indicadores'
      ? { ...demo, egresados: graduates, empleados: employed, tasa_empleabilidad: graduates ? Math.round(employed / graduates * 1000) / 10 : 0, meses_promedio_primer_empleo: graduates ? 3.2 : null }
      : { ...demo, resultados: groups.map((item) => ({ ...item, grupo: id === 'por-periodo' ? item.periodo_egreso : item.especialidad })) };
  }
  return error(404, 'No encontramos esta página de demostración.');
}
