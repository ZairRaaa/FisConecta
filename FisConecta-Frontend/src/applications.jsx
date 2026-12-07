import { useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { CalendarDays, CheckCircle2, ChevronRight, ClipboardList, ExternalLink, GitBranch, GraduationCap, Search, Users } from 'lucide-react';
import { query, request, rows, safeUrl } from './api.js';
import { applicationStates, companyName, currency, dateOffset, formatDate, initials, labels, openStates, option } from './domain.js';
import { InterviewSchedule } from './process.jsx';
import { AttachmentLink, BackLink, Badge, Banner, Button, Empty, ErrorBlock, Field, LinkButton, Loaded, Modal, PageHeader, Pagination, updateField, useAction, useLoad, useWorkspace } from './ui.jsx';

export function Applications() {
  const { admin } = useWorkspace();
  const [state, setState] = useState('');
  const [page, setPage] = useState(1);
  const path = `postulaciones/${query({ estado: state, page })}`;
  const data = useLoad(path, () => request(path));
  return <>
    <PageHeader title={admin ? 'Postulaciones' : 'Mis postulaciones'}
      detail={admin ? 'Revisa y actualiza el proceso de selección de cada oferta.' : 'Sigue tus postulaciones y consulta los siguientes pasos.'}
      action={!admin && <LinkButton to="/ofertas" variant="secondary">Explorar ofertas</LinkButton>} />
    <div className="surface filters compact-filters">
      <Field label="Estado" value={state} onChange={(event) => { setState(event.target.value); setPage(1); }}
        options={ [['', 'Todos los estados'], ...[...applicationStates, 'retirada'].map(option)] } />
    </div>
    <Loaded state={data}>{(result) => {
      const applications = rows(result);
      return applications.length > 0 ? <>
        <div className={`surface table-wrap ${admin ? '' : 'student-applications-table'}`}><table>
          <thead><tr><th>Oferta</th><th>Fecha de envío</th><th>Estado</th><th><span className="sr-only">Abrir detalle</span></th></tr></thead>
          <tbody>{applications.map((item) => <tr key={item.id}>
            <td><Link className="table-main" to={`/postulaciones/${item.id}`}>{item.oferta.titulo}</Link><small>{companyName(item.oferta)}</small></td>
            <td><span className="mobile-date-label">Enviada el </span>{formatDate(item.creada_en)}</td><td><Badge state={item.estado} /></td>
            <td><LinkButton to={`/postulaciones/${item.id}`} variant="ghost">Ver detalle <ChevronRight size={16} /></LinkButton></td>
          </tr>)}</tbody>
        </table></div>
        <Pagination page={page} count={result.count ?? applications.length} next={result.next} onChange={setPage} />
      </> : <Empty title="No hay postulaciones para mostrar" icon={ClipboardList}
        detail={admin ? 'Aquí aparecerán las postulaciones que envíen los estudiantes.' : 'Cuando postules a una oferta, podrás seguirla desde aquí.'}
        action={!admin && <LinkButton to="/ofertas">Ver ofertas</LinkButton>} />;
    }}</Loaded>
  </>;
}

export function Candidates() {
  const { id } = useParams();
  const [search, setSearch] = useState('');
  const [filters, setFilters] = useState({ estado: '', search: '', page: 1 });
  const offer = useLoad(`oferta-${id}`, () => request(`ofertas/${id}/`));
  const path = `ofertas/${id}/postulaciones/${query(filters)}`;
  const state = useLoad(path, () => request(path));
  return <>
    <BackLink to="/admin/ofertas">Volver a ofertas</BackLink>
    <PageHeader title="Candidatos" detail={offer.data?.titulo || 'Revisa los perfiles enviados para esta oportunidad.'}
      action={<LinkButton to={`/ofertas/${id}`} variant="secondary">Ver oferta</LinkButton>} />
    <ErrorBlock error={offer.error} retry={offer.reload} />
    <form className="surface filters candidate-filter" onSubmit={(event) => { event.preventDefault(); setFilters({ ...filters, search: search.trim(), page: 1 }); }}>
      <label className="search-field"><Search size={18} /><input aria-label="Buscar candidatos" placeholder="Buscar por nombre, correo o tecnología"
        value={search} onChange={(event) => setSearch(event.target.value)} /></label>
      <Field label="Estado" value={filters.estado} onChange={(event) => setFilters({ ...filters, estado: event.target.value, page: 1 })}
        options={ [['', 'Todos los estados'], ...[...applicationStates, 'retirada'].map(option)] } />
      <Button type="submit">Buscar</Button>
    </form>
    <Loaded state={state}>{(data) => {
      const list = rows(data);
      return <>
        <div className="section-heading"><h2>Proceso de selección</h2><span>{data.count ?? list.length} candidatos</span></div>
        {list.length ? <div className="surface table-wrap"><table>
          <thead><tr><th>Estudiante</th><th>Stack técnico</th><th>Fecha de envío</th><th>Estado</th><th>Acciones</th></tr></thead>
          <tbody>{list.map((item) => <tr key={item.id}>
            <td><div className="company-line"><span className="avatar">{initials(item.nombre || item.email)}</span><div>
              <strong>{item.nombre || item.email}</strong><small>{item.email}{item.ciclo ? ` · Ciclo ${item.ciclo}` : ''}</small></div></div></td>
            <td><div className="flex flex-wrap gap-1">{item.tecnologias?.slice(0, 3).map((name) => <Badge key={name}>{name}</Badge>)}</div></td>
            <td>{formatDate(item.creada_en)}</td><td><Badge state={item.estado} /></td>
            <td><Link to={`/postulaciones/${item.id}`} className="text-link whitespace-nowrap">Ver candidato <ChevronRight size={16} /></Link></td>
          </tr>)}</tbody>
        </table></div> : <Empty title="Sin candidatos" detail="Cuando un estudiante postule, podrás revisar su perfil y cambiar su estado." icon={Users} />}
        <Pagination page={filters.page} count={data.count ?? list.length} next={data.next} onChange={(page) => setFilters({ ...filters, page })} />
      </>;
    }}</Loaded>
  </>;
}

export function ApplicationDetail() {
  const { id } = useParams();
  const { admin } = useWorkspace();
  const state = useLoad(id, async () => {
    const [application, profile] = await Promise.all([
      request(`postulaciones/${id}/`), admin ? request(`postulaciones/${id}/perfil-enviado/`) : null,
    ]);
    return { application, profile };
  });
  return <Loaded state={state}>{(data) => <ApplicationBody key={id} {...data} reload={state.reload} />}</Loaded>;
}

function ApplicationBody({ application, profile, reload }) {
  const { admin, notify } = useWorkspace();
  const [modal, setModal] = useState(null);
  const action = useAction();
  const { id, oferta, estado, historial, entrevistas } = application;
  const stateOpen = openStates.includes(estado);

  function markViewed() {
    void action.run(async () => {
      await request(`postulaciones/${id}/marcar-vista/`, { method: 'POST' });
      notify('Perfil marcado como revisado');
      reload();
    });
  }

  return <>
    <BackLink to={admin ? `/admin/ofertas/${oferta.id}/candidatos` : '/postulaciones'}>{admin ? 'Volver a candidatos' : 'Volver a mis postulaciones'}</BackLink>
    <PageHeader title={admin && profile?.nombre ? profile.nombre : oferta.titulo}
      detail={admin ? `${oferta.titulo} · ${companyName(oferta)}` : companyName(oferta)}
      action={admin && stateOpen && <Button onClick={() => setModal('estado')}>Cambiar estado</Button>} />
    <div className="detail-grid">
      <div className="aside-stack">
        <section className="surface detail-card">
          <div className="section-heading section-tight"><h2>Proceso de selección</h2><Badge state={estado} /></div>
          <p className="muted">Postulación enviada el {formatDate(application.creada_en)}.</p>
          {!admin && application.proximo_paso && <p className="notice-inline">{application.proximo_paso}</p>}
          <Timeline entries={historial || []} />
        </section>
        {admin && profile && <section className="surface detail-card">
          <div className="section-heading section-tight"><h2>Perfil enviado</h2>
            {!application.vista_por_empresa && <Button variant="ghost" busy={action.busy} onClick={markViewed}>Marcar como visto</Button>}</div>
          <ErrorBlock error={action.error} />
          <div className="detail-meta">
            <span><GraduationCap size={17} /> Ciclo {profile.ciclo ?? '—'}</span>
            <span>{profile.email}</span><span>Promedio {profile.promedio ?? '—'}</span>
          </div>
          <p className="muted text-sm">Disponibilidad {formatDate(profile.disponible_desde)} · {profile.horas_semanales ?? '—'} h por semana</p>
          <div className="article-section"><h3>Tecnologías</h3><div className="flex flex-wrap gap-2">{profile.tecnologias?.map((item) =>
            <Badge key={typeof item === 'string' ? item : item.id}>{typeof item === 'string' ? item : item.nombre}</Badge>)}</div></div>
          <div className="article-section"><h3>Áreas de interés</h3><div className="flex flex-wrap gap-2">{profile.areas_interes?.map((item) =>
            <Badge tone="teal" key={typeof item === 'string' ? item : item.id}>{typeof item === 'string' ? item : item.nombre}</Badge>)}</div></div>
          <div className="mt-4 flex flex-wrap gap-4">
            {safeUrl(profile.github_url) && <a className="text-link" href={safeUrl(profile.github_url)} target="_blank" rel="noreferrer"><GitBranch size={16} /> GitHub</a>}
            <AttachmentLink value={profile.cv_url} filename="CV.pdf">Ver CV <ExternalLink size={15} /></AttachmentLink>
          </div>
        </section>}
      </div>
      <div className="aside-stack">
        <section className="surface side-panel">
          <h2>Entrevistas</h2>
          {entrevistas?.length ? entrevistas.map((item) => <Link key={item.id} to={`/entrevistas/${item.id}`} className="mini-row">
            <div><strong>{labels[item.tipo]}</strong><small>{formatDate(item.inicio, true)}</small></div><Badge state={item.estado} />
          </Link>) : <p>Esta postulación aún no tiene entrevistas.</p>}
          {admin && stateOpen && <Button icon={CalendarDays} variant="secondary" onClick={() => setModal('entrevista')}>Programar entrevista</Button>}
        </section>
        {estado === 'seleccionado' && <Proposal application={application} />}
        {!admin && stateOpen && <section className="surface side-panel"><h2>Retirar postulación</h2>
          <p>Si retiras tu postulación, dejará de participar en el proceso.</p>
          <Button variant="danger" onClick={() => setModal('retirar')}>Retirar postulación</Button></section>}
      </div>
    </div>
    {modal === 'entrevista' && <InterviewSchedule application={application} close={() => setModal(null)} saved={() => { setModal(null); reload(); }} />}
    {(modal === 'estado' || modal === 'retirar') && <StatusForm
      application={application} withdraw={modal === 'retirar'} close={() => setModal(null)} saved={(message) => { setModal(null); notify(message); reload(); }} />}
  </>;
}

export function Timeline({ entries }) {
  if (!entries.length) return <p className="muted">Aún no hay cambios registrados.</p>;
  return <ol className="timeline">{entries.map((item, index) => <li key={index}>
    <span className="timeline-icon"><CheckCircle2 size={17} /></span>
    <div><strong>{item.estado_nuevo_nombre || labels[item.estado_nuevo]}</strong>
      <small>{[formatDate(item.creado_en, true), item.autor].filter(Boolean).join(' · ')}</small>
      {item.comentario && <p>{item.comentario}</p>}</div>
  </li>)}</ol>;
}

function StatusForm({ application, withdraw, saved, close }) {
  const states = applicationStates.filter((item) => item !== application.estado);
  const [state, setState] = useState(states.includes('seleccionado') ? 'seleccionado' : states[0]);
  const [comment, setComment] = useState('');
  const action = useAction();
  const isBackward = openStates.includes(state) && openStates.indexOf(state) < openStates.indexOf(application.estado);

  function submit(event) {
    event.preventDefault();
    void action.run(async () => {
      const endpoint = withdraw ? 'retirar' : 'cambiar-estado';
      await request(`postulaciones/${application.id}/${endpoint}/`, {
        method: 'POST', body: withdraw ? { motivo: comment } : { estado: state, comentario: comment },
      });
      saved(withdraw ? 'Postulación retirada' : `Estado actualizado a ${labels[state].toLowerCase()}`);
    });
  }

  return <Modal title={withdraw ? 'Retirar postulación' : 'Cambiar estado'} onClose={() => { if (!action.busy) close(); }}>
    <form className="form-stack" onSubmit={submit}>
      {withdraw ? <p className="muted">Confirma que deseas retirarte de {application.oferta.titulo}.</p>
        : <Field label="Nuevo estado" value={state} onChange={(event) => setState(event.target.value)} options={states.map(option)} />}
      <Field label={withdraw ? 'Motivo (opcional)' : 'Comentario'} value={comment}
        onChange={(event) => setComment(event.target.value)} required={!withdraw && isBackward} multiline rows={3} />
      <ErrorBlock error={action.error} />
      <div className="modal-actions"><Button variant="ghost" onClick={close} disabled={action.busy}>Cancelar</Button>
        <Button type="submit" variant={withdraw ? 'danger' : 'primary'} busy={action.busy}>{withdraw ? 'Confirmar retiro' : 'Guardar estado'}</Button></div>
    </form>
  </Modal>;
}

function Proposal({ application }) {
  const { admin, notify } = useWorkspace();
  const [formOpen, setFormOpen] = useState(false);
  const [reject, setReject] = useState(false);
  const [reason, setReason] = useState('');
  const path = `postulaciones/${application.id}/propuesta/`;
  const state = useLoad(path, async () => {
    try { return { proposal: await request(path) }; }
    catch (error) { if (error.status === 404) return { proposal: null }; throw error; }
  });
  const action = useAction();
  function respond(accepted) {
    void action.run(async () => {
      await request(path + (accepted ? 'aceptar/' : 'rechazar/'), { method: 'POST', body: accepted ? undefined : { motivo: reason } });
      notify(accepted ? 'Propuesta aceptada. Ya puedes completar el convenio.' : 'Propuesta rechazada');
      setReject(false);
      state.reload();
    });
  }
  return <section className="surface side-panel">
    <h2>Propuesta de prácticas</h2>
    <Loaded state={state}>{({ proposal }) => proposal ? <>
      <Badge state={proposal.estado} />
      <dl className="key-values">
        <div><dt>Inicio</dt><dd>{formatDate(proposal.fecha_inicio)}</dd></div>
        <div><dt>Duración</dt><dd>{proposal.duracion_meses} meses · {proposal.horas_semanales} h/sem</dd></div>
        <div><dt>Subvención</dt><dd>{currency(proposal.subvencion)}</dd></div>
        <div><dt>Responder antes de</dt><dd>{formatDate(proposal.responder_antes_de)}</dd></div>
      </dl>
      {proposal.horario && <p>{proposal.horario}</p>}
      {proposal.convenio_id && <LinkButton to={`/convenios/${proposal.convenio_id}`}>Abrir convenio</LinkButton>}
      {!admin && proposal.estado === 'pendiente' && <>
        <Button busy={action.busy} onClick={() => respond(true)}>Aceptar propuesta</Button>
        <Button variant="secondary" disabled={action.busy} onClick={() => setReject(true)}>Rechazar propuesta</Button>
      </>}
    </> : <>
      <p>{admin ? 'Envía las condiciones iniciales de la práctica para que el estudiante pueda aceptarlas.' : 'Coordinación aún no ha enviado las condiciones de la práctica.'}</p>
      {admin && <Button onClick={() => setFormOpen(true)}>Crear propuesta</Button>}
    </>}</Loaded>
    <ErrorBlock error={!reject && action.error} />
    {formOpen && <ProposalForm path={path} close={() => setFormOpen(false)} saved={() => { setFormOpen(false); notify('Propuesta enviada'); state.reload(); }} />}
    {reject && <Modal title="Rechazar propuesta" onClose={() => { if (!action.busy) setReject(false); }}>
      <Field label="Motivo (opcional)" value={reason} onChange={(event) => setReason(event.target.value)} multiline rows={3} />
      <ErrorBlock error={action.error} />
      <div className="modal-actions"><Button variant="ghost" onClick={() => setReject(false)} disabled={action.busy}>Cancelar</Button>
        <Button variant="danger" busy={action.busy} onClick={() => respond(false)}>Confirmar rechazo</Button></div>
    </Modal>}
  </section>;
}

function ProposalForm({ path, close, saved }) {
  const [form, setForm] = useState({
    fecha_inicio: dateOffset(14), duracion_meses: 6, horas_semanales: 30, horario: '', subvencion: '', responder_antes_de: dateOffset(7),
  });
  const change = updateField(setForm);
  const action = useAction();
  function submit(event) {
    event.preventDefault();
    void action.run(async () => {
      await request(path, { method: 'POST', body: { ...form, duracion_meses: Number(form.duracion_meses), horas_semanales: Number(form.horas_semanales) } });
      saved();
    });
  }
  return <Modal title="Crear propuesta" onClose={() => { if (!action.busy) close(); }}>
    <form className="form-stack" onSubmit={submit}>
      <Banner>El estudiante debe aceptar la propuesta para generar el convenio.</Banner>
      <div className="form-grid">
        <Field label="Fecha de inicio" type="date" name="fecha_inicio" value={form.fecha_inicio} onChange={change} min={dateOffset()} required />
        <Field label="Responder antes de" type="date" name="responder_antes_de" value={form.responder_antes_de} onChange={change} min={dateOffset()} required />
        <Field label="Duración en meses" type="number" name="duracion_meses" value={form.duracion_meses} onChange={change} min={1} required />
        <Field label="Horas semanales" type="number" name="horas_semanales" value={form.horas_semanales} onChange={change} min={1} max={30} required />
      </div>
      <Field label="Horario" name="horario" value={form.horario} onChange={change} required />
      <Field label="Subvención mensual (S/)" type="number" name="subvencion" value={form.subvencion} onChange={change} min={0} step="0.01" required />
      <ErrorBlock error={action.error} />
      <div className="modal-actions"><Button variant="ghost" onClick={close} disabled={action.busy}>Cancelar</Button>
        <Button type="submit" busy={action.busy}>Enviar propuesta</Button></div>
    </form>
  </Modal>;
}
