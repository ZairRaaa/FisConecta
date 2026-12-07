import { useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { CalendarDays, Check, Clock3, Download, FileCheck2, FileText, MapPin, Upload } from 'lucide-react';
import { query, request, rows, safeUrl } from './api.js';
import { currency, dateOffset, documentTypes, formatDate, labels, limaIso, numberOrNull, option } from './domain.js';
import { AttachmentLink, BackLink, Badge, Button, confirmAction, Empty, ErrorBlock, Field, LinkButton, Loaded, Modal, PageHeader, Pagination, updateField, useAction, useLoad, useWorkspace } from './ui.jsx';

const interviewOpen = ['programada', 'confirmada', 'reprogramacion_solicitada'];

export function Interviews() {
  const { admin } = useWorkspace();
  const [onlyUpcoming, setOnlyUpcoming] = useState(false);
  const [page, setPage] = useState(1);
  const path = `entrevistas/${query({ proximas: onlyUpcoming ? 'true' : '', page })}`;
  const state = useLoad(path, () => request(path));
  return <>
    <PageHeader title="Entrevistas" detail={admin ? 'Consulta los horarios y resultados del proceso de selección.' : 'Revisa tus próximas entrevistas y confirma tu asistencia.'} />
    <div className="surface filters"><label className="checkbox"><input type="checkbox" checked={onlyUpcoming}
      onChange={(event) => { setOnlyUpcoming(event.target.checked); setPage(1); }} /> Mostrar solo próximas entrevistas</label></div>
    <Loaded state={state}>{(data) => rows(data).length ? <>
      <div className="offer-grid">{rows(data).map((item) => <article key={item.id} className="surface list-card">
        <div className="section-heading section-tight"><span className="metric-icon"><CalendarDays size={19} /></span><Badge state={item.estado} /></div>
        <h2>{item.oferta}</h2><p>{admin ? item.estudiante : item.empresa}</p>
        <div className="offer-meta"><span><CalendarDays size={16} />{formatDate(item.inicio, true)}</span><span><Clock3 size={16} />{item.duracion_min} min</span></div>
        <LinkButton variant="secondary" to={`/entrevistas/${item.id}`}>Ver entrevista</LinkButton>
      </article>)}</div>
      <Pagination page={page} count={data.count ?? rows(data).length} next={data.next} onChange={setPage} />
    </> : <Empty title="No hay entrevistas" detail={admin ? 'Puedes programarlas desde el detalle de una postulación.' : 'Las entrevistas que coordinación programe aparecerán aquí.'} icon={CalendarDays} />}</Loaded>
  </>;
}

export function InterviewDetail() {
  const { id } = useParams();
  const { admin, notify } = useWorkspace();
  const [formType, setFormType] = useState(null);
  const state = useLoad(id, () => request(`entrevistas/${id}/`));
  const action = useAction();
  async function submitInterview(type, data) {
    await request(`entrevistas/${id}/${type}/`, { method: 'POST', body: data });
    state.reload();
    notify(type === 'confirmar' ? 'Asistencia confirmada' : 'Entrevista actualizada');
  }
  function download() {
    void action.run(async () => {
      const file = await request(`entrevistas/${id}/calendario/`, { responseType: 'blob' });
      const url = URL.createObjectURL(file);
      const link = document.createElement('a');
      link.href = url;
      link.download = `entrevista-${id}.ics`;
      link.click();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
    });
  }
  return <>
    <BackLink to="/entrevistas">Volver a entrevistas</BackLink>
    <Loaded state={state}>{(item) => <>
      <PageHeader title={item.oferta} detail={admin ? `Entrevista con ${item.estudiante}` : `Entrevista con ${item.empresa}`}
        action={<Badge state={item.estado} />} />
      <div className="detail-grid">
        <section className="surface detail-card">
          <h2>Datos de la entrevista</h2>
          <dl className="key-values">
            <div><dt>Tipo</dt><dd>{item.tipo_nombre || labels[item.tipo]}</dd></div>
            <div><dt>Fecha y hora (Lima)</dt><dd>{formatDate(item.inicio, true)}</dd></div>
            <div><dt>Duración</dt><dd>{item.duracion_min} minutos</dd></div>
            <div><dt>Modalidad</dt><dd>{item.modalidad_nombre || labels[item.modalidad]}</dd></div>
            <div><dt>Entrevistador</dt><dd>{item.entrevistador || '—'}</dd></div>
            {item.resultado && <div><dt>Resultado</dt><dd>{labels[item.resultado]}</dd></div>}
            {admin && item.puntaje != null && <div><dt>Puntaje</dt><dd>{item.puntaje}/100</dd></div>}
          </dl>
          {item.enlace_o_lugar && <p className="notice-inline flex items-center gap-2"><MapPin size={17} />{item.modalidad === 'virtual' && /^https?:\/\//i.test(item.enlace_o_lugar)
            ? <a className="text-link" href={safeUrl(item.enlace_o_lugar)} target="_blank" rel="noreferrer">Abrir videollamada</a> : item.enlace_o_lugar}</p>}
          {item.motivo_reprogramacion && <div className="article-section"><h3>Solicitud de reprogramación</h3><p>{item.motivo_reprogramacion}</p>
            {item.horarios_propuestos?.length > 0 && <p>{item.horarios_propuestos.map((value) => formatDate(value, true)).join(' · ')}</p>}</div>}
          {item.motivo_cancelacion && <div className="article-section"><h3>Motivo de cancelación</h3><p>{item.motivo_cancelacion}</p></div>}
          {admin && item.comentarios && <div className="article-section"><h3>Comentarios de evaluación</h3><p>{item.comentarios}</p></div>}
        </section>
        <section className="surface side-panel self-start"><h2>Acciones</h2>
          <LinkButton to={`/postulaciones/${item.postulacion}`} variant="secondary">Ver postulación</LinkButton>
          <Button icon={Download} variant="secondary" onClick={download} busy={action.busy}>Agregar al calendario</Button>
          {!admin && item.estado === 'programada' && <Button busy={action.busy}
            onClick={() => void action.run(() => submitInterview('confirmar'))}>Confirmar asistencia</Button>}
          {!admin && ['programada', 'confirmada'].includes(item.estado) && <Button variant="secondary"
            onClick={() => setFormType('solicitar-reprogramacion')}>Solicitar reprogramación</Button>}
          {admin && interviewOpen.includes(item.estado) && <>
            <Button variant="secondary" onClick={() => setFormType('reprogramar')}>Reprogramar</Button>
            <Button variant="secondary" onClick={() => setFormType('resultado')}>Registrar resultado</Button>
            <Button variant="ghost" onClick={() => confirmAction('¿Marcar que el estudiante no asistió?') &&
              void action.run(() => submitInterview('no-asistio'))}>Marcar ausencia</Button>
            <Button variant="danger" onClick={() => setFormType('cancelar')}>Cancelar entrevista</Button>
          </>}
          <ErrorBlock error={action.error} />
        </section>
      </div>
      {formType && <InterviewAction type={formType} item={item} close={() => setFormType(null)}
        submit={async (data) => { await submitInterview(formType, data); setFormType(null); }} />}
    </>}</Loaded>
  </>;
}

export function InterviewSchedule({ application, close, saved }) {
  const { notify } = useWorkspace();
  const [form, setForm] = useState({
    tipo: 'tecnica', inicio: dateOffset(1) + 'T10:00', duracion_min: 30, modalidad: 'virtual', enlace_o_lugar: '', entrevistador: '',
  });
  const change = updateField(setForm);
  const action = useAction();
  function submit(event) {
    event.preventDefault();
    void action.run(async () => {
      await request(`postulaciones/${application.id}/entrevistas/`, {
        method: 'POST', body: { ...form, inicio: limaIso(form.inicio), duracion_min: Number(form.duracion_min) },
      });
      notify('Entrevista programada');
      saved();
    });
  }
  return <Modal title="Programar entrevista" onClose={() => { if (!action.busy) close(); }}>
    <form className="form-stack" onSubmit={submit}>
      <div className="form-grid">
        <Field label="Tipo" name="tipo" value={form.tipo} onChange={change} options={['tecnica', 'rrhh', 'general'].map(option)} />
        <Field label="Inicio (hora de Lima)" name="inicio" type="datetime-local" value={form.inicio} onChange={change} required />
        <Field label="Duración en minutos" type="number" name="duracion_min" value={form.duracion_min} onChange={change} min={5} max={240} required />
        <Field label="Modalidad" name="modalidad" value={form.modalidad} onChange={change} options={['virtual', 'presencial'].map(option)} />
      </div>
      <Field label={form.modalidad === 'virtual' ? 'Enlace de videollamada' : 'Lugar de la entrevista'} name="enlace_o_lugar"
        type={form.modalidad === 'virtual' ? 'url' : 'text'} value={form.enlace_o_lugar} onChange={change} required />
      <Field label="Entrevistador" name="entrevistador" value={form.entrevistador} onChange={change} />
      <ErrorBlock error={action.error} />
      <div className="modal-actions"><Button variant="ghost" onClick={close} disabled={action.busy}>Cancelar</Button>
        <Button type="submit" busy={action.busy}>Programar entrevista</Button></div>
    </form>
  </Modal>;
}

function InterviewAction({ type, item, close, submit }) {
  const [form, setForm] = useState({
    motivo: '', inicio: dateOffset(1) + 'T10:00', enlace_o_lugar: item.enlace_o_lugar || '',
    horario_propuesto: '', resultado: 'aprobado', puntaje: '', comentarios: '', avanzar: false,
  });
  const change = updateField(setForm);
  const action = useAction();
  const titles = {
    'solicitar-reprogramacion': 'Solicitar reprogramación', reprogramar: 'Reprogramar entrevista',
    resultado: 'Registrar resultado', cancelar: 'Cancelar entrevista',
  };
  function send(event) {
    event.preventDefault();
    const { motivo, inicio, enlace_o_lugar, horario_propuesto, resultado, puntaje, comentarios, avanzar } = form;
    const body = {
      'solicitar-reprogramacion': { motivo, horarios_propuestos: horario_propuesto ? [limaIso(horario_propuesto)] : [] },
      reprogramar: { inicio: limaIso(inicio), ...(enlace_o_lugar && { enlace_o_lugar }) },
      resultado: { resultado, puntaje: numberOrNull(puntaje), comentarios, avanzar },
      cancelar: { motivo },
    };
    void action.run(() => submit(body[type]));
  }
  return <Modal title={titles[type]} onClose={() => { if (!action.busy) close(); }}>
    <form className="form-stack" onSubmit={send}>
      {['cancelar', 'solicitar-reprogramacion'].includes(type) && <Field label="Motivo" name="motivo" value={form.motivo}
        onChange={change} required={type !== 'cancelar'} multiline rows={3} />}
      {type === 'solicitar-reprogramacion' && <Field label="Disponibilidad sugerida (hora de Lima)" name="horario_propuesto"
        value={form.horario_propuesto} onChange={change} type="datetime-local" />}
      {type === 'reprogramar' && <>
        <Field label="Nuevo inicio (hora de Lima)" name="inicio" value={form.inicio} onChange={change} type="datetime-local" required />
        <Field label="Enlace o lugar" name="enlace_o_lugar" value={form.enlace_o_lugar} onChange={change} />
      </>}
      {type === 'resultado' && <>
        <Field label="Resultado" name="resultado" value={form.resultado} onChange={change} options={['aprobado', 'no_aprobado'].map(option)} />
        <Field label="Puntaje (0–100)" name="puntaje" value={form.puntaje} onChange={change} type="number" min={0} max={100} />
        <Field label="Comentarios internos" name="comentarios" value={form.comentarios} onChange={change} multiline rows={3} />
        <label className="checkbox"><input type="checkbox" name="avanzar" checked={form.avanzar} onChange={change} /> Actualizar también el estado de la postulación</label>
      </>}
      <ErrorBlock error={action.error} />
      <div className="modal-actions"><Button variant="ghost" onClick={close} disabled={action.busy}>Volver</Button>
        <Button type="submit" busy={action.busy}>{titles[type]}</Button></div>
    </form>
  </Modal>;
}

const agreementStates = ['borrador', 'en_validacion', 'observado', 'aprobado', 'rechazado', 'finalizado'];

export function Agreements() {
  const { admin } = useWorkspace();
  const [page, setPage] = useState(1);
  const [status, setStatus] = useState('');
  const path = `convenios/${query({ page, estado: status })}`;
  const state = useLoad(path, () => request(path));
  return <>
    <PageHeader title={admin ? 'Convenios' : 'Mis convenios'}
      detail={admin ? 'Revisa los documentos y valida las condiciones de prácticas.' : 'Completa los datos y documentos de tu convenio de prácticas.'} />
    <div className="surface filters compact-filters"><Field label="Estado" value={status}
      onChange={(event) => { setStatus(event.target.value); setPage(1); }} options={ [['', 'Todos los estados'], ...agreementStates.map(option)] } /></div>
    <Loaded state={state}>{(data) => rows(data).length ? <>
      <div className="surface table-wrap"><table>
        <thead><tr><th>Convenio</th>{admin && <th>Estudiante</th>}<th>Inicio</th><th>Estado</th><th>Acciones</th></tr></thead>
        <tbody>{rows(data).map((item) => <tr key={item.id}>
          <td><Link to={`/convenios/${item.id}`} className="table-main">{item.oferta}</Link><small>{item.empresa}</small></td>
          {admin && <td>{item.estudiante}</td>}<td>{formatDate(item.fecha_inicio)}</td>
          <td><Badge state={item.estado} /></td><td><LinkButton to={`/convenios/${item.id}`} variant="ghost">Ver convenio</LinkButton></td>
        </tr>)}</tbody>
      </table></div>
      <Pagination page={page} count={data.count ?? rows(data).length} next={data.next} onChange={setPage} />
    </> : <Empty title="No hay convenios para mostrar" icon={FileCheck2}
      detail="El convenio se genera cuando el estudiante acepta una propuesta de prácticas." />}</Loaded>
  </>;
}

export function AgreementDetail() {
  const { id } = useParams();
  const state = useLoad(id, async () => {
    const path = `convenios/${id}/`;
    const [agreement, validation, history] = await Promise.all([request(path), request(path + 'validacion/'), request(path + 'historial/')]);
    return { agreement, validation, history };
  });
  return <>
    <BackLink to="/convenios">Volver a convenios</BackLink>
    <Loaded state={state}>{(data) => <AgreementBody key={id} {...data} reload={state.reload} />}</Loaded>
  </>;
}

function AgreementBody({ agreement, validation, history, reload }) {
  const { admin, notify } = useWorkspace();
  const [modal, setModal] = useState(null);
  const action = useAction();
  const path = `convenios/${agreement.id}/`;
  const editable = ['borrador', 'observado'].includes(agreement.estado);
  const reviewing = admin && agreement.estado === 'en_validacion';
  function execute(endpoint, body, method = 'POST') {
    void action.run(async () => {
      await request(path + endpoint, { method, body });
      notify('Convenio actualizado');
      setModal(null);
      reload();
    });
  }
  return <>
    <PageHeader title={agreement.oferta} detail={[agreement.empresa, admin && agreement.estudiante].filter(Boolean).join(' · ')}
      action={<Badge state={agreement.estado} />} />
    <div className="detail-grid">
      <div className="aside-stack">
        <section className="surface detail-card">
          <div className="section-heading section-tight"><h2>Datos del convenio</h2>
            {editable && <Button variant="secondary" onClick={() => setModal({ type: 'editar' })}>Completar datos</Button>}</div>
          <dl className="key-values">
            <div><dt>Periodo</dt><dd>{formatDate(agreement.fecha_inicio)} – {formatDate(agreement.fecha_fin)}</dd></div>
            <div><dt>Jornada</dt><dd>{agreement.horas_semanales} h semanales · {agreement.horas_diarias} h diarias</dd></div>
            <div><dt>Subvención</dt><dd>{currency(agreement.subvencion)}</dd></div>
            <div><dt>Tutor de la empresa</dt><dd>{agreement.tutor_empresa_nombre || 'Pendiente'}</dd></div>
            <div><dt>Tutor académico</dt><dd>{agreement.tutor_academico_nombre || 'Pendiente'}</dd></div>
            <div><dt>Póliza</dt><dd>{agreement.poliza_numero || 'Pendiente'}</dd></div>
          </dl>
          {agreement.observaciones?.length > 0 && <div className="article-section"><h3>Observaciones</h3><ul>{agreement.observaciones.map((value, i) => <li key={i}>{value}</li>)}</ul></div>}
          {agreement.motivo_rechazo && <div className="article-section"><h3>Motivo de rechazo</h3><p>{agreement.motivo_rechazo}</p></div>}
        </section>
        <section className="surface detail-card">
          <div className="section-heading section-tight"><h2>Documentos requeridos</h2>
            {editable && <Button icon={Upload} variant="secondary" onClick={() => setModal({ type: 'subir' })}>Subir documento</Button>}</div>
          {Object.entries(documentTypes).map(([type, title]) => {
            const doc = agreement.documentos?.find((item) => item.tipo === type);
            return <div className="mini-row document-row" key={type}>
              <div className="company-line"><FileText size={19} /><div><strong>{title}</strong>
                <small>{doc?.comentario || doc?.nombre_archivo || (doc ? 'Documento adjunto' : 'Sin documento')}</small></div></div>
              <div className="flex flex-wrap items-center gap-2">
                {doc && <Badge state={doc.estado} />}
                <AttachmentLink value={doc?.archivo_url} filename={`${title}.pdf`}>Abrir PDF</AttachmentLink>
                {doc && reviewing && <Button variant="ghost" onClick={() => setModal({ type: 'revisar', doc })}>Revisar</Button>}
                {doc && editable && <Button variant="ghost" disabled={action.busy}
                  onClick={() => confirmAction('¿Quitar este documento del convenio?') && execute(`documentos/${doc.id}/`, undefined, 'DELETE')}>Quitar</Button>}
              </div>
            </div>;
          })}
        </section>
        {history.length > 0 && <section className="surface detail-card"><h2>Historial</h2>
          <ul className="checklist">{history.map((entry, index) => <li key={index}><Check size={16} /> <span>{entry.estado_nuevo_nombre || labels[entry.estado_nuevo]}
            <small className="block muted">{formatDate(entry.creado_en, true)} {entry.comentario && `· ${entry.comentario}`}</small></span></li>)}</ul></section>}
      </div>
      <div className="aside-stack">
        <section className="surface side-panel">
          <h2>Validación del convenio</h2>
          <ul className="checklist">{validation.reglas.map((rule) => <li key={rule.regla} className={rule.ok ? 'done' : ''}>
            {rule.ok ? <Check size={16} /> : <span className="check-pending" />}<span>{rule.nombre}{rule.detalle && <small className="block muted">{rule.detalle}</small>}</span></li>)}</ul>
          {!admin && editable && <Button busy={action.busy} onClick={() => execute('enviar-a-validacion/')}>Enviar a validación</Button>}
          {reviewing && <>
            <Button busy={action.busy} onClick={() => confirmAction('¿Aprobar este convenio de prácticas?') && execute('aprobar/')}>Aprobar convenio</Button>
            <Button variant="secondary" onClick={() => setModal({ type: 'observar' })}>Enviar observaciones</Button>
            <Button variant="danger" onClick={() => setModal({ type: 'rechazar' })}>Rechazar convenio</Button>
          </>}
          {admin && agreement.estado === 'aprobado' && <Button busy={action.busy}
            onClick={() => confirmAction('¿Marcar el convenio como finalizado?') && execute('finalizar/')}>Finalizar convenio</Button>}
          {!modal && <ErrorBlock error={action.error} />}
        </section>
      </div>
    </div>
    {modal && <AgreementForm key={modal.type + (modal.doc?.id || '')} modal={modal} agreement={agreement} admin={admin}
      action={action} execute={execute} close={() => { if (!action.busy) setModal(null); }} />}
  </>;
}

const studentFields = [
  ['tutor_academico_nombre', 'Tutor académico'], ['tutor_academico_email', 'Correo del tutor académico', 'email'],
  ['poliza_aseguradora', 'Aseguradora'], ['poliza_numero', 'Número de póliza'], ['poliza_vigente_hasta', 'Vigencia de la póliza', 'date'],
];
const adminFields = [
  ['fecha_inicio', 'Fecha de inicio', 'date'], ['fecha_fin', 'Fecha de fin', 'date'],
  ['horas_semanales', 'Horas semanales', 'number'], ['horas_diarias', 'Horas diarias', 'number'],
  ['horario', 'Horario'], ['subvencion', 'Subvención mensual (S/)', 'number'],
  ['tutor_empresa_nombre', 'Tutor de la empresa'], ['tutor_empresa_cargo', 'Cargo del tutor'],
  ['tutor_empresa_email', 'Correo del tutor de la empresa', 'email'],
];

function AgreementForm({ modal, agreement, admin, action, execute, close }) {
  const fields = admin ? [...adminFields, ...studentFields] : studentFields;
  const [form, setForm] = useState(() => ({
    ...Object.fromEntries(fields.map(([key]) => [key, agreement[key] ?? ''])),
    tipo: Object.keys(documentTypes)[0], estado: 'aprobado', comentario: '', motivo: '', file: null,
  }));
  const change = updateField(setForm);
  const { type, doc } = modal;
  const titles = { editar: 'Completar datos del convenio', subir: 'Subir documento', revisar: 'Revisar documento', observar: 'Enviar observaciones', rechazar: 'Rechazar convenio' };

  function submit(event) {
    event.preventDefault();
    if (type === 'editar') {
      const data = Object.fromEntries(fields.map(([key, , inputType]) =>
        [key, inputType === 'date' && !form[key] ? null : form[key]]));
      execute('', data, 'PATCH');
    } else if (type === 'subir') {
      const body = new FormData();
      body.set('tipo', form.tipo);
      body.set('archivo', form.file);
      execute('documentos/', body);
    } else if (type === 'revisar') {
      execute(`documentos/${doc.id}/revisar/`, { estado: form.estado, comentario: form.comentario });
    } else if (type === 'observar') {
      execute('observar/', { observaciones: form.comentario.split('\n').map((value) => value.trim()).filter(Boolean) });
    } else {
      execute('rechazar/', { motivo: form.motivo });
    }
  }
  return <Modal title={titles[type]} onClose={close}>
    <form className="form-stack" onSubmit={submit}>
      {type === 'editar' && <div className="form-grid">{fields.map(([key, label, inputType]) => <Field key={key} label={label}
        name={key} type={inputType} value={form[key]} onChange={change} step={inputType === 'number' ? '0.01' : undefined} />)}</div>}
      {type === 'subir' && <>
        <Field label="Tipo de documento" name="tipo" value={form.tipo} onChange={change} options={Object.entries(documentTypes)} />
        <Field label="Archivo PDF"><input type="file" accept=".pdf,application/pdf" required
          onChange={(event) => setForm({ ...form, file: event.target.files[0] || null })} /></Field>
      </>}
      {type === 'revisar' && <>
        <p className="muted">{documentTypes[doc.tipo]}</p>
        <Field label="Estado del documento" name="estado" value={form.estado} onChange={change} options={['aprobado', 'observado'].map(option)} />
        <Field label="Comentario" name="comentario" value={form.comentario} onChange={change} required={form.estado === 'observado'} multiline rows={3} />
      </>}
      {type === 'observar' && <Field label="Observaciones" name="comentario" value={form.comentario} onChange={change} required multiline hint="Una observación por línea." />}
      {type === 'rechazar' && <Field label="Motivo del rechazo" name="motivo" value={form.motivo} onChange={change} required multiline />}
      <ErrorBlock error={action.error} />
      <div className="modal-actions"><Button variant="ghost" onClick={close} disabled={action.busy}>Cancelar</Button>
        <Button type="submit" busy={action.busy} disabled={type === 'subir' && !form.file}>Confirmar</Button></div>
    </form>
  </Modal>;
}
