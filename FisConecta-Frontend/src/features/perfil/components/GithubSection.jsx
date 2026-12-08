import { ExternalLink, Github } from 'lucide-react';
import { Badge, Button, ErrorBlock, Field } from '../../../ui.jsx';
import { ProfileSection } from './ProfileSection.jsx';

export function GithubSection({ profile, form, change, git, verify, githubAction }) {
  return <ProfileSection title="GitHub" icon={Github}>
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
  </ProfileSection>;
}
