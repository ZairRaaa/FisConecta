import { useEffect, useState } from 'react';
import { Link, Navigate, NavLink, Outlet, Route, Routes, useLocation, useNavigate } from 'react-router-dom';
import {
  ArrowRight, ArrowRightLeft, Bell, BriefcaseBusiness, Building2, CalendarDays, ChartNoAxesCombined, CheckCircle2,
  ClipboardList, Eye, EyeOff, FileCheck2, GraduationCap, LayoutDashboard, LogOut, Menu, Moon, ShieldCheck, Sun, UserRound, X,
} from 'lucide-react';
import { currentSession, request, signIn, signInDemo, signOut } from './api.js';
import { dateOffset, fullName, initials } from './domain.js';
import { Banner, Brand, Button, Empty, ErrorBlock, Field, LinkButton, updateField, useAction, useLoad, useWorkspace } from './ui.jsx';
import { AdminHome, Notifications, Reports, StudentHome } from './dashboard.jsx';
import { OfferDetail } from './features/ofertas/pages/OfferDetailPage.jsx';
import { Offers } from './features/ofertas/pages/OffersPage.jsx';
import { OfferEditor } from './features/admin/ofertas/pages/OfferEditorPage.jsx';
import { CompaniesPage } from './features/admin/empresas/CompaniesPage.jsx';
import { ApplicationDetail, Applications, Candidates } from './applications.jsx';
import { StudentProfile } from './features/perfil/pages/ProfilePage.jsx';
import { AgreementDetail, Agreements, InterviewDetail, Interviews } from './process.jsx';

const demoOnly = import.meta.env.VITE_DEMO_ONLY === 'true';
const demoEnabled = demoOnly || import.meta.env.VITE_ENABLE_DEMO !== 'false';

const coordinatorNav = [
  ['Panel', '/admin', LayoutDashboard], ['Ofertas', '/admin/ofertas', BriefcaseBusiness],
  ['Postulaciones', '/admin/postulaciones', ClipboardList], ['Empresas', '/admin/empresas', Building2],
  ['Entrevistas', '/entrevistas', CalendarDays], ['Convenios', '/convenios', FileCheck2],
  ['Reportes', '/admin/reportes', ChartNoAxesCombined],
];
const studentNav = [
  ['Inicio', '/', LayoutDashboard], ['Ofertas', '/ofertas', BriefcaseBusiness],
  ['Mis postulaciones', '/postulaciones', ClipboardList], ['Mi perfil', '/perfil', UserRound],
  ['Entrevistas', '/entrevistas', CalendarDays], ['Convenios', '/convenios', FileCheck2],
];

function ThemeButton({ dark, toggleTheme }) {
  return <button type="button" className="icon-button" onClick={toggleTheme}
    aria-label={dark ? 'Activar modo claro' : 'Activar modo oscuro'} title={dark ? 'Modo claro' : 'Modo oscuro'}>
    {dark ? <Sun size={19} /> : <Moon size={19} />}
  </button>;
}

