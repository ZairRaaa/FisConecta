import { useState } from 'react';
import { Link, useNavigate, useParams, useSearchParams } from 'react-router-dom';
import { ArrowRight, BriefcaseBusiness, Building2, CalendarDays, Clock3, Edit3, ExternalLink, Eye, MapPin, Monitor, Plus, Search, Send, Users, WalletCards } from 'lucide-react';
import { getAll, query, request, rows, safeUrl } from './api.js';
import { companyName, currency, dataOptions, dateOffset, formatDate, initials, labels, modalities, numberOrNull, offerTypes, option } from './domain.js';
import { BackLink, Badge, Banner, Button, confirmAction, Empty, ErrorBlock, Field, LinkButton, Loaded, Metric, Modal, PageHeader, Pagination, updateField, useAction, useLoad, useWorkspace } from './ui.jsx';

const blankFilters = { search: '', area: '', modalidad: '', ubicacion: '' };
const tabs = [['activa', 'Activas'], ['borrador', 'Borradores'], ['cerrada', 'Cerradas']];
const studentOffers = '/ofertas';
const adminOffers = '/admin/ofertas';

export function OfferCard({ offer, preview = false, apply = true }) {
  const link = `/ofertas/${offer.id}`;
  return <article className="surface offer-card">
    <div className="offer-card-top">
      <span className="company-mark">{offer.empresa_iniciales || initials(companyName(offer)) || <Building2 size={20} />}</span>
      <div className="offer-badges"><Badge tone="teal">{offer.area || 'Área por definir'}</Badge>
        {offer.cierra_pronto && <Badge tone="amber">Cierra pronto</Badge>}</div>
    </div>
    <h2>{preview ? offer.titulo || 'Título del puesto' : <Link to={link}>{offer.titulo}</Link>}</h2>
    <p className="offer-company">{companyName(offer) || 'Empresa por definir'}</p>
    <div className="offer-meta"><span><Monitor size={15} />{offer.modalidad_nombre || labels[offer.modalidad] || 'Modalidad'}</span>
      <span><MapPin size={15} />{offer.ubicacion || 'Ubicación'}</span></div>
    <div className="offer-card-foot">
      <div className="deadline"><CalendarDays size={17} /><span><small>Fecha límite</small><strong>{formatDate(offer.fecha_limite)}</strong></span></div>
      <div className="flex flex-wrap items-center gap-2">
        {preview ? <><span className="btn btn-ghost">Ver detalle</span><span className="btn btn-primary">Postular</span></>
          : <><LinkButton to={link} variant="ghost">Ver detalle</LinkButton>{apply && <LinkButton to={link + '?postular=1'}>Postular</LinkButton>}</>}
      </div>
    </div>
  </article>;
}

