import { Check, UserRound } from 'lucide-react';
import { fullName, initials } from '../../../domain.js';

export function CompletenessPanel({ user, complete }) {
  return <section className="surface side-panel">
    <div className="company-line"><span className="avatar avatar-lg">{initials(fullName(user)) || <UserRound size={23} />}</span>
      <div><strong>{fullName(user)}</strong><small>{user.email}</small></div></div>
    <div className="section-heading section-tight"><h2>Perfil completo</h2><strong className="text-accent">{complete.porcentaje}%</strong></div>
    <progress value={complete.porcentaje} max={100} aria-label="Completitud del perfil">{complete.porcentaje}%</progress>
    <ul className="checklist">
      {complete.completas.map((item) => <li key={item} className="done"><Check size={16} />{item}</li>)}
      {complete.pendientes.map((item) => <li key={item}><span className="check-pending" />{item}</li>)}
    </ul>
  </section>;
}