export function App() {
  const [session, setCurrent] = useState(() => {
    const saved = currentSession();
    if (saved?.demo && !demoEnabled || demoOnly && !saved?.demo) return null;
    return saved;
  });
  const [dark, setDark] = useState(() => localStorage.getItem('fisconecta-theme') === 'dark');
  const [notice, setNotice] = useState(null);
  const navigate = useNavigate();
  const location = useLocation();

  useEffect(() => {
    document.documentElement.dataset.theme = dark ? 'dark' : 'light';
    localStorage.setItem('fisconecta-theme', dark ? 'dark' : 'light');
  }, [dark]);
  useEffect(() => {
    const end = () => { setCurrent(null); setNotice(null); navigate('/ingresar', { replace: true }); };
    window.addEventListener('fisconecta-session-ended', end);
    return () => window.removeEventListener('fisconecta-session-ended', end);
  }, [navigate]);
  useEffect(() => {
    if (notice === null) return undefined;
    const timeout = setTimeout(() => setNotice(null), 5500);
    return () => clearTimeout(timeout);
  }, [notice]);
  useEffect(() => { window.scrollTo(0, 0); }, [location.pathname]);

  const admin = session?.user.rol === 'administrador';
  const home = admin ? '/admin' : '/';
  const theme = { dark, toggleTheme: () => setDark((value) => !value) };
  function enterDemo(rol) {
    signInDemo(rol);
    setCurrent(currentSession());
    setNotice(null);
    navigate(rol === 'administrador' ? '/admin/ofertas' : '/', { replace: true });
  }
  async function enter(email, password) {
    const user = await signIn(email, password);
    setCurrent(currentSession());
    navigate(user.rol === 'administrador' ? '/admin' : '/', { replace: true });
  }
  function leave() {
    void signOut();
    setCurrent(null);
    setNotice(null);
    navigate('/ingresar', { replace: true });
  }
  const shell = session && <Shell key={session.user.rol} session={session} admin={admin} notice={notice}
    notify={(text) => setNotice({ text })} dismissNotice={() => setNotice(null)} leave={leave} enterDemo={enterDemo} theme={theme} />;

  return <Routes>
    <Route path="/ingresar" element={session ? <Navigate to={home} replace /> : <Auth key="login" theme={theme} enter={enter} enterDemo={enterDemo} />} />
    <Route path="/registro" element={session ? <Navigate to={home} replace /> : demoOnly
      ? <Navigate to="/ingresar" replace /> : <Auth key="register" register theme={theme} enter={enter} />} />
    <Route element={shell || <Navigate to="/ingresar" replace />}>
      <Route index element={admin ? <Navigate to="/admin" replace /> : <StudentHome />} />
      <Route path="ofertas" element={admin ? <Navigate to="/admin/ofertas" replace /> : <Offers />} />
      <Route path="ofertas/:id" element={<OfferDetail />} />
      <Route path="postulaciones" element={admin ? <Navigate to="/admin/postulaciones" replace /> : <Applications />} />
      <Route path="postulaciones/:id" element={<ApplicationDetail />} />
      <Route path="perfil" element={admin ? <Navigate to="/admin" replace /> : <StudentProfile />} />
      <Route path="entrevistas" element={<Interviews />} />
      <Route path="entrevistas/:id" element={<InterviewDetail />} />
      <Route path="convenios" element={<Agreements />} />
      <Route path="convenios/:id" element={<AgreementDetail />} />
      <Route path="notificaciones" element={<Notifications />} />
      <Route path="admin" element={admin ? <AdminOutlet /> : <Navigate to="/" replace />}>
        <Route index element={<AdminHome />} />
        <Route path="ofertas" element={<Offers />} />
        <Route path="ofertas/nueva" element={<OfferEditor />} />
        <Route path="ofertas/:id/editar" element={<OfferEditor />} />
        <Route path="ofertas/:id/candidatos" element={<Candidates />} />
        <Route path="postulaciones" element={<Applications />} />
        <Route path="convenios/:id" element={<AgreementDetail />} />
        <Route path="empresas" element={<CompaniesPage />} />
        <Route path="reportes" element={<Reports />} />
      </Route>
      <Route path="*" element={<Empty title="Página no encontrada" action={<LinkButton to={home}>Volver al inicio</LinkButton>} />} />
    </Route>
  </Routes>;
}

function AdminOutlet() {
  return <Outlet context={useWorkspace()} />;
}

