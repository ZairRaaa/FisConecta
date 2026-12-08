import { useState } from 'react';
import { Save } from 'lucide-react';
import { getAll, request, safeUrl } from '../../../api.js';
import { numberOrNull } from '../../../domain.js';
import { Button, confirmAction, ErrorBlock, Loaded, PageHeader, updateField, useAction, useLoad, useWorkspace } from '../../../ui.jsx';
import { AcademicSection } from '../components/AcademicSection.jsx';
import { AvailabilitySection } from '../components/AvailabilitySection.jsx';
import { CompletenessPanel } from '../components/CompletenessPanel.jsx';
import { CvPanel } from '../components/CvPanel.jsx';
import { GithubSection } from '../components/GithubSection.jsx';
import { StackSection } from '../components/StackSection.jsx';

export function StudentProfile() {
  const state = useLoad('perfil', async () => {
    const [profile, areas, technologies] = await Promise.all([
      request('estudiantes/me/perfil/'), getAll('catalogos/areas/'), getAll('catalogos/tecnologias/'),
    ]);
    return { profile, areas, technologies };
  });
  return <>
    <PageHeader title="Mi perfil" detail="Actualiza tu perfil técnico para que las empresas conozcan tus habilidades." />
    <Loaded state={state}>{(data) => <ProfileForm {...data} reload={state.reload} />}</Loaded>
  </>;
}

function ProfileForm({ profile, areas, technologies, reload }) {
  const { user, notify } = useWorkspace();
  const action = useAction();
  const fileAction = useAction();
  const githubAction = useAction();
  const [file, setFile] = useState(null);
  const [fileKey, setFileKey] = useState(0);
  const [form, setForm] = useState({
    codigo_estudiante: profile.codigo_estudiante || '', ciclo: profile.ciclo ?? '', promedio: profile.promedio ?? '',
    egreso_estimado: profile.egreso_estimado || '', areas_interes_ids: profile.areas_interes?.map((item) => item.id) || [],
    tecnologias_ids: profile.tecnologias?.map((item) => item.id) || [], github_url: profile.github_url || '',
    disponible_desde: profile.disponible_desde || '', horas_semanales: profile.horas_semanales ?? '',
    turno: profile.turno || '', modalidades: profile.modalidades || [], estado_busqueda: profile.estado_busqueda || 'disponible',
  });
  const change = updateField(setForm);
  const complete = profile.completitud || { porcentaje: 0, completas: [], pendientes: [] };
  const cv = safeUrl(profile.cv_url);
  const git = safeUrl(profile.github_url);
  const setSelection = (key) => (values) => setForm((previous) => ({ ...previous, [key]: values }));

  function save(event) {
    event.preventDefault();
    void action.run(async () => {
      await request('estudiantes/me/perfil/', {
        method: 'PATCH',
        body: {
          ...form, ciclo: numberOrNull(form.ciclo), promedio: form.promedio === '' ? null : String(form.promedio),
          horas_semanales: numberOrNull(form.horas_semanales), egreso_estimado: form.egreso_estimado || null,
          disponible_desde: form.disponible_desde || null,
        },
      });
      notify('Perfil técnico actualizado');
      reload();
    });
  }

  function upload() {
    void fileAction.run(async () => {
      if (!file) throw new Error('Selecciona el archivo PDF que quieres subir.');
      if (!/\.pdf$/i.test(file.name) || file.size > 5 * 1024 * 1024) throw new Error('Selecciona un PDF de hasta 5 MB.');
      const body = new FormData();
      body.set('cv', file);
      await request('estudiantes/me/cv/', { method: 'POST', body });
      setFile(null);
      setFileKey((value) => value + 1);
      notify('CV cargado');
      reload();
    });
  }

  function remove() {
    if (!confirmAction('¿Quitar el CV de tu perfil?')) return;
    void fileAction.run(async () => {
      await request('estudiantes/me/cv/', { method: 'DELETE' });
      notify('CV eliminado');
      reload();
    });
  }

  function verify() {
    void githubAction.run(async () => {
      await request('estudiantes/me/github/verificar/', { method: 'POST' });
      notify('Enlace de GitHub verificado');
      reload();
    });
  }

  return <div className="detail-grid">
    <form className="form-stack" onSubmit={save}>
      <AcademicSection form={form} change={change} />
      <StackSection areas={areas} technologies={technologies} form={form} setSelection={setSelection} />
      <GithubSection profile={profile} form={form} change={change} git={git} verify={verify} githubAction={githubAction} />
      <AvailabilitySection form={form} change={change} setSelection={setSelection} />
      <ErrorBlock error={action.error} />
      <div className="form-actions"><Button type="submit" icon={Save} busy={action.busy}>Guardar perfil</Button></div>
    </form>
    <div className="aside-stack">
      <CompletenessPanel user={user} complete={complete} />
      <CvPanel profile={profile} cv={cv} file={file} fileKey={fileKey} fileAction={fileAction}
        setFile={setFile} remove={remove} upload={upload} />
    </div>
  </div>;
}