export function Offers() {
  const { admin } = useWorkspace();
  const [params, setParams] = useSearchParams();
  const status = params.get('estado') || 'activa';
  const page = Math.max(1, Number(params.get('page')) || 1);
  const filters = Object.fromEntries(Object.keys(blankFilters).map((key) => [key, params.get(key) || '']));
  const [search, setSearch] = useState(filters.search);
  const [locationFilter, setLocationFilter] = useState(filters.ubicacion);
  const path = `ofertas/${query({ ...filters, estado: admin ? status : '', page })}`;
  const state = useLoad(path, () => request(path));
  const areas = useLoad('areas', () => admin ? [] : getAll('catalogos/areas/'));
  const metrics = useLoad('metricas-ofertas', async () => {
    if (!admin) return null;
    const [panel, offers, applications] = await Promise.all([
      request('panel/indicadores/'), getAll('ofertas/'), getAll('postulaciones/'),
    ]);
    return { panel, offers, applications };
  });

  function setFilters(values) {
    const next = { ...filters, estado: admin ? status : '', ...values };
    setParams(new URLSearchParams(query(next)));
  }

  function searchOffers(event) {
    event.preventDefault();
    setFilters({ search: search.trim(), ubicacion: locationFilter.trim() });
  }

  const metricData = metrics.data;
  const titles = admin ? {
    title: 'Ofertas y postulaciones',
    detail: 'Publica oportunidades y revisa las postulaciones de los estudiantes.',
  } : {
    title: 'Ofertas',
    detail: 'Encuentra prácticas y empleos para estudiantes y egresados de Ingeniería de Sistemas.',
  };

  return <>
    <PageHeader {...titles} action={admin && <LinkButton to={adminOffers + '/nueva'} icon={Plus}>Publicar oferta</LinkButton>} />
    {admin && <div className="metrics metrics-four">
      <Metric title="Ofertas activas" value={metricData?.panel.ofertas_activas ?? '—'} icon={BriefcaseBusiness} />
      <Metric title="Candidatos en proceso" value={metricData?.panel.candidatos ?? '—'} icon={Users} tone="teal" />
      <Metric title="Postulaciones sin revisar" value={metricData?.panel.postulaciones_sin_revisar ?? '—'} icon={Send} />
      <Metric title="Ofertas por vencer" value={metricData?.panel.ofertas_por_vencer ?? '—'} icon={Clock3} tone="amber" />
    </div>}
    {admin && <ErrorBlock error={metrics.error} retry={metrics.reload} />}
    {!admin && <form className="surface filters" onSubmit={searchOffers}>
      <div className="search-row"><label className="search-field"><Search size={19} /><input aria-label="Buscar ofertas"
        placeholder="Buscar por cargo, empresa o palabra clave" value={search} onChange={(event) => setSearch(event.target.value)} /></label>
        <Button type="submit">Buscar</Button></div>
      <div className="filter-row">
        <Field label="Área" value={filters.area} onChange={(event) => setFilters({ area: event.target.value })}
          options={ [['', 'Todas las áreas'], ...dataOptions(areas.data || [], 'slug')] } />
        <Field label="Modalidad" value={filters.modalidad} onChange={(event) => setFilters({ modalidad: event.target.value })}
          options={ [['', 'Todas las modalidades'], ...modalities.map(option)] } />
        <Field label="Ubicación" placeholder="Todas las ubicaciones" value={locationFilter}
          onChange={(event) => setLocationFilter(event.target.value)} />
        <Button variant="ghost" onClick={() => { setSearch(''); setLocationFilter(''); setParams({}); }}>Limpiar filtros</Button>
      </div>
      <ErrorBlock error={areas.error} retry={areas.reload} />
    </form>}
    <section className={admin ? 'surface admin-table-panel' : ''} aria-label={admin ? 'Gestión de ofertas' : 'Ofertas disponibles'}>
      {admin && <div className="table-toolbar">
        <div className="tabs" aria-label="Estado de la oferta">{tabs.map(([value, name]) => <button key={value} type="button"
          className={status === value ? 'tab tab-active' : 'tab'} aria-pressed={status === value}
          onClick={() => setFilters({ estado: value })}>{name}{metricData ? ` (${metricData.offers.filter((item) => item.estado === value).length})` : ''}</button>)}</div>
        <form onSubmit={searchOffers} className="compact-search"><label className="search-field"><Search size={16} />
          <input aria-label="Buscar por oferta o empresa" placeholder="Buscar por oferta o empresa" value={search} onChange={(event) => setSearch(event.target.value)} /></label>
          <button type="submit" className="icon-button" aria-label="Buscar"><ArrowRight size={17} /></button></form>
      </div>}
      <Loaded state={state}>{(data) => {
        const offers = rows(data);
        return <>
          {!admin && <div className="section-heading"><h2>{data.count ?? offers.length} {(data.count ?? offers.length) === 1 ? 'oferta disponible' : 'ofertas disponibles'}</h2>
            <span>Ordenadas por fecha límite más próxima</span></div>}
          {offers.length ? (admin ? <div className="table-wrap"><table>
            <thead><tr><th>Oferta</th><th>Fecha límite</th><th>Candidatos</th><th>Estado</th><th>Acciones</th></tr></thead>
            <tbody>{offers.map((offer) => <tr key={offer.id}>
              <td><Link to={`/ofertas/${offer.id}`} className="table-main">{offer.titulo}</Link><small>{companyName(offer)} · {offer.area}</small></td>
              <td className="whitespace-nowrap">{formatDate(offer.fecha_limite)}</td>
              <td><span className="table-count"><Users size={15} />{metricData ? metricData.applications.filter((item) => item.oferta.id === offer.id).length : '—'}</span></td>
              <td><Badge state={offer.estado} /></td>
              <td><div className="table-actions"><Link to={`${adminOffers}/${offer.id}/candidatos`}>Ver candidatos</Link>
                <Link to={`${adminOffers}/${offer.id}/editar`} className="icon-button" aria-label={`Editar ${offer.titulo}`}><Edit3 size={16} /></Link></div></td>
            </tr>)}</tbody>
          </table></div> : <div className="offer-grid">{offers.map((offer) => <OfferCard key={offer.id} offer={offer} />)}</div>)
            : <Empty title={admin ? 'No hay ofertas en este estado' : 'No encontramos ofertas'} icon={BriefcaseBusiness}
              detail="Prueba con otro filtro o consulta las opciones disponibles."
              action={admin && status === 'borrador' && <LinkButton to={adminOffers + '/nueva'}>Crear una oferta</LinkButton>} />}
          <Pagination page={page} count={data.count ?? offers.length} next={data.next} onChange={(value) => setFilters({ page: value })} />
        </>;
      }}</Loaded>
    </section>
  </>;
}

