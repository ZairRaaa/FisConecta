import { useState } from 'react';
import { Check, Code2, ExternalLink, FileText, Github, GraduationCap, Save, Timer, Upload, UserRound } from 'lucide-react';
import { getAll, request, safeUrl } from './api.js';
import { dataOptions, formatDate, fullName, initials, modalities, numberOrNull, option } from './domain.js';
import { AttachmentLink, Badge, Button, confirmAction, ErrorBlock, Field, Loaded, PageHeader, SelectChips, updateField, useAction, useLoad, useWorkspace } from './ui.jsx';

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

function Section({ title, icon: Icon, children }) {
  return <section className="surface form-panel form-stack">
    <div className="form-section-title"><Icon size={21} /><h2>{title}</h2></div>{children}
  </section>;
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
      <Section title="Datos académicos" icon={GraduationCap}>
        <div className="form-grid">
          <Field label="Código de estudiante" name="codigo_estudiante" value={form.codigo_estudiante} onChange={change} maxLength={20} />
          <Field label="Ciclo" name="ciclo" value={form.ciclo} onChange={change} type="number" min={1} max={12} />
          <Field label="Promedio ponderado" name="promedio" value={form.promedio} onChange={change} type="number" step="0.01" min={0} max={20} />
          <Field label="Egreso estimado" name="egreso_estimado" value={form.egreso_estimado} onChange={change} type="date" />
        </div>
      </Section>
      <Section title="Intereses y stack técnico" icon={Code2}>
        <SelectChips legend="Áreas de interés (hasta 3)" options={dataOptions(areas)} value={form.areas_interes_ids} maximum={3} onChange={setSelection('areas_interes_ids')} />
        <SelectChips legend="Tecnologías (elige al menos 3 para postular)" options={dataOptions(technologies)} value={form.tecnologias_ids} onChange={setSelection('tecnologias_ids')} />
      </Section>
      <Section title="GitHub" icon={Github}>
        <Field label="URL de tu perfil" name="github_url" value={form.github_url} onChange={change} type="url" placeholder="https://github.com/tu-usuario" />
        <div className="flex flex-wrap items-center gap-3">
          {profile.github_verificado && <Badge tone="teal">
            Enlace verificado{profile.github_repos_publicos != null && ` · ${profile.github_repos_publicos} repositorios públicos`}
          </Badge>}
          {git && <a href={git} target="_blank" rel="noreferrer" className="text-link">Abrir perfil <ExternalLink size={14} /></a>}
          <Button variant="secondary" onClick={verify} busy={githubAction.busy}
            disabled={!profile.github_url || form.github_url !== profile.github_url}>Verificar enlace guardado</Button>
        </div>
        <ErrorBlock error={githubAction.error} />
      </Section>
      <Section title="Disponibilidad" icon={Timer}>
        <div className="form-grid">
          <Field label="Disponible desde" name="disponible_desde" value={form.disponible_desde} onChange={change} type="date" />
          <Field label="Horas por semana" name="horas_semanales" value={form.horas_semanales} onChange={change} type="number" min={1} max={30} />
          <Field label="Turno" name="turno" value={form.turno} onChange={change} options={ [['', 'Sin preferencia'], ...['manana', 'tarde', 'flexible'].map(option)] } />
          <Field label="Estado de búsqueda" name="estado_busqueda" value={form.estado_busqueda} onChange={change} options={['disponible', 'no_disponible'].map(option)} />
        </div>
        <SelectChips legend="Modalidades preferidas" options={modalities.map(option)} value={form.modalidades} onChange={setSelection('modalidades')} />
      </Section>
      <ErrorBlock error={action.error} />
      <div className="form-actions"><Button type="submit" icon={Save} busy={action.busy}>Guardar perfil</Button></div>
    </form>
    <div className="aside-stack">
      <section className="surface side-panel">
        <div className="company-line"><span className="avatar avatar-lg">{initials(fullName(user)) || <UserRound size={23} />}</span>
          <div><strong>{fullName(user)}</strong><small>{user.email}</small></div></div>
        <div className="section-heading section-tight"><h2>Perfil completo</h2><strong className="text-accent">{complete.porcentaje}%</strong></div>
        <progress value={complete.porcentaje} max={100} aria-label="Completitud del perfil">{complete.porcentaje}%</progress>
        <ul className="checklist">
          {complete.completas.map((item) => <li key={item} className="done"><Check size={16} />{item}</li>)}
          {complete.pendientes.map((item) => <li key={item}><span className="check-pending" />{item}</li>)}
        </ul>
      </section>
      <section className="surface side-panel">
        <h2 className="flex items-center gap-2"><FileText size={19} /> CV en PDF</h2>
        {(cv || profile.cv_demo) && <div className="flex flex-wrap justify-between gap-2">
          {cv ? <AttachmentLink value={cv} filename="CV.pdf">Ver CV <ExternalLink size={14} /></AttachmentLink> : <span>{profile.cv_demo}</span>}
          <button type="button" className="text-link danger-text" disabled={fileAction.busy} onClick={remove}>Quitar</button>
        </div>}
        {profile.cv_subido_en && <p>Subido el {formatDate(profile.cv_subido_en)}</p>}
        <Field label="Seleccionar PDF" hint="Máximo 5 MB." key={fileKey}><input type="file" accept=".pdf,application/pdf" onChange={(event) => setFile(event.target.files[0] || null)} /></Field>
        <Button variant="secondary" icon={Upload} disabled={!file} busy={fileAction.busy} onClick={upload}>Subir CV</Button>
        <ErrorBlock error={fileAction.error} />
      </section>
    </div>
  </div>;
}
