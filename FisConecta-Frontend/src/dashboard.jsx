import { useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowRight, Bell, BriefcaseBusiness, CalendarDays, ChartNoAxesCombined, CheckCheck, ClipboardList, Clock3, FileCheck2, Plus, Search, Upload, UserRound, Users } from 'lucide-react';
import { query, request, rows } from './api.js';
import { currency, formatDate } from './domain.js';
import { OfferCard } from './features/ofertas/components/OfferCard.jsx';
import { Badge, Banner, Button, Empty, ErrorBlock, Field, LinkButton, Loaded, Metric, Modal, PageHeader, Pagination, useAction, useLoad, useWorkspace } from './ui.jsx';

export function StudentHome() {
  const { user } = useWorkspace();
  const state = useLoad('inicio', async () => {
    const [summary, profile, offers, interviews] = await Promise.all([
      request('postulaciones/resumen/'), request('estudiantes/me/perfil/'),
      request('ofertas/?ordering=-publicada_en'), request('entrevistas/?proximas=true'),
    ]);
    return { summary, profile, offers: rows(offers).slice(0, 4), upcoming: rows(interviews)[0] };
  });
  return <>
    <PageHeader title={`Hola, ${user.first_name || 'estudiante'}`} detail="Tu próximo paso profesional empieza aquí."
      action={<LinkButton to="/ofertas" icon={BriefcaseBusiness}>Ver ofertas <ArrowRight size={16} /></LinkButton>} />
    <Loaded state={state}>{({ summary, profile, offers, upcoming }) => {
      const counts = summary.por_estado || summary;
      return <>
        <div className="section-heading section-tight"><h2>Tus postulaciones</h2><Link to="/postulaciones" className="text-link">Ver seguimiento <ArrowRight size={15} /></Link></div>
        <div className="metrics">
          <Metric title="Postulaciones enviadas" value={summary.total ?? 0} icon={ClipboardList} />
          <Metric title="En revisión" value={counts.en_revision ?? 0} icon={Clock3} />
          <Metric title="En etapa de entrevista" value={counts.entrevista ?? 0} icon={CalendarDays} tone="teal" />
        </div>
        <div className="profile-callout">
          <span className="callout-icon"><UserRound size={23} /></span><div><h2>Haz visible tu talento</h2>
            <p>Agrega tus habilidades y tu CV. Perfil completo al {profile.completitud?.porcentaje ?? 0}%.</p></div>
          <LinkButton to="/perfil" variant="secondary">Completar perfil</LinkButton>
        </div>
        {upcoming && <div className="surface upcoming">
          <div className="company-line"><CalendarDays size={24} /><div><strong>Próxima entrevista</strong><small>{upcoming.oferta} · {formatDate(upcoming.inicio, true)}</small></div></div>
          <LinkButton to={`/entrevistas/${upcoming.id}`} variant="secondary">Ver entrevista</LinkButton>
        </div>}
        <div className="section-heading"><div><h2>Ofertas recientes</h2><p>Explora las últimas oportunidades publicadas.</p></div></div>
        {offers.length ? <div className="offer-grid">{offers.map((item) => <OfferCard key={item.id} offer={item} apply={false} />)}</div>
          : <Empty title="Todavía no hay ofertas activas" icon={BriefcaseBusiness} />}
      </>;
    }}</Loaded>
  </>;
}

export function AdminHome() {
  const { user } = useWorkspace();
  const state = useLoad('panel', () => request('panel/indicadores/'));
  return <>
    <PageHeader title="Panel de administración" detail={`Hola, ${user.first_name || 'coordinación'}. Consulta la actividad de FIS Conecta.`}
      action={<LinkButton to="/admin/ofertas/nueva" icon={Plus}>Publicar oferta</LinkButton>} />
    <Loaded state={state}>{(data) => <>
      <div className="metrics metrics-four">
        <Metric title="Ofertas activas" value={data.ofertas_activas} icon={BriefcaseBusiness} />
        <Metric title="Candidatos" value={data.candidatos} icon={Users} tone="teal" />
        <Metric title="Postulaciones sin revisar" value={data.postulaciones_sin_revisar} icon={ClipboardList} />
        <Metric title="Convenios por validar" value={data.convenios_por_validar} icon={FileCheck2} tone="amber" />
      </div>
      <div className="offer-grid">
        <section className="surface detail-card">
          <div className="section-heading section-tight"><h2>Postulaciones por estado</h2><Link to="/admin/postulaciones" className="text-link">Ver todas <ArrowRight size={16} /></Link></div>
          {data.postulaciones_por_estado?.length && data.postulaciones_por_estado.some((item) => item.total > 0)
            ? data.postulaciones_por_estado.map((entry) => <div className="mini-row" key={entry.estado}><Badge state={entry.estado}>{entry.nombre}</Badge><strong>{entry.total}</strong></div>)
            : <p className="muted">Todavía no hay actividad de postulación.</p>}
        </section>
        <section className="surface detail-card">
          <div className="section-heading section-tight"><h2>Ofertas por vencer</h2><Link to="/admin/ofertas" className="text-link">Ver ofertas <ArrowRight size={16} /></Link></div>
          {data.detalle_ofertas_por_vencer?.length ? data.detalle_ofertas_por_vencer.map((offer) => <Link className="mini-row" key={offer.id} to={`/ofertas/${offer.id}`}>
            <div><strong>{offer.titulo}</strong><small>{offer.empresa}</small></div><Badge tone="amber">{formatDate(offer.fecha_limite)}</Badge></Link>)
            : <p className="muted">No hay ofertas que venzan pronto.</p>}
        </section>
      </div>
    </>}</Loaded>
  </>;
}

