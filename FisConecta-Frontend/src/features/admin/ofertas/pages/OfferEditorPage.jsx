import { useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { Eye, Send } from 'lucide-react';
import { getAll, request } from '../../../../api.js';
import { dataOptions, dateOffset, modalities, numberOrNull, offerTypes, option } from '../../../../domain.js';
import { BackLink, Banner, Button, ErrorBlock, Field, Loaded, PageHeader, updateField, useAction, useLoad, useWorkspace } from '../../../../ui.jsx';
import { OfferCard } from '../../../ofertas/components/OfferCard.jsx';

const adminOffers = '/admin/ofertas';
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