export function OfferDetail() {
  const { id } = useParams();
  const { admin } = useWorkspace();
  const state = useLoad(id, async () => {
    const [offer, applications] = await Promise.all([
      request(`ofertas/${id}/`),
      admin ? null : request(`postulaciones/${query({ oferta: id })}`),
    ]);
    return { offer, application: rows(applications).find((item) => item.oferta.id === Number(id)) };
  });
  return <>
    <BackLink to={admin ? adminOffers : studentOffers}>Volver a ofertas</BackLink>
    <Loaded state={state}>{({ offer, application }) => <OfferDescription key={id} offer={offer} application={application} reload={state.reload} />}</Loaded>
  </>;
}

function OfferDescription({ offer, application, reload }) {
  const { admin, notify } = useWorkspace();
  const navigate = useNavigate();
  const [params, setParams] = useSearchParams();
  const action = useAction();
  const apply = useAction();
  const showApply = !admin && !application && params.get('postular') === '1';

  function runOfferAction(type, message) {
    void action.run(async () => {
      const result = await request(`ofertas/${offer.id}/${type ? type + '/' : ''}`, { method: type ? 'POST' : 'DELETE' });
      notify(message);
      if (type === 'duplicar') navigate(`${adminOffers}/${result.id}/editar`);
      else if (!type) navigate(adminOffers + '?estado=borrador');
      else reload();
    });
  }

  function sendApplication() {
    void apply.run(async () => {
      const data = await request(`ofertas/${offer.id}/postular/`, { method: 'POST' });
      notify('Postulación enviada');
      navigate(`/postulaciones/${data.id}`);
    });
  }

  const company = offer.empresa;
  const companyLink = safeUrl(company?.sitio_web);
  return <div className="detail-grid">
    <article className="surface detail-card">
      <div className="flex flex-wrap gap-2"><Badge tone="teal">{offer.tipo_nombre || labels[offer.tipo]}</Badge><Badge>{offer.area}</Badge></div>
      <h1 className="detail-title">{offer.titulo}</h1>
      <p className="detail-subtitle">{companyName(offer)}{offer.publicada_en ? ` · Publicada el ${formatDate(offer.publicada_en)}` : ''}</p>
      <div className="detail-meta">
        <span><Monitor size={17} />{offer.modalidad_nombre || labels[offer.modalidad]}</span>
        <span><MapPin size={17} />{offer.ubicacion}</span>
        <span><Clock3 size={17} />{offer.duracion_meses} meses · {offer.horas_semanales} h semanales</span>
        {offer.subvencion && <span><WalletCards size={17} />{currency(offer.subvencion)} mensuales</span>}
      </div>
      <hr />
      <div className="article-section"><h2>Descripción</h2><p>{offer.descripcion}</p></div>
      {[['Funciones', offer.funciones_lista], ['Requisitos', offer.requisitos_lista]].map(([title, items]) =>
        items?.length > 0 && <div className="article-section" key={title}><h2>{title}</h2><ul>{items.map((item, index) => <li key={index}>{item}</li>)}</ul></div>)}
      {offer.deseable && <div className="article-section"><h2>Deseable</h2><p>{offer.deseable}</p></div>}
    </article>
    <div className="aside-stack">
      <section className="surface side-panel deadline-panel">
        <div className="deadline"><CalendarDays size={22} /><span><small>Fecha límite para postular</small><strong>{formatDate(offer.fecha_limite)}</strong></span></div>
        {admin ? <>
          <Badge state={offer.estado} />
          <LinkButton to={`${adminOffers}/${offer.id}/candidatos`} variant="secondary" icon={Users}>Ver candidatos</LinkButton>
          <LinkButton to={`${adminOffers}/${offer.id}/editar`} variant="secondary" icon={Edit3}>Editar oferta</LinkButton>
          {offer.estado === 'borrador' && <Button busy={action.busy} onClick={() => runOfferAction('publicar', 'Oferta publicada')}>Publicar oferta</Button>}
          {offer.estado === 'activa' && <Button busy={action.busy} variant="secondary" onClick={() => confirmAction('¿Cerrar esta oferta?') && runOfferAction('cerrar', 'Oferta cerrada')}>Cerrar oferta</Button>}
          <Button busy={action.busy} variant="ghost" onClick={() => runOfferAction('duplicar', 'Borrador duplicado')}>Duplicar como borrador</Button>
          {offer.estado === 'borrador' && <Button busy={action.busy} variant="danger" onClick={() => confirmAction('¿Eliminar este borrador?') && runOfferAction('', 'Borrador eliminado')}>Eliminar borrador</Button>}
          <ErrorBlock error={action.error} />
        </> : <>
          <Badge tone={offer.cierra_pronto ? 'amber' : 'teal'}>{offer.dias_restantes === 0 ? 'Último día para postular' : `Quedan ${offer.dias_restantes ?? 0} días para postular`}</Badge>
          {application ? <LinkButton to={`/postulaciones/${application.id}`} variant="secondary">Ver mi postulación</LinkButton>
            : <Button icon={Send} onClick={() => setParams({ postular: '1' })}>Postular</Button>}
          <p>Al postular se enviará una copia de tu perfil técnico a coordinación.</p>
        </>}
      </section>
      {company && typeof company === 'object' && <section className="surface side-panel">
        <h2>Sobre la empresa</h2>
        <div className="company-line"><span className="company-mark">{company.iniciales || initials(company.nombre_comercial)}</span>
          <div><strong>{company.nombre_comercial}</strong><small>{[company.sector, company.colaboradores && `${company.colaboradores} colaboradores`].filter(Boolean).join(' · ')}</small></div></div>
        {company.descripcion && <p>{company.descripcion}</p>}
        {company.ubicacion && <span className="muted text-sm">{company.ubicacion}</span>}
        {companyLink && <a href={companyLink} className="text-link" target="_blank" rel="noreferrer">Sitio web de la empresa <ExternalLink size={14} /></a>}
      </section>}
    </div>
    {showApply && <Modal title="Enviar mi postulación" onClose={() => { if (!apply.busy) setParams({}); }}>
      <p className="muted">Se compartirá el perfil que tienes guardado para <strong>{offer.titulo}</strong>.</p>
      <ErrorBlock error={apply.error} />
      <div className="modal-actions"><LinkButton to="/perfil" variant="ghost">Revisar mi perfil</LinkButton>
        <Button busy={apply.busy} icon={Send} onClick={sendApplication}>Enviar postulación</Button></div>
    </Modal>}
  </div>;
}