function Shell({ session, admin, notice, notify, dismissNotice, leave, enterDemo, theme }) {
  const location = useLocation();
  const [menu, setMenu] = useState(false);
  const navigation = admin ? coordinatorNav : studentNav;
  const exactRoute = ['/', '/admin'];
  const role = admin ? 'Administrador FIS' : 'Estudiante';
  const name = fullName(session.user);
  const bell = useLoad(location.pathname, () => request('notificaciones/no-leidas/'));
  const unread = bell.data?.cantidad ?? bell.data?.total ?? 0;
  const current = [...navigation].reverse().find(([, path]) => (
    location.pathname === path || (!exactRoute.includes(path) && location.pathname.startsWith(path + '/'))
  ))?.[0] || (location.pathname.startsWith('/postulaciones/') ? 'Postulaciones'
    : location.pathname === '/notificaciones' ? 'Notificaciones' : 'FIS Conecta');
  useEffect(() => { setMenu(false); }, [location.pathname]);

  return <div className="workspace">
    <a href="#contenido" className="skip-link" onClick={(event) => {
      event.preventDefault();
      document.getElementById('contenido')?.focus();
    }}>Saltar al contenido</a>
    {menu && <button type="button" className="sidebar-backdrop" aria-label="Cerrar menú" onClick={() => setMenu(false)} />}
    <aside className={`sidebar ${menu ? 'sidebar-open' : ''}`} id="sidebar">
      <Link className="sidebar-brand" to={admin ? '/admin' : '/'}><Brand subtitle={admin ? 'Panel de administración' : 'Talento y oportunidades'} /></Link>
      <nav aria-label="Navegación principal">
        <div className="nav-caption">Navegación</div>
        {navigation.map(([label, path, Icon]) => <NavLink key={path} to={path} end={exactRoute.includes(path)}
          className={({ isActive }) => `nav-link ${isActive ? 'nav-active' : ''}`}><Icon size={18} />{label}</NavLink>)}
      </nav>
      <div className="sidebar-bottom"><div className="sidebar-campus"><GraduationCap size={19} /><span>Ingeniería de Sistemas<small>UNCP</small></span></div>
        <button type="button" className="nav-link sign-out" onClick={leave}><LogOut size={17} />Cerrar sesión</button>
      </div>
    </aside>
    <div className="workspace-main">
      <header className="topbar">
        <div className="topbar-left">
          <button type="button" className="icon-button mobile-menu" aria-expanded={menu} aria-controls="sidebar" aria-label="Menú de navegación"
            onClick={() => setMenu(!menu)}>{menu ? <X size={21} /> : <Menu size={21} />}</button>
          <span className="crumb">{current}</span>
        </div>
        <div className="topbar-tools">
          <ThemeButton {...theme} />
          <Link to="/notificaciones" className="icon-button bell-icon" aria-label={unread ? `Notificaciones, ${unread} sin leer` : 'Notificaciones'}>
            <Bell size={19} />{unread > 0 && <span />}
          </Link>
          <div className="user-chip"><span className="avatar">{initials(name)}</span><span><strong>{name}</strong><small>{role}</small></span></div>
        </div>
      </header>
      <main id="contenido" className="content" tabIndex="-1">
        {session.demo && <div className="demo-bar">
          <div><span className="demo-indicator" /><strong>Demostración</strong><span className="demo-role">{role} · Datos ficticios</span></div>
          <Button variant="ghost" icon={ArrowRightLeft} onClick={() => enterDemo(admin ? 'estudiante' : 'administrador')}>Ver como {admin ? 'estudiante' : 'administrador'}</Button>
        </div>}
        <Outlet context={{ admin, user: session.user, demo: session.demo, notify, refreshNotifications: bell.reload }} />
        <footer className="workspace-footer"><span>FIS Conecta</span><span>Facultad de Ingeniería de Sistemas · UNCP</span></footer>
      </main>
    </div>
    {notice && <div className="toast" role="status"><CheckCircle2 size={21} /><span>{notice.text}</span>
      <button type="button" className="plain-icon" aria-label="Cerrar aviso" onClick={dismissNotice}><X size={17} /></button></div>}
  </div>;
}

