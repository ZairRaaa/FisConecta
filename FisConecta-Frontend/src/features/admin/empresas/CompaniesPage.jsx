import { useState } from 'react';
import { Edit3, Building2, Plus, Search } from 'lucide-react';
import { getAll, query, request } from '../../../api.js';
import { initials, numberOrNull } from '../../../domain.js';
import { Badge, Button, Empty, ErrorBlock, Field, Loaded, Modal, PageHeader, updateField, useAction, useLoad, useWorkspace } from '../../../ui.jsx';

const companyDefaults = {
  razon_social: '', nombre_comercial: '', ruc: '', sector: '', colaboradores: '', descripcion: '',
  sitio_web: '', ubicacion: '', contacto_nombre: '', contacto_email: '', activo: true,
};

export function CompaniesPage() {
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
