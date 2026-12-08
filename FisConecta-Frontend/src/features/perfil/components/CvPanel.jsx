import { ExternalLink, FileText, Upload } from 'lucide-react';
import { formatDate } from '../../../domain.js';
import { AttachmentLink, Button, ErrorBlock, Field } from '../../../ui.jsx';

export function CvPanel({ profile, cv, file, fileKey, fileAction, setFile, remove, upload }) {
  return <section className="surface side-panel">
    <h2 className="flex items-center gap-2"><FileText size={19} /> CV en PDF</h2>
    {(cv || profile.cv_demo) && <div className="flex flex-wrap justify-between gap-2">
      {cv ? <AttachmentLink value={cv} filename="CV.pdf">Ver CV <ExternalLink size={14} /></AttachmentLink> : <span>{profile.cv_demo}</span>}
      <button type="button" className="text-link danger-text" disabled={fileAction.busy} onClick={remove}>Quitar</button>
    </div>}
    {profile.cv_subido_en && <p>Subido el {formatDate(profile.cv_subido_en)}</p>}
    <Field label="Seleccionar PDF" hint="Máximo 5 MB." key={fileKey}><input type="file" accept=".pdf,application/pdf" onChange={(event) => setFile(event.target.files[0] || null)} /></Field>
    <Button variant="secondary" icon={Upload} disabled={!file} busy={fileAction.busy} onClick={upload}>Subir CV</Button>
    <ErrorBlock error={fileAction.error} />
  </section>;
}
