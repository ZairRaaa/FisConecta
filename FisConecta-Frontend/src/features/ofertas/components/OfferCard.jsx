import { Link } from 'react-router-dom';
import { Building2, CalendarDays, MapPin, Monitor } from 'lucide-react';
import { companyName, formatDate, initials, labels } from '../../../domain.js';
import { Badge, LinkButton } from '../../../ui.jsx';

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