export function Reports() {
  const { demo, notify } = useWorkspace();
  const [groupBy, setGroupBy] = useState('especialidad');
  const [form, setForm] = useState({ periodo: '', especialidad: '' });
  const [filters, setFilters] = useState(form);
  const [upload, setUpload] = useState(false);
  const search = query(filters);
  const state = useLoad(groupBy + search, async () => {
    const route = groupBy === 'especialidad' ? 'por-especialidad' : 'por-periodo';
    const [summary, grouped] = await Promise.all([
      request(`empleabilidad/indicadores/${search}`), request(`empleabilidad/${route}/${search}`),
    ]);
    return { summary, grouped: grouped.resultados };
  });
  return <>
    <PageHeader title="Empleabilidad" detail="Consulta las estadísticas de egresados por especialidad y periodo."
      action={!demo && <Button icon={Upload} variant="secondary" onClick={() => setUpload(true)}>Importar CSV</Button>} />
    <form className="surface filters report-filters" onSubmit={(event) => { event.preventDefault(); setFilters({ periodo: form.periodo.trim(), especialidad: form.especialidad.trim() }); }}>
      <Field label="Periodo de egreso" placeholder="Ej. 2025-II" value={form.periodo} onChange={(event) => setForm({ ...form, periodo: event.target.value })} />
      <Field label="Especialidad" placeholder="Todas las especialidades" value={form.especialidad} onChange={(event) => setForm({ ...form, especialidad: event.target.value })} />
      <Button type="submit" icon={Search}>Filtrar</Button>
      <Button variant="ghost" onClick={() => { const next = { periodo: '', especialidad: '' }; setForm(next); setFilters(next); }}>Limpiar</Button>
    </form>
    <Loaded state={state}>{({ summary, grouped }) => <>
      {summary.es_demo && <Banner>{summary.aviso || 'Datos de demostración.'}</Banner>}
      <div className="metrics metrics-four">
        <Metric title="Egresados registrados" value={summary.egresados} icon={Users} />
        <Metric title="Egresados empleados" value={summary.empleados} icon={BriefcaseBusiness} tone="teal" />
        <Metric title="Tasa de empleabilidad" value={`${summary.tasa_empleabilidad ?? 0}%`} icon={ChartNoAxesCombined} tone="teal" />
        <Metric title="Meses hasta el primer empleo" value={summary.meses_promedio_primer_empleo ?? '—'} icon={Clock3} />
      </div>
      <section className="surface admin-table-panel">
        <div className="table-toolbar"><h2>Distribución de empleabilidad</h2>
          <div className="tabs">{[['especialidad', 'Por especialidad'], ['periodo_egreso', 'Por periodo']].map(([value, title]) =>
            <button key={value} type="button" className={groupBy === value ? 'tab tab-active' : 'tab'} aria-pressed={groupBy === value}
              onClick={() => setGroupBy(value)}>{title}</button>)}</div></div>
        {grouped?.length ? <div className="table-wrap"><table>
          <thead><tr><th>{groupBy === 'especialidad' ? 'Especialidad' : 'Periodo'}</th><th>Egresados</th><th>Empleados</th><th>Empleabilidad</th></tr></thead>
          <tbody>{grouped.map((item) => <tr key={item[groupBy]}>
            <td><strong>{item[groupBy]}</strong></td><td>{item.egresados}</td><td>{item.empleados}</td>
            <td><div className="stat-bar"><progress value={item.tasa_empleabilidad || 0} max={100} aria-label={`Empleabilidad de ${item[groupBy]}`} />
              <span>{item.tasa_empleabilidad || 0}%</span></div></td>
          </tr>)}</tbody>
        </table></div> : <Empty title="Sin datos para estos filtros" detail="Puedes cambiar los filtros o importar registros de egresados." icon={ChartNoAxesCombined} />}
      </section>
      {summary.sueldo_promedio_inicial != null && <p className="muted">Sueldo promedio inicial {currency(summary.sueldo_promedio_inicial)}.</p>}
    </>}</Loaded>
    {upload && <ImportGraduates close={() => setUpload(false)} saved={(report) => {
      setUpload(false); notify(`Importación completada. Nuevos: ${report.creados}, actualizados: ${report.actualizados}.`); state.reload();
    }} />}
  </>;
}