const offerDefaults = {
  titulo: '', empresa: '', area: '', tipo: 'practica_preprofesional', modalidad: 'hibrido', ubicacion: '',
  duracion_meses: 6, horas_semanales: 30, subvencion: '', descripcion: '', funciones: '', requisitos: '', deseable: '',
};
const activeFields = ['fecha_limite', 'descripcion', 'funciones', 'requisitos', 'deseable'];

export function OfferEditor() {
  const { id } = useParams();
  const state = useLoad(id || 'nueva', async () => {
    const [companies, areas, offer] = await Promise.all([
      getAll('empresas/'), getAll('catalogos/areas/'), id ? request(`ofertas/${id}/`) : null,
    ]);
    return { companies, areas, offer };
  });
  return <>
    <BackLink to={adminOffers}>Volver a ofertas</BackLink>
    <PageHeader title={id ? 'Editar oferta' : 'Publicar oferta'} detail={id ? 'Actualiza los datos de la oportunidad.' : 'Completa los datos. Los estudiantes verán la oferta cuando la publiques.'} />
    <Loaded state={state}>{(data) => <OfferForm key={id || 'nueva'} {...data} />}</Loaded>
  </>;
}

function OfferForm({ companies, areas, offer }) {
  const { demo, notify } = useWorkspace();
  const navigate = useNavigate();
  const [draftId, setDraft] = useState(offer?.id);
  const [form, setForm] = useState(() => ({
    ...offerDefaults, fecha_limite: dateOffset(21), ...Object.fromEntries(Object.keys(offerDefaults)
      .filter((key) => offer && typeof offer[key] !== 'object').map((key) => [key, offer[key] ?? ''])),
    ...(offer && { fecha_limite: offer.fecha_limite, empresa: offer.empresa?.id || '', area: areas.find((item) => item.nombre === offer.area)?.id || '' }),
  }));
  const change = updateField(setForm);
  const action = useAction();
  const readLimited = offer && offer.estado !== 'borrador';
  const company = companies.find((item) => item.id === Number(form.empresa));
  const preview = { ...form, empresa: company, empresa_iniciales: company?.iniciales, area: areas.find((item) => item.id === Number(form.area))?.nombre };
  const companyOptions = companies.filter((item) => item.activo || item.id === Number(form.empresa));

  function submit(event) {
    event.preventDefault();
    const publish = event.nativeEvent.submitter?.value === 'publish';
    void action.run(async () => {
      const payload = Object.fromEntries(Object.entries(form).filter(([key]) => !readLimited || activeFields.includes(key)));
      if (!readLimited) {
        for (const key of ['empresa', 'area', 'horas_semanales', 'duracion_meses']) payload[key] = Number(form[key]);
        payload.subvencion = numberOrNull(form.subvencion) === null ? null : form.subvencion;
      }
      const saved = await request(draftId ? `ofertas/${draftId}/` : 'ofertas/', { method: draftId ? 'PATCH' : 'POST', body: payload });
      setDraft(saved.id);
      if (publish) await request(`ofertas/${saved.id}/publicar/`, { method: 'POST' });
      notify(publish ? 'Oferta publicada. Ya es visible para los estudiantes.' : readLimited ? 'Oferta actualizada' : 'Borrador guardado');
      navigate(adminOffers + (publish || offer?.estado === 'activa' ? '' : `?estado=${offer?.estado || 'borrador'}`));
    });
  }

  function fillExample() {
    const exampleCompany = companies.find((item) => item.nombre_comercial === 'Andina Soft') || companyOptions[0];
    const exampleArea = areas.find((item) => item.slug === 'desarrollo-de-software') || areas[0];
    setForm({
      ...offerDefaults, titulo: 'Practicante de desarrollo backend', empresa: exampleCompany?.id || '',
      area: exampleArea?.id || '', ubicacion: 'Lima · Miraflores', subvencion: '1400.00', fecha_limite: dateOffset(21),
      descripcion: 'Únete al equipo de plataformas para construir servicios web con mentoría y un plan de aprendizaje.',
      funciones: 'Desarrollar APIs REST.\nDiseñar consultas en PostgreSQL.\nEscribir pruebas de integración.',
      requisitos: 'Últimos ciclos de Ingeniería de Sistemas.\nConocimientos de programación, SQL y Git.',
    });
  }

  return <div className="split-editor">
    <form className="surface form-panel form-stack" onSubmit={submit}>
      {demo && !offer && <div className="form-intro"><Button variant="ghost" onClick={fillExample}>Cargar ejemplo de Figma</Button></div>}
      {!companyOptions.length && <Banner>Registra una <Link to="/admin/empresas">empresa activa</Link> antes de crear una oferta.</Banner>}
      {!areas.length && <Banner>El catálogo de áreas está vacío. Carga las áreas en Django para continuar.</Banner>}
      {readLimited && <Banner>En esta etapa se pueden editar la fecha límite, la descripción, las funciones y los requisitos.</Banner>}
      <Field label="Título del puesto" name="titulo" value={form.titulo} onChange={change} required maxLength={120} disabled={readLimited} />
      <div className="form-grid">
        <Field label="Empresa" name="empresa" value={form.empresa} onChange={change} required disabled={readLimited}
          options={ [['', 'Seleccionar empresa'], ...companyOptions.map((item) => [item.id, item.nombre_comercial])] } />
        <Field label="Área" name="area" value={form.area} onChange={change} required disabled={readLimited}
          options={ [['', readLimited ? offer.area : 'Seleccionar área'], ...dataOptions(areas)] } />
        <Field label="Tipo de oferta" name="tipo" value={form.tipo} onChange={change} disabled={readLimited} options={offerTypes.map(option)} />
        <Field label="Modalidad" name="modalidad" value={form.modalidad} onChange={change} disabled={readLimited} options={modalities.map(option)} />
        <Field label="Ubicación" name="ubicacion" value={form.ubicacion} onChange={change} required placeholder="Ej. Huancayo" maxLength={100} disabled={readLimited} />
        <Field label="Fecha límite" type="date" name="fecha_limite" value={form.fecha_limite} onChange={change} required />
        <Field label="Duración en meses" type="number" name="duracion_meses" value={form.duracion_meses} onChange={change} required min={1} max={120} disabled={readLimited} />
        <Field label="Horas por semana" type="number" name="horas_semanales" value={form.horas_semanales} onChange={change}
          required min={1} max={form.tipo === 'practica_preprofesional' ? 30 : 168} disabled={readLimited} />
      </div>
      <Field label="Subvención mensual (S/)" type="number" name="subvencion" value={form.subvencion} onChange={change} min={0} max={999999.99} step="0.01" disabled={readLimited} />
      <Field label="Descripción" name="descripcion" value={form.descripcion} onChange={change} multiline required />
      <Field label="Funciones" name="funciones" value={form.funciones} onChange={change} multiline required hint="Escribe una función por línea." />
      <Field label="Requisitos" name="requisitos" value={form.requisitos} onChange={change} multiline required hint="Escribe un requisito por línea." />
      <Field label="Deseable" name="deseable" value={form.deseable} onChange={change} multiline rows={2} />
      <ErrorBlock error={action.error} />
      <div className="form-actions">
        <Button type="submit" variant={readLimited ? 'primary' : 'secondary'} busy={action.busy}
          disabled={!companyOptions.length && !readLimited}>{readLimited ? 'Guardar cambios' : 'Guardar borrador'}</Button>
        {!readLimited && <Button type="submit" value="publish" busy={action.busy} icon={Send}
          disabled={!companyOptions.length || !areas.length}>Publicar oferta</Button>}
      </div>
    </form>
    <aside className="offer-preview"><h2><Eye size={19} /> Vista previa para estudiantes</h2>
      <OfferCard offer={preview} preview /><p>Así aparecerá en el listado de ofertas.</p></aside>
  </div>;
}

