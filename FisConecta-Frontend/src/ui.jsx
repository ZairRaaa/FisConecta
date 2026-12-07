import { useEffect, useRef, useState } from 'react';
import { Link, useOutletContext } from 'react-router-dom';
import { AlertCircle, ArrowLeft, ChevronLeft, ChevronRight, Layers3, LoaderCircle, SearchX, X } from 'lucide-react';
import { privateUploadPath, request, safeUrl } from './api.js';
import { labels } from './domain.js';

export function useWorkspace() {
  return useOutletContext();
}

export function useLoad(key, load) {
  const [state, setState] = useState({ key: null, data: null, error: null, loading: true });
  const [revision, setRevision] = useState(0);
  const loader = useRef(load);
  loader.current = load;

  useEffect(() => {
    let active = true;
    setState((previous) => ({ key, loading: true, error: null, data: previous.key === key ? previous.data : null }));
    Promise.resolve().then(() => loader.current()).then(
      (data) => { if (active) setState({ key, data, error: null, loading: false }); },
      (error) => { if (active) setState({ key, data: null, error, loading: false }); },
    );
    return () => { active = false; };
  }, [key, revision]);

  return {
    ...(state.key === key ? state : { data: null, error: null, loading: true }),
    reload: () => setRevision((value) => value + 1),
  };
}

export function useAction() {
  const lock = useRef(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);
  async function run(action) {
    if (lock.current) return;
    lock.current = true;
    setBusy(true);
    setError(null);
    try {
      return await action();
    } catch (error) {
      setError(error);
      return undefined;
    } finally {
      lock.current = false;
      setBusy(false);
    }
  }
  return { busy, error, run };
}

export function Brand({ subtitle = 'FIS · UNCP' }) {
  return <span className="brand">
    <span className="brand-mark"><Layers3 size={23} strokeWidth={2.1} /></span>
    <span><strong>FIS Conecta</strong><small>{subtitle}</small></span>
  </span>;
}

export function Button({ children, variant = 'primary', className = '', busy = false, icon: Icon, ...props }) {
  return <button type="button" {...props} aria-busy={busy || undefined} disabled={props.disabled || busy} className={`btn btn-${variant} ${className}`}>
    {busy ? <LoaderCircle size={17} className="animate-spin" aria-hidden="true" /> : Icon && <Icon size={17} aria-hidden="true" />}
    {children}
  </button>;
}

export function LinkButton({ children, variant = 'primary', className = '', icon: Icon, ...props }) {
  return <Link {...props} className={`btn btn-${variant} ${className}`}>{Icon && <Icon size={17} aria-hidden="true" />}{children}</Link>;
}

export function AttachmentLink({ value, filename, children }) {
  const action = useAction();
  const url = safeUrl(value);
  if (!url) return null;

  const path = privateUploadPath(url);
  if (!path) return <a className="text-link" href={url} target="_blank" rel="noreferrer">{children}</a>;

  async function download() {
    const blob = await request(path, { responseType: 'blob' });
    const objectUrl = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = objectUrl;
    link.download = filename;
    link.click();
    setTimeout(() => URL.revokeObjectURL(objectUrl), 1000);
  }

  return <>
    <button type="button" className="text-link" disabled={action.busy} onClick={() => action.run(download)}>{children}</button>
    <ErrorBlock error={action.error} />
  </>;
}

export function PageHeader({ title, detail, action, category }) {
  return <div className="page-heading">
    <div>{category && <p className="kicker">{category}</p>}<h1>{title}</h1>{detail && <p>{detail}</p>}</div>
    {action}
  </div>;
}

export function BackLink({ to, children }) {
  return <Link to={to} className="back-link"><ArrowLeft size={16} />{children}</Link>;
}

export function Banner({ children, kind = 'info' }) {
  return <div className={`banner banner-${kind}`} role={kind === 'error' ? 'alert' : undefined}><AlertCircle size={18} aria-hidden="true" /><div>{children}</div></div>;
}

export function ErrorBlock({ error, retry }) {
  if (!error) return null;
  return <Banner kind="error">{error.message || error}{retry && <button type="button" className="inline-retry" onClick={retry}>Reintentar</button>}</Banner>;
}

