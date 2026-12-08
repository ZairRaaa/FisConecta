export function ProfileSection({ title, icon: Icon, children }) {
  return <section className="surface form-panel form-stack">
    <div className="form-section-title"><Icon size={21} /><h2>{title}</h2></div>{children}
  </section>;
}