const companyDefaults = {
  razon_social: '', nombre_comercial: '', ruc: '', sector: '', colaboradores: '', descripcion: '',
  sitio_web: '', ubicacion: '', contacto_nombre: '', contacto_email: '', activo: true,
};

export function Companies() {
  const [active, setActive] = useState(null);
  const [search, setSearch] = useState('');
  const [filter, setFilter] = useState('');
  const { notify } = useWorkspace();
  const state = useLoad(filter, () => getAll(`empresas/${query({ search: filter })}`));
  return <>
    <PageHeader title="Empresas" detail="Gestiona las organizaciones que publican oportunidades de prácticas."
      action={<Button icon={Plus} onClick={() => setActive(companyDefaults)}>Registrar empresa</Button>} />
    <form className="surface filters search-row company-search" onSubmit={(event) => { event.preventDefault(); setFilter(search.trim()); }}>
      <label className="search-field"><Search size={18} /><input aria-label="Buscar empresas" placeholder="Buscar por nombre o RUC" value={search} onChange={(event) => setSearch(event.target.value)} /></label>
      <Button type="submit">Buscar</Button>
    </form>
    <Loaded state={state}>{(companies) => companies.length ? <div className="surface table-wrap company-table"><table>
      <thead><tr><th>Empresa</th><th>RUC</th><th>Sector</th><th>Ubicación</th><th>Estado</th><th>Acciones</th></tr></thead>
      <tbody>{companies.map((company) => <tr key={company.id}>
        <td data-label="Empresa"><div className="company-line"><span className="company-mark">{company.iniciales || initials(company.nombre_comercial)}</span>
          <div><strong>{company.nombre_comercial}</strong><small>{company.razon_social}</small></div></div></td>
        <td data-label="RUC">{company.ruc}</td><td data-label="Sector">{company.sector || '—'}</td>
        <td data-label="Ubicación">{company.ubicacion || '—'}</td>
        <td data-label="Estado"><Badge tone={company.activo ? 'teal' : 'neutral'}>{company.activo ? 'Activa' : 'Inactiva'}</Badge></td>
        <td data-label="Acciones"><Button icon={Edit3} variant="ghost" onClick={() => setActive(company)}>Editar</Button></td>
      </tr>)}</tbody>
    </table></div> : <Empty title="No encontramos empresas" icon={Building2} />}</Loaded>
    {active && <CompanyForm company={active} close={() => setActive(null)} saved={() => { notify('Empresa guardada'); setActive(null); state.reload(); }} />}
  </>;
}

