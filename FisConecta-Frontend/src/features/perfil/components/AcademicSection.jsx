import { GraduationCap } from 'lucide-react';
import { Field } from '../../../ui.jsx';
import { ProfileSection } from './ProfileSection.jsx';

export function AcademicSection({ form, change }) {
  return <ProfileSection title="Datos académicos" icon={GraduationCap}>
    <div className="form-grid">
      <Field label="Código de estudiante" name="codigo_estudiante" value={form.codigo_estudiante} onChange={change} maxLength={20} />
      <Field label="Ciclo" name="ciclo" value={form.ciclo} onChange={change} type="number" min={1} max={12} />
      <Field label="Promedio ponderado" name="promedio" value={form.promedio} onChange={change} type="number" step="0.01" min={0} max={20} />
      <Field label="Egreso estimado" name="egreso_estimado" value={form.egreso_estimado} onChange={change} type="date" />
    </div>
  </ProfileSection>;
}
