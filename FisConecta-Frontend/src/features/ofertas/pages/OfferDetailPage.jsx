import { Link, useNavigate, useParams, useSearchParams } from 'react-router-dom';
import { CalendarDays, Clock3, Edit3, ExternalLink, MapPin, Monitor, Send, Users, WalletCards } from 'lucide-react';
import { query, request, rows, safeUrl } from '../../../api.js';
import { companyName, currency, formatDate, initials, labels } from '../../../domain.js';
import { BackLink, Badge, Button, confirmAction, ErrorBlock, LinkButton, Loaded, Modal, useAction, useLoad, useWorkspace } from '../../../ui.jsx';

const studentOffers = '/ofertas';
const adminOffers = '/admin/ofertas';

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
