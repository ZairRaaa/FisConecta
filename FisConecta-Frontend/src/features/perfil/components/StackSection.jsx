import { Code2 } from 'lucide-react';
import { dataOptions } from '../../../domain.js';
import { SelectChips } from '../../../ui.jsx';
import { ProfileSection } from './ProfileSection.jsx';

export function StackSection({ areas, technologies, form, setSelection }) {
  return <ProfileSection title="Intereses y stack técnico" icon={Code2}>
    <SelectChips legend="Áreas de interés (hasta 3)" options={dataOptions(areas)} value={form.areas_interes_ids} maximum={3} onChange={setSelection('areas_interes_ids')} />
    <SelectChips legend="Tecnologías (elige al menos 3 para postular)" options={dataOptions(technologies)} value={form.tecnologias_ids} onChange={setSelection('tecnologias_ids')} />
  </ProfileSection>;
}