function CompanyForm({ company, close, saved }) {
  const [form, setForm] = useState(() => Object.fromEntries(Object.entries(companyDefaults).map(([key, value]) => [key, company[key] ?? value])));
  const action = useAction();
  const change = updateField(setForm);
  function submit(event) {
    event.preventDefault();
    void action.run(async () => {
      await request(company.id ? `empresas/${company.id}/` : 'empresas/', {
        method: company.id ? 'PATCH' : 'POST', body: { ...form, colaboradores: numberOrNull(form.colaboradores) },
      });
      saved();
    });
  }
  return <Modal title={company.id ? 'Editar empresa' : 'Registrar empresa'} onClose={() => { if (!action.busy) close(); }}>
    <form className="form-stack" onSubmit={submit}>
      <div className="form-grid">
        <Field label="Nombre comercial" name="nombre_comercial" value={form.nombre_comercial} onChange={change} maxLength={100} required />
        <Field label="Razón social" name="razon_social" value={form.razon_social} onChange={change} maxLength={150} required />
        <Field label="RUC" name="ruc" value={form.ruc} onChange={change} inputMode="numeric" pattern="(10|20)[0-9]{9}" maxLength={11} required />
        <Field label="Sector" name="sector" value={form.sector} onChange={change} maxLength={80} />
        <Field label="Colaboradores" name="colaboradores" value={form.colaboradores} onChange={change} type="number" min={0} />
        <Field label="Ubicación" name="ubicacion" value={form.ubicacion} onChange={change} maxLength={100} />
        <Field label="Persona de contacto" name="contacto_nombre" value={form.contacto_nombre} onChange={change} maxLength={100} />
        <Field label="Correo de contacto" name="contacto_email" value={form.contacto_email} onChange={change} type="email" />
      </div>
      <Field label="Sitio web" name="sitio_web" value={form.sitio_web} onChange={change} type="url" />
      <Field label="Descripción" name="descripcion" value={form.descripcion} onChange={change} multiline rows={2} />
      <label className="checkbox"><input type="checkbox" name="activo" checked={form.activo} onChange={change} /> Empresa activa</label>
      <ErrorBlock error={action.error} />
      <div className="modal-actions"><Button variant="ghost" disabled={action.busy} onClick={close}>Cancelar</Button>
        <Button type="submit" busy={action.busy}>Guardar empresa</Button></div>
    </form>
  </Modal>;
}