function Auth({ enter, enterDemo, theme, register = false }) {
  const [form, setForm] = useState({ email: '', password: '', first_name: '', last_name: '', fecha_nacimiento: '' });
  const [showPassword, setShowPassword] = useState(false);
  const [registered, setRegistered] = useState(false);
  const action = useAction();
  const change = updateField(setForm);
  function submit(event) {
    event.preventDefault();
    void action.run(async () => {
      const email = form.email.trim().toLowerCase();
      if (!register) return enter(email, form.password);
      if (!email.endsWith('@uncp.edu.pe')) throw new Error('Usa tu correo institucional @uncp.edu.pe.');
      await request('auth/registro/', { method: 'POST', public: true, body: { ...form, email, fecha_nacimiento: form.fecha_nacimiento || null } });
      setRegistered(true);
    });
  }

  return <main className="auth-layout">
    <div className="auth-story">
      <Brand subtitle="Ingeniería de Sistemas · UNCP" />
      <div className="story-copy">
        <div className="story-label"><span /> Bolsa universitaria de prácticas</div>
        <h1>Tu próximo paso<br />empieza aquí.</h1>
        <p>Encuentra oportunidades, comparte tu perfil técnico y sigue tu postulación desde el primer día.</p>
        <div className="story-features"><span><BriefcaseBusiness size={18} /> Ofertas de prácticas</span><span><ClipboardList size={18} /> Seguimiento en línea</span></div>
      </div>
      <div className="story-footer"><GraduationCap size={20} /> Universidad Nacional del Centro del Perú</div>
    </div>
    <section className="auth-form-panel">
      <div className="auth-tools"><ThemeButton {...theme} /></div>
      <div className="auth-form-inner">
        <span className="auth-symbol"><ShieldCheck size={23} /></span>
        <h2>{demoOnly ? 'Explora FIS Conecta' : register ? 'Crea tu cuenta' : 'Inicia sesión'}</h2>
        <p>{demoOnly ? 'Elige un rol para recorrer el caso de prácticas con datos ficticios.'
          : register ? 'Regístrate con tu correo institucional de la UNCP.' : 'Ingresa para acceder al portal de FIS Conecta.'}</p>
        {!demoOnly && <>
        {registered ? <>
          <Banner kind="success">Tu cuenta está lista. Ingresa con el correo y la contraseña que registraste.</Banner>
          <LinkButton to="/ingresar" className="auth-submit">Ir a iniciar sesión</LinkButton>
        </> : <form onSubmit={submit} className="form-stack">
          {register && <div className="form-grid">
            <Field label="Nombres" name="first_name" value={form.first_name} onChange={change} required maxLength={150} autoComplete="given-name" />
            <Field label="Apellidos" name="last_name" value={form.last_name} onChange={change} required maxLength={150} autoComplete="family-name" />
          </div>}
          <Field label="Correo institucional" type="email" name="email" value={form.email} onChange={change}
            placeholder="nombre@uncp.edu.pe" autoComplete="username" autoCapitalize="none" spellCheck={false} required />
          {register && <Field label="Fecha de nacimiento" type="date" max={dateOffset()} name="fecha_nacimiento" value={form.fecha_nacimiento} onChange={change} />}
          <Field label="Contraseña" name="password" value={form.password} onChange={change}
            hint={showPassword ? 'La contraseña está visible.' : undefined}>
            <div className="password-field">
              <input type={showPassword ? 'text' : 'password'} name="password" value={form.password} onChange={change}
                placeholder={register ? 'Mínimo 8 caracteres' : 'Ingresa tu contraseña'} minLength={register ? 8 : undefined}
                autoComplete={register ? 'new-password' : 'current-password'} required />
              <button type="button" className="password-toggle" onClick={() => setShowPassword((visible) => !visible)}
                aria-label={showPassword ? 'Ocultar contraseña' : 'Mostrar contraseña'} aria-pressed={showPassword}
                title={showPassword ? 'Ocultar contraseña' : 'Mostrar contraseña'}>
                {showPassword ? <EyeOff size={18} /> : <Eye size={18} />}
              </button>
            </div>
          </Field>
          <ErrorBlock error={action.error} />
          <Button type="submit" className="auth-submit" busy={action.busy}>{register ? 'Crear cuenta' : 'Ingresar'} <ArrowRight size={17} /></Button>
        </form>}
        {!registered && <p className="auth-switch">{register ? '¿Ya tienes cuenta?' : '¿Eres estudiante y aún no tienes cuenta?'} <Link to={register ? '/ingresar' : '/registro'}>{register ? 'Inicia sesión' : 'Regístrate'}</Link></p>}
        </>}
        {!register && demoEnabled && <div className="auth-demo">
          <p>Demostración con datos ficticios</p>
          <div><Button variant="secondary" icon={GraduationCap} onClick={() => enterDemo('estudiante')}>Estudiante</Button>
            <Button variant="secondary" icon={ShieldCheck} onClick={() => enterDemo('administrador')}>Administrador</Button></div>
        </div>}
      </div>
    </section>
  </main>;
}