function ImportGraduates({ close, saved }) {
  const [file, setFile] = useState(null);
  const [demo, setDemo] = useState(false);
  const action = useAction();
  function submit(event) {
    event.preventDefault();
    void action.run(async () => {
      if (!file) throw new Error('Selecciona un archivo CSV.');
      const body = new FormData();
      body.set('archivo', file);
      body.set('es_demo', String(demo));
      saved(await request('empleabilidad/importar/', { method: 'POST', body }));
    });
  }
  return <Modal title="Importar egresados" onClose={() => { if (!action.busy) close(); }}>
    <form className="form-stack" onSubmit={submit}>
      <Field label="Archivo CSV en UTF-8"><input type="file" accept=".csv,text/csv" required
        onChange={(event) => setFile(event.target.files[0] || null)} /></Field>
      <p className="muted text-sm">Campos requeridos: código, periodo de egreso, especialidad, empleo, sector, meses hasta el empleo y sueldo inicial.</p>
      <a className="text-link" download="plantilla-egresados.csv"
        href="data:text/csv;charset=utf-8,codigo%2Cperiodo_egreso%2Cespecialidad%2Cempleado%2Ctrabaja_en_su_area%2Csector%2Cmeses_hasta_empleo%2Csueldo_inicial%0A">Descargar plantilla CSV</a>
      <label className="checkbox"><input type="checkbox" checked={demo} onChange={(event) => setDemo(event.target.checked)} /> Son datos de demostración</label>
      <ErrorBlock error={action.error} />
      <div className="modal-actions"><Button variant="ghost" onClick={close} disabled={action.busy}>Cancelar</Button>
        <Button type="submit" busy={action.busy} disabled={!file}>Importar registros</Button></div>
    </form>
  </Modal>;
}

export function Notifications() {
  const { refreshNotifications } = useWorkspace();
  const [page, setPage] = useState(1);
  const [unread, setUnread] = useState(false);
  const path = `notificaciones/${query({ page, leida: unread ? 'false' : '' })}`;
  const state = useLoad(path, () => request(path));
  const action = useAction();
  function mark(id) {
    void action.run(async () => {
      await request(id ? `notificaciones/${id}/leer/` : 'notificaciones/leer-todas/', { method: 'POST' });
      if (unread && page > 1 && (!id || rows(state.data).length === 1)) setPage(1);
      state.reload();
      refreshNotifications();
    });
  }
  return <>
    <PageHeader title="Notificaciones" detail="Consulta novedades sobre ofertas, postulaciones y trámites."
      action={<Button icon={CheckCheck} busy={action.busy} variant="secondary" onClick={() => mark()}>Marcar todas como leídas</Button>} />
    <div className="surface filters"><label className="checkbox"><input type="checkbox" checked={unread}
      onChange={(event) => { setUnread(event.target.checked); setPage(1); }} /> Mostrar solo las no leídas</label></div>
    <ErrorBlock error={action.error} />
    <Loaded state={state}>{(data) => rows(data).length ? <>
      <div className="surface notification-list">{rows(data).map((item) => <article className={`notification ${item.leida ? '' : 'unread'}`} key={item.id}>
        <span className="metric-icon"><Bell size={19} /></span>
        <div><h2>{item.titulo}</h2><p>{item.cuerpo}</p><small>{formatDate(item.creada_en, true)}</small></div>
        <div className="flex flex-wrap gap-2">
          {!item.leida && <Button variant="ghost" onClick={() => mark(item.id)} disabled={action.busy}>Marcar como leída</Button>}
          {/^(\/)(?!\/)/.test(item.enlace) && <LinkButton to={item.enlace} variant="secondary">Abrir</LinkButton>}
        </div>
      </article>)}</div>
      <Pagination page={page} count={data.count ?? rows(data).length} next={data.next} onChange={setPage} />
    </> : <Empty title="Sin notificaciones" icon={Bell} />}</Loaded>
  </>;
}