export function Loading({ text = 'Cargando…' }) {
  return <div className="loading" role="status"><LoaderCircle className="animate-spin" size={20} /> {text}</div>;
}

export function Empty({ title, detail, action, icon: Icon = SearchX }) {
  return <div className="empty surface"><span className="empty-icon"><Icon size={24} /></span><h2>{title}</h2>{detail && <p>{detail}</p>}{action}</div>;
}

export function Loaded({ state, children }) {
  if (state.error) return <ErrorBlock error={state.error} retry={state.reload} />;
  if (state.data == null) return <Loading />;
  return children(state.data);
}

export function Badge({ state, children, tone }) {
  const states = {
    activa: 'teal', seleccionado: 'teal', aprobado: 'teal', aceptada: 'teal', confirmada: 'teal', realizada: 'teal',
    borrador: 'neutral', cerrada: 'neutral', retirada: 'neutral', finalizado: 'neutral',
    enviada: 'blue', en_revision: 'blue', entrevista: 'blue', programada: 'blue', en_validacion: 'blue',
    observado: 'amber', pendiente: 'amber', reprogramacion_solicitada: 'amber',
    no_seleccionado: 'red', rechazado: 'red', cancelada: 'red', rechazada: 'red', no_asistio: 'red',
  };
  return <span className={`badge badge-${tone || states[state] || 'neutral'}`}>{state && <span className="status-dot" />}{children || labels[state] || state}</span>;
}

export function Metric({ title, value = '—', icon: Icon, note, tone = 'blue' }) {
  return <div className="surface metric">
    {Icon && <span className={`metric-icon metric-${tone}`}><Icon size={19} /></span>}
    <div className="metric-number">{value}</div>
    <div className="metric-title">{title}</div>
    {note && <div className="metric-note">{note}</div>}
  </div>;
}

export function Field({ label, hint, children, className = '', options, multiline, ...props }) {
  let field = children;
  if (!field) {
    if (options) field = <select {...props}>{options.map(([value, name]) => <option key={value} value={value}>{name}</option>)}</select>;
    else if (multiline) field = <textarea rows={4} {...props} />;
    else field = <input {...props} />;
  }
  return <label className={`field ${className}`}><span>{label}{props.required && <span aria-hidden="true" className="required"> *</span>}</span>{field}{hint && <small>{hint}</small>}</label>;
}

export function SelectChips({ legend, options, value, onChange, maximum }) {
  return <fieldset className="chip-group"><legend>{legend}</legend>
    <div>{options.map(([id, name]) => {
      const checked = value.includes(id);
      return <label className={`choice-chip ${checked ? 'selected' : ''}`} key={id}>
        <input type="checkbox" checked={checked} disabled={!checked && value.length >= maximum}
          onChange={() => onChange(checked ? value.filter((item) => item !== id) : [...value, id])} />
        {name}
      </label>;
    })}</div>
  </fieldset>;
}

export function Pagination({ page, count, next, onChange }) {
  if (count <= 20 && page === 1) return null;
  const pages = Math.max(1, Math.ceil(count / 20));
  return <nav className="pagination" aria-label="Paginación">
    <Button variant="secondary" disabled={page === 1} onClick={() => onChange(page - 1)} icon={ChevronLeft}>Anterior</Button>
    <span>Página {page} de {pages}</span>
    <Button variant="secondary" disabled={!next} onClick={() => onChange(page + 1)}>Siguiente <ChevronRight size={16} /></Button>
  </nav>;
}

export function Modal({ title, onClose, children }) {
  const ref = useRef(null);
  useEffect(() => {
    const dialog = ref.current;
    dialog.showModal();
    return () => { dialog.close(); };
  }, []);

  return <dialog ref={ref} className="modal" aria-label={title} onCancel={(event) => { event.preventDefault(); onClose(); }}>
    <div className="modal-heading"><h2>{title}</h2><button type="button" className="icon-button" aria-label="Cerrar ventana" onClick={onClose}><X size={20} /></button></div>
    {children}
  </dialog>;
}

export function confirmAction(message) {
  return window.confirm(message);
}

export function updateField(setter) {
  return (event) => {
    const { name, value, type, checked } = event.target;
    setter((previous) => ({ ...previous, [name]: type === 'checkbox' ? checked : value }));
  };
}
