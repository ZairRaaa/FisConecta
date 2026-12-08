import { Timer } from 'lucide-react';
import { modalities, option } from '../../../domain.js';
import { Field, SelectChips } from '../../../ui.jsx';
import { ProfileSection } from './ProfileSection.jsx';

export function AvailabilitySection({ form, change, setSelection }) {
  return <ProfileSection title="Disponibilidad" icon={Timer}>
    <div className="form-grid">
      <Field label="Disponible desde" name="disponible_desde" value={form.disponible_desde} onChange={change} type="date" />
      <Field label="Horas por semana" name="horas_semanales" value={form.horas_semanales} onChange={change} type="number" min={1} max={30} />
      <Field label="Turno" name="turno" value={form.turno} onChange={change} options={ [['', 'Sin preferencia'], ...['manana', 'tarde', 'flexible'].map(option)] } />
      <Field label="Estado de búsqueda" name="estado_busqueda" value={form.estado_busqueda} onChange={change} options={['disponible', 'no_disponible'].map(option)} />
    </div>
    <SelectChips legend="Modalidades preferidas" options={modalities.map(option)} value={form.modalidades} onChange={setSelection('modalidades')} />
  </ProfileSection>;
}
