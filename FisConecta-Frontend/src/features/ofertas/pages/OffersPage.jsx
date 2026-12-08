import { useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { ArrowRight, BriefcaseBusiness, Clock3, Edit3, Plus, Search, Send, Users } from 'lucide-react';
import { getAll, query, request, rows } from '../../../api.js';
import { companyName, dataOptions, formatDate, labels, modalities, option } from '../../../domain.js';
import { Badge, Button, Empty, ErrorBlock, Field, LinkButton, Loaded, Metric, PageHeader, Pagination, useLoad, useWorkspace } from '../../../ui.jsx';
import { OfferCard } from '../components/OfferCard.jsx';

const blankFilters = { search: '', area: '', modalidad: '', ubicacion: '' };
const tabs = [['activa', 'Activas'], ['borrador', 'Borradores'], ['cerrada', 'Cerradas']];
const adminOffers = '/admin/ofertas';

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
