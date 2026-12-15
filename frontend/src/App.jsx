import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import { Link, NavLink, Route, Routes, useNavigate, useParams } from "react-router-dom";
import { api, json } from "./api.js";

const ToastContext = createContext(() => {});
const useToast = () => useContext(ToastContext);
const categories = ["Laptop", "Desktop", "Mobile Phone", "Monitor", "Networking Equipment", "Accessories", "Other"];
const statuses = ["Available", "Assigned", "Under Maintenance", "Retired"];
const subscriptionCategories = ["Productivity Software", "Cloud Infrastructure", "Artificial Intelligence", "Developer Tools", "Security", "Domain and Hosting", "Communication", "Other"];
const cycles = ["Monthly", "Quarterly", "Half-Yearly", "Yearly"];
const subStatuses = ["Active", "Expired", "Cancelled"];
const money = (value) => new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR", maximumFractionDigits: 0 }).format(Number(value || 0));
const shortDate = (value) => value ? new Date(`${value}T00:00:00`).toLocaleDateString("en-IN", { day: "numeric", month: "short", year: "numeric" }) : "—";
const initials = (value = "") => value.split(/\s+/).slice(0, 2).map((part) => part[0]).join("").toUpperCase();
const errorText = (error) => error?.message || "Something went wrong. Please try again.";

function useResource(loader, dependencies = []) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const refresh = useCallback(async () => {
    setLoading(true);
    setError("");
    try { setData(await loader()); } catch (reason) { setError(errorText(reason)); } finally { setLoading(false); }
  }, dependencies);
  useEffect(() => { refresh(); }, [refresh]);
  return { data, loading, error, refresh };
}

function Shell({ children }) {
  const [toast, setToast] = useState("");
  const [mobileOpen, setMobileOpen] = useState(false);
  const notify = useCallback((message) => {
    setToast(message);
    window.clearTimeout(window.__orbitToastTimer);
    window.__orbitToastTimer = window.setTimeout(() => setToast(""), 3200);
  }, []);
  const links = [
    { to: "/", label: "Overview", icon: "◫", end: true },
    { to: "/employees", label: "People", icon: "♙" },
    { to: "/assets", label: "IT assets", icon: "▣" },
    { to: "/subscriptions", label: "Subscriptions", icon: "↻" },
  ];
  return (
    <ToastContext.Provider value={notify}>
      <div className="app-shell">
        <aside className={`sidebar ${mobileOpen ? "sidebar-open" : ""}`}>
          <Link className="brand" to="/" onClick={() => setMobileOpen(false)}>
            <span className="brand-mark">o</span><span>orbit<span className="brand-light">.</span><small>TECHNOLOGY HUB</small></span>
          </Link>
          <div className="workspace-label">WORKSPACE</div>
          <div className="workspace-card"><span className="workspace-icon">P</span><span>PayAssured<small>Technology team</small></span><span className="chevron">⌄</span></div>
          <div className="nav-label">MANAGE</div>
          <nav className="side-nav">
            {links.map((link) => <NavLink key={link.to} to={link.to} end={link.end} onClick={() => setMobileOpen(false)} className={({ isActive }) => `nav-link ${isActive ? "active" : ""}`}><span className="nav-icon">{link.icon}</span>{link.label}</NavLink>)}
          </nav>
          <div className="sidebar-bottom">
            <div className="help-card"><span className="help-bulb">✳</span><strong>Everything in its place.</strong><p>Your technology inventory, ready when you need it.</p><span className="help-spark">↗</span></div>
            <div className="profile"><span className="avatar avatar-purple">SK</span><span><strong>Samira Khan</strong><small>Workspace admin</small></span><span className="profile-menu">···</span></div>
          </div>
        </aside>
        <main className="main-panel">
          <header className="topbar"><button className="mobile-menu" onClick={() => setMobileOpen(!mobileOpen)} aria-label="Toggle navigation">☰</button><div className="breadcrumb">Workspace <span>/</span> <strong>Technology hub</strong></div><div className="topbar-right"><span className="live-dot"></span><span>All systems operational</span><span className="topbar-divider"></span><span className="today-label">{new Date().toLocaleDateString("en-IN", { weekday: "short", day: "numeric", month: "short" })}</span><span className="avatar avatar-purple small-avatar">SK</span></div></header>
          <ToastContext.Provider value={notify}>{children}</ToastContext.Provider>
        </main>
        {toast && <div className="toast"><span>✓</span>{toast}</div>}
      </div>
    </ToastContext.Provider>
  );
}

function PageTitle({ eyebrow, title, description, action }) {
  return <div className="page-title"><div><div className="eyebrow">{eyebrow}</div><h1>{title}</h1>{description && <p>{description}</p>}</div>{action}</div>;
}

function Button({ children, variant = "primary", ...props }) {
  return <button className={`button button-${variant}`} {...props}>{children}</button>;
}

function Status({ children }) {
  const tone = String(children).toLowerCase().replace(/\s+/g, "-");
  return <span className={`status status-${tone}`}><i></i>{children}</span>;
}

function Metric({ label, value, note, icon, tone = "blue" }) {
  return <div className="metric-card"><div className={`metric-icon ${tone}`}>{icon}</div><span className="metric-label">{label}</span><strong className="metric-value">{value}</strong>{note && <span className="metric-note">{note}</span>}</div>;
}

function Loading({ label = "Loading your workspace…" }) { return <div className="loading"><span className="spinner"></span>{label}</div>; }
function ErrorState({ message, retry }) { return <div className="error-state"><strong>We couldn’t load this information.</strong><p>{message}</p>{retry && <Button variant="secondary" onClick={retry}>Try again</Button>}</div>; }
function Empty({ title = "Nothing here yet", text = "Try adjusting your filters or add your first record." }) { return <div className="empty-state"><span>✳</span><strong>{title}</strong><p>{text}</p></div>; }
function Field({ label, children, className = "" }) { return <label className={`field ${className}`}><span>{label}</span>{children}</label>; }
function TextInput({ label, className = "", ...props }) { return <Field label={label} className={className}><input {...props} /></Field>; }
function SelectInput({ label, options, className = "", ...props }) { return <Field label={label} className={className}><select {...props}><option value="">All {label.toLowerCase()}</option>{options.map((item) => <option key={item} value={item}>{item}</option>)}</select></Field>; }

function BarList({ title, items, labelKey, valueKey, format = money }) {
  const max = Math.max(1, ...items.map((item) => Number(item[valueKey])));
  return <section className="panel"><div className="panel-heading"><div><h2>{title}</h2><p>Monthly equivalent · INR</p></div><span className="panel-menu">···</span></div>{items.length ? <div className="bar-list">{items.map((item) => <div className="bar-row" key={item[labelKey]}><div className="bar-label"><span>{item[labelKey]}</span><strong>{format(item[valueKey])}</strong></div><div className="bar-track"><span style={{ width: `${Math.max(3, Number(item[valueKey]) / max * 100)}%` }} /></div></div>)}</div> : <Empty title="No expense data yet" />}</section>;
}

function Dashboard() {
  const { data: summary, loading, error, refresh } = useResource(() => api("/dashboard/summary"), []);
  const expenses = useResource(() => api("/dashboard/expenses"), []);
  const upcoming = useResource(() => api("/dashboard/upcoming-renewals"), []);
  if (loading) return <Loading />;
  if (error) return <ErrorState message={error} retry={refresh} />;
  const metrics = [
    ["IT assets", summary.total_assets, "Across your organization", "▣", "blue"],
    ["Assigned", summary.assigned_assets, "Currently with employees", "↗", "violet"],
    ["Available", summary.available_assets, "Ready to be assigned", "✓", "green"],
    ["Under maintenance", summary.assets_under_maintenance, "Needs a closer look", "⚒", "amber"],
    ["Asset purchase value", money(summary.asset_purchase_value), "Total recorded value", "₹", "slate"],
    ["Active subscriptions", summary.active_subscriptions, "Across all providers", "↻", "blue"],
    ["Monthly run rate", money(summary.monthly_subscription_expenses), "Active subscriptions", "↗", "violet"],
    ["Annual run rate", money(summary.annual_subscription_expenses), "Active subscriptions", "▤", "blue"],
    ["Renewals in 30 days", summary.renewals_within_30_days, "Plan ahead, no surprises", "◷", "amber"],
    ["Warranty expiries", summary.warranties_within_30_days, "Coming up in 30 days", "◷", "amber"],
    ["Unused licenses", summary.unused_licenses, "Across active subscriptions", "♙", "slate"],
    ["Estimated unused cost", money(summary.unused_license_monthly_cost), "Monthly allocation · INR", "₹", "green"],
  ];
  const todayLabel = new Intl.DateTimeFormat("en-IN", { weekday: "long", month: "long", day: "numeric", timeZone: "Asia/Kolkata" }).format(new Date()).toUpperCase();
  return <div className="page-wrap">
    <PageTitle eyebrow={todayLabel} title="Good morning, Samira" description="Here’s what’s happening across your technology stack." action={<Link className="button button-primary" to="/assets/new"><span>＋</span> Add an asset</Link>} />
    <div className="section-caption"><span>AT A GLANCE</span><span className="caption-line"></span><span className="as-of">IST · {shortDate(summary.as_of_date)}</span></div>
    <div className="metric-grid">{metrics.map(([label, value, note, icon, tone]) => <Metric key={label} label={label} value={value} note={note} icon={icon} tone={tone} />)}</div>
    <div className="dashboard-charts">
      {expenses.loading ? <div className="panel"><Loading /></div> : expenses.error ? <div className="panel"><ErrorState message={expenses.error} retry={expenses.refresh} /></div> : <>
        <BarList title="Spend by category" items={expenses.data.by_category} labelKey="category" valueKey="monthly_cost" />
        <BarList title="Spend by provider" items={expenses.data.by_provider.slice(0, 6)} labelKey="service_provider" valueKey="monthly_cost" />
      </>}
    </div>
    <div className="dashboard-lower">
      <section className="panel"><div className="panel-heading"><div><h2>Coming up</h2><p>Subscription renewals in the next 30 days</p></div><Link className="text-link" to="/subscriptions">All subscriptions ↗</Link></div>
        {upcoming.loading ? <Loading /> : upcoming.error ? <ErrorState message={upcoming.error} retry={upcoming.refresh} /> : upcoming.data.renewals.length ? <div className="compact-list">{upcoming.data.renewals.slice(0, 5).map((item) => <Link className="compact-row" to={`/subscriptions/${item.id}`} key={item.id}><span className="service-logo">{initials(item.service_provider)}</span><span className="compact-main"><strong>{item.subscription_name}</strong><small>{item.service_provider} · {item.billing_cycle}</small></span><span className="compact-right"><strong>{money(item.subscription_cost)}</strong><small>{shortDate(item.next_renewal_date)}</small></span></Link>)}</div> : <Empty title="All caught up" text="No subscription renewals in the next 30 days." />}</section>
      <section className="panel"><div className="panel-heading"><div><h2>Warranty watch</h2><p>Assets expiring in the next 30 days</p></div><Link className="text-link" to="/assets">View assets ↗</Link></div>
        {upcoming.loading ? <Loading /> : upcoming.error ? <ErrorState message={upcoming.error} retry={upcoming.refresh} /> : upcoming.data.warranties.length ? <div className="compact-list">{upcoming.data.warranties.slice(0, 5).map((item) => <Link className="compact-row" to={`/assets/${item.id}`} key={item.id}><span className="service-logo hardware">{initials(item.brand)}</span><span className="compact-main"><strong>{item.asset_name}</strong><small>{item.asset_code} · {item.brand}</small></span><span className="compact-right"><strong>{shortDate(item.warranty_expiry_date)}</strong><small>Warranty expiry</small></span></Link>)}</div> : <Empty title="No warranties expiring soon" text="We’ll surface assets that need attention here." />}</section>
    </div>
    <footer className="page-foot">Your numbers, always up to date. <span>Last synced just now · All currency in INR</span></footer>
  </div>;
}

function EmployeeModal({ employee, onClose, onSaved }) {
  const notify = useToast();
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [form, setForm] = useState({ employee_id: employee?.employee_id || "", employee_name: employee?.employee_name || "", email: employee?.email || "", department: employee?.department || "", employment_status: employee?.employment_status || "Active" });
  const change = (key) => (event) => setForm((value) => ({ ...value, [key]: event.target.value }));
  async function submit(event) {
    event.preventDefault(); setSaving(true); setError("");
    try {
      await api(employee ? `/employees/${employee.id}` : "/employees", json(employee ? "PATCH" : "POST", form));
      notify(employee ? "Employee details updated." : "Employee added to your team.");
      onSaved();
    } catch (reason) { setError(errorText(reason)); } finally { setSaving(false); }
  }
  return <div className="modal-backdrop" onMouseDown={(event) => event.target === event.currentTarget && onClose()}><form className="modal-card" onSubmit={submit}><div className="modal-header"><div><div className="eyebrow">{employee ? "UPDATE TEAMMATE" : "NEW TEAMMATE"}</div><h2>{employee ? "Edit employee" : "Add an employee"}</h2></div><button type="button" className="icon-button" onClick={onClose}>×</button></div><div className="form-grid"><TextInput label="Employee name" required value={form.employee_name} onChange={change("employee_name")} placeholder="e.g. Riya Sen" /><TextInput label="Employee ID" required value={form.employee_id} onChange={change("employee_id")} placeholder="e.g. PA-2006" /><TextInput label="Email address" type="email" required value={form.email} onChange={change("email")} placeholder="name@company.com" /><TextInput label="Department" required value={form.department} onChange={change("department")} placeholder="e.g. Engineering" /><Field label="Employment status"><select value={form.employment_status} onChange={change("employment_status")}><option>Active</option><option>Inactive</option></select></Field></div>{error && <div className="form-error">{error}</div>}<div className="modal-actions"><Button type="button" variant="secondary" onClick={onClose}>Cancel</Button><Button disabled={saving}>{saving ? "Saving…" : employee ? "Save changes" : "Add employee"}</Button></div></form></div>;
}

function Employees() {
  const [filters, setFilters] = useState({ search: "", department: "" });
  const [modal, setModal] = useState(null);
  const query = new URLSearchParams(Object.entries(filters).filter(([, value]) => value));
  const { data, loading, error, refresh } = useResource(() => api(`/employees?${query}`), [filters.search, filters.department]);
  const { data: allEmployees } = useResource(() => api("/employees"), []);
  const departments = [...new Set((allEmployees || []).map((item) => item.department))];
  return <div className="page-wrap"><PageTitle eyebrow="YOUR TEAM" title="People" description="Manage teammates and keep asset assignments up to date." action={<Button onClick={() => setModal({})}><span>＋</span> Add employee</Button>} />
    <section className="panel table-panel"><div className="filter-bar"><div className="search-box"><span>⌕</span><input aria-label="Search employees" placeholder="Search name, ID or email…" value={filters.search} onChange={(event) => setFilters({ ...filters, search: event.target.value })} /></div><select aria-label="Filter department" value={filters.department} onChange={(event) => setFilters({ ...filters, department: event.target.value })}><option value="">All departments</option>{departments.map((item) => <option key={item}>{item}</option>)}</select><span className="result-count">{data?.length ?? 0} teammates</span></div>
      {loading ? <Loading /> : error ? <ErrorState message={error} retry={refresh} /> : data.length ? <div className="table-scroll"><table><thead><tr><th>EMPLOYEE</th><th>EMPLOYEE ID</th><th>DEPARTMENT</th><th>STATUS</th><th></th></tr></thead><tbody>{data.map((employee) => <tr key={employee.id}><td><div className="person-cell"><span className={`avatar ${employee.employment_status === "Inactive" ? "avatar-muted" : "avatar-green"}`}>{initials(employee.employee_name)}</span><span><strong>{employee.employee_name}</strong><small>{employee.email}</small></span></div></td><td className="mono">{employee.employee_id}</td><td>{employee.department}</td><td><Status>{employee.employment_status}</Status></td><td><button className="row-action" onClick={() => setModal(employee)}>Edit</button></td></tr>)}</tbody></table></div> : <Empty title="No teammates found" text="Add a teammate or adjust your search filters." />}
    </section>
    <div className="subtle-callout"><span>✳</span><p><strong>A quick note on assignments.</strong> Only active employees can receive a new asset assignment. Existing assignments stay in place if someone's status changes.</p></div>
    {modal && <EmployeeModal employee={modal.id ? modal : null} onClose={() => setModal(null)} onSaved={() => { setModal(null); refresh(); }} />}
  </div>;
}

function AssetList() {
  const [filters, setFilters] = useState({ search: "", category: "", status: "", sort_by: "purchase_date", sort_order: "desc" });
  const query = new URLSearchParams(Object.entries(filters).filter(([, value]) => value));
  const { data, loading, error, refresh } = useResource(() => api(`/assets?${query}`), Object.values(filters));
  const { data: employees } = useResource(() => api("/employees"), []);
  return <div className="page-wrap"><PageTitle eyebrow="HARDWARE INVENTORY" title="IT assets" description="Every device, accounted for and in the right hands." action={<Link className="button button-primary" to="/assets/new"><span>＋</span> Register asset</Link>} />
    <section className="panel table-panel"><div className="filter-bar wrap-filters"><div className="search-box"><span>⌕</span><input aria-label="Search assets" placeholder="Search asset, ID or serial number…" value={filters.search} onChange={(event) => setFilters({ ...filters, search: event.target.value })} /></div><select aria-label="Filter asset category" value={filters.category} onChange={(event) => setFilters({ ...filters, category: event.target.value })}><option value="">All categories</option>{categories.map((item) => <option key={item}>{item}</option>)}</select><select aria-label="Filter asset status" value={filters.status} onChange={(event) => setFilters({ ...filters, status: event.target.value })}><option value="">All statuses</option>{statuses.map((item) => <option key={item}>{item}</option>)}</select><select aria-label="Filter by assigned employee" value={filters.assigned_employee_id || ""} onChange={(event) => setFilters({ ...filters, assigned_employee_id: event.target.value })}><option value="">All employees</option><option value="0">Unassigned</option>{(employees || []).map((person) => <option value={person.id} key={person.id}>{person.employee_name}</option>)}</select><select aria-label="Sort assets" value={`${filters.sort_by}:${filters.sort_order}`} onChange={(event) => { const [sort_by, sort_order] = event.target.value.split(":"); setFilters({ ...filters, sort_by, sort_order }); }}><option value="purchase_date:desc">Newest first</option><option value="purchase_date:asc">Oldest first</option><option value="purchase_price:desc">Price: high to low</option><option value="purchase_price:asc">Price: low to high</option></select><span className="result-count">{data?.length ?? 0} assets</span></div>
      {loading ? <Loading /> : error ? <ErrorState message={error} retry={refresh} /> : data.length ? <div className="table-scroll"><table><thead><tr><th>ASSET</th><th>CATEGORY</th><th>BRAND</th><th>PURCHASE PRICE</th><th>ASSIGNED TO</th><th>WARRANTY</th><th>STATUS</th></tr></thead><tbody>{data.map((asset) => <tr key={asset.id}><td><Link className="table-primary-link" to={`/assets/${asset.id}`}><strong>{asset.asset_name}</strong><small>{asset.asset_code}</small></Link></td><td><span className="category-chip">{asset.asset_category}</span></td><td>{asset.brand}</td><td className="amount">{money(asset.purchase_price)}</td><td>{asset.assigned_employee?.employee_name || <span className="muted">Unassigned</span>}</td><td>{shortDate(asset.warranty_expiry_date)}</td><td><Status>{asset.asset_status}</Status></td></tr>)}</tbody></table></div> : <Empty title="No assets found" text="Try another search, or register your first IT asset." />}
    </section>
  </div>;
}

function AssetForm({ initial = null, onSubmit, saving, error, submitText }) {
  const [form, setForm] = useState({
    asset_code: initial?.asset_code || "", asset_name: initial?.asset_name || "", asset_category: initial?.asset_category || "Laptop",
    brand: initial?.brand || "", model: initial?.model || "", serial_number: initial?.serial_number || "",
    purchase_date: initial?.purchase_date || "", purchase_price: initial?.purchase_price || "",
    warranty_expiry_date: initial?.warranty_expiry_date || "", asset_status: initial?.asset_status || "Available",
    notes: initial?.notes || "",
  });
  const change = (key) => (event) => setForm({ ...form, [key]: event.target.value });
  const create = !initial;
  return <form className="panel edit-panel" onSubmit={(event) => { event.preventDefault(); const { asset_code, ...patch } = form; onSubmit(create ? form : patch); }}>
    <div className="panel-heading"><div><h2>{create ? "Asset details" : "Edit asset details"}</h2><p>Fields marked with * are required.</p></div></div>
    <div className="form-grid"><TextInput label="Asset name *" required value={form.asset_name} onChange={change("asset_name")} placeholder="e.g. ThinkPad X1 Carbon" />{create && <TextInput label="Asset ID *" required value={form.asset_code} onChange={change("asset_code")} placeholder="e.g. AST-1011" />}<Field label="Category *"><select required value={form.asset_category} onChange={change("asset_category")}>{categories.map((item) => <option key={item}>{item}</option>)}</select></Field><TextInput label="Brand *" required value={form.brand} onChange={change("brand")} placeholder="e.g. Lenovo" /><TextInput label="Model *" required value={form.model} onChange={change("model")} placeholder="e.g. X1 Carbon Gen 11" /><TextInput label="Serial number *" required value={form.serial_number} onChange={change("serial_number")} placeholder="e.g. SN-PA-7001" /><TextInput label="Purchase date *" type="date" required value={form.purchase_date} onChange={change("purchase_date")} /><TextInput label="Purchase price (INR) *" type="number" min="0.01" step="0.01" required value={form.purchase_price} onChange={change("purchase_price")} placeholder="0.00" /><TextInput label="Warranty expiry date *" type="date" required min={form.purchase_date} value={form.warranty_expiry_date} onChange={change("warranty_expiry_date")} />{!create && <Field label="Asset status"><select value={form.asset_status} onChange={change("asset_status")}>{statuses.map((item) => <option key={item}>{item}</option>)}</select></Field>}<Field className="field-wide" label="Additional notes"><textarea rows="3" value={form.notes} onChange={change("notes")} placeholder="Anything useful to know about this asset…" /></Field></div>
    {error && <div className="form-error">{error}</div>}<div className="form-footer"><Link className="button button-secondary" to={create ? "/assets" : "#"} onClick={create ? undefined : (event) => { event.preventDefault(); history.back(); }}>Cancel</Link><Button disabled={saving}>{saving ? "Saving…" : submitText}</Button></div>
  </form>;
}

function AssetCreate() {
  const navigate = useNavigate(); const notify = useToast(); const [saving, setSaving] = useState(false); const [error, setError] = useState("");
  async function submit(form) { setSaving(true); setError(""); try { const asset = await api("/assets", json("POST", form)); notify("Asset registered and ready to be assigned."); navigate(`/assets/${asset.id}`); } catch (reason) { setError(errorText(reason)); } finally { setSaving(false); } }
  return <div className="page-wrap narrow-page"><PageTitle eyebrow="HARDWARE INVENTORY" title="Register an asset" description="Add a company-owned device to your inventory." /><AssetForm onSubmit={submit} saving={saving} error={error} submitText="Register asset" /></div>;
}

function AssetDetail() {
  const { id } = useParams(); const navigate = useNavigate(); const notify = useToast();
  const { data: asset, loading, error, refresh } = useResource(() => api(`/assets/${id}`), [id]);
  const { data: employees } = useResource(() => api("/employees?status=Active"), []);
  const [saving, setSaving] = useState(false); const [saveError, setSaveError] = useState(""); const [employeeId, setEmployeeId] = useState("");
  async function update(form) { setSaving(true); setSaveError(""); try { await api(`/assets/${id}`, json("PATCH", form)); notify("Asset details saved."); refresh(); } catch (reason) { setSaveError(errorText(reason)); } finally { setSaving(false); } }
  async function assign(event) { event.preventDefault(); if (!employeeId) return; setSaving(true); try { await api(`/assets/${id}/assign`, json("POST", { employee_id: Number(employeeId) })); notify("Asset assigned to employee."); setEmployeeId(""); refresh(); } catch (reason) { setSaveError(errorText(reason)); } finally { setSaving(false); } }
  async function unassign() { if (!window.confirm("Unassign this asset and make it available again?")) return; setSaving(true); try { await api(`/assets/${id}/unassign`, { method: "POST" }); notify("Asset is now available."); refresh(); } catch (reason) { setSaveError(errorText(reason)); } finally { setSaving(false); } }
  if (loading) return <div className="page-wrap"><Loading /></div>;
  if (error) return <div className="page-wrap"><ErrorState message={error} retry={refresh} /></div>;
  if (!asset) return null;
  return <div className="page-wrap"><div className="back-link"><Link to="/assets">← Back to assets</Link></div><PageTitle eyebrow={`${asset.asset_category.toUpperCase()} · ${asset.asset_code}`} title={asset.asset_name} description={`${asset.brand} ${asset.model} · Serial ${asset.serial_number}`} action={<Status>{asset.asset_status}</Status>} />
    <div className="detail-layout"><AssetForm key={JSON.stringify(asset)} initial={asset} onSubmit={update} saving={saving} error={saveError} submitText="Save changes" />
      <aside className="detail-aside"><section className="panel"><div className="panel-heading"><div><h2>Assignment</h2><p>Assign this asset to an active teammate.</p></div></div>{asset.assigned_employee ? <div className="assigned-person"><span className="avatar avatar-green">{initials(asset.assigned_employee.employee_name)}</span><span><strong>{asset.assigned_employee.employee_name}</strong><small>{asset.assigned_employee.department}</small></span><button className="row-action" onClick={unassign} disabled={saving}>Unassign</button></div> : asset.asset_status === "Available" ? <form onSubmit={assign} className="assign-form"><Field label="Active employee"><select required value={employeeId} onChange={(event) => setEmployeeId(event.target.value)}><option value="">Choose a teammate…</option>{(employees || []).map((person) => <option value={person.id} key={person.id}>{person.employee_name} · {person.department}</option>)}</select></Field><Button disabled={saving || !employeeId}>{saving ? "Saving…" : "Assign asset"}</Button></form> : <div className="aside-note">This {asset.asset_status.toLowerCase()} asset can’t be assigned. Change its status to Available first.</div>}</section>
        <section className="panel info-panel"><div className="panel-heading"><div><h2>Purchase & warranty</h2><p>Ownership details</p></div></div><div className="info-row"><span>Purchase price</span><strong>{money(asset.purchase_price)}</strong></div><div className="info-row"><span>Purchase date</span><strong>{shortDate(asset.purchase_date)}</strong></div><div className="info-row"><span>Warranty expires</span><strong>{shortDate(asset.warranty_expiry_date)}</strong></div>{asset.notes && <div className="notes-box"><span>NOTES</span><p>{asset.notes}</p></div>}</section>
        <Button variant="danger" disabled={saving || Boolean(asset.assigned_employee_id)} onClick={async () => { if (!window.confirm("Retire this asset? You can change its status back later.")) return; try { await api(`/assets/${id}`, json("PATCH", { asset_status: "Retired" })); notify("Asset marked as retired."); refresh(); } catch (reason) { setSaveError(errorText(reason)); } }}>{asset.assigned_employee_id ? "Unassign before retiring" : "Mark as retired"}</Button>
      </aside>
    </div>
  </div>;
}

function SubscriptionList() {
  const [filters, setFilters] = useState({ search: "", status: "", category: "", billing_cycle: "" });
  const query = new URLSearchParams(Object.entries(filters).filter(([, value]) => value));
  const { data, loading, error, refresh } = useResource(() => api(`/subscriptions?${query}`), Object.values(filters));
  return <div className="page-wrap"><PageTitle eyebrow="RECURRING TECHNOLOGY" title="Subscriptions" description="Know what you’re paying for, and when it renews." action={<Link className="button button-primary" to="/subscriptions/new"><span>＋</span> Add subscription</Link>} />
    <section className="panel table-panel"><div className="filter-bar wrap-filters"><div className="search-box"><span>⌕</span><input aria-label="Search subscriptions" placeholder="Search name or provider…" value={filters.search} onChange={(event) => setFilters({ ...filters, search: event.target.value })} /></div><select aria-label="Filter subscription status" value={filters.status} onChange={(event) => setFilters({ ...filters, status: event.target.value })}><option value="">All statuses</option>{subStatuses.map((item) => <option key={item}>{item}</option>)}</select><select aria-label="Filter subscription category" value={filters.category} onChange={(event) => setFilters({ ...filters, category: event.target.value })}><option value="">All categories</option>{subscriptionCategories.map((item) => <option key={item}>{item}</option>)}</select><select aria-label="Filter billing cycle" value={filters.billing_cycle} onChange={(event) => setFilters({ ...filters, billing_cycle: event.target.value })}><option value="">All billing cycles</option>{cycles.map((item) => <option key={item}>{item}</option>)}</select><span className="result-count">{data?.length ?? 0} subscriptions</span></div>
      {loading ? <Loading /> : error ? <ErrorState message={error} retry={refresh} /> : data.length ? <div className="table-scroll"><table><thead><tr><th>SUBSCRIPTION</th><th>CATEGORY</th><th>COST / CYCLE</th><th>BILLING</th><th>NEXT RENEWAL</th><th>LICENSES</th><th>STATUS</th></tr></thead><tbody>{data.map((sub) => { const utilization = Math.round(sub.used_licenses / sub.total_licenses * 100); return <tr key={sub.id}><td><Link className="table-primary-link service-cell" to={`/subscriptions/${sub.id}`}><span className="service-logo">{initials(sub.service_provider)}</span><span><strong>{sub.subscription_name}</strong><small>{sub.service_provider}</small></span></Link></td><td><span className="category-chip">{sub.subscription_category}</span></td><td className="amount">{money(sub.subscription_cost)}</td><td>{sub.billing_cycle}</td><td>{shortDate(sub.next_renewal_date)}</td><td><span className="license-count">{sub.used_licenses}/{sub.total_licenses}</span><span className={`utilization ${utilization < 50 ? "low" : ""}`}>{utilization}% used</span></td><td><Status>{sub.subscription_status}</Status></td></tr>; })}</tbody></table></div> : <Empty title="No subscriptions found" text="Add a subscription or try adjusting your filters." />}
    </section><div className="subtle-callout"><span>↗</span><p><strong>Spot unused spend early.</strong> Subscriptions below 50% license utilization are highlighted. Unused cost is an estimate based on an even allocation of the subscription price.</p></div>
  </div>;
}

function SubscriptionForm({ initial = null, onSubmit, saving, error, submitText }) {
  const [form, setForm] = useState({
    subscription_name: initial?.subscription_name || "", service_provider: initial?.service_provider || "",
    subscription_category: initial?.subscription_category || "Productivity Software", subscription_cost: initial?.subscription_cost || "",
    billing_cycle: initial?.billing_cycle || "Monthly", subscription_start_date: initial?.subscription_start_date || "",
    next_renewal_date: initial?.next_renewal_date || "", total_licenses: initial?.total_licenses || 1,
    used_licenses: initial?.used_licenses ?? 0, subscription_status: initial?.subscription_status || "Active",
    auto_renewal: initial?.auto_renewal ?? false, notes: initial?.notes || "",
  });
  const change = (key) => (event) => setForm({ ...form, [key]: event.target.type === "checkbox" ? event.target.checked : event.target.value });
  return <form className="panel edit-panel" onSubmit={(event) => { event.preventDefault(); onSubmit(form); }}>
    <div className="panel-heading"><div><h2>{initial ? "Subscription details" : "Subscription details"}</h2><p>Keep billing and license information current.</p></div></div>
    <div className="form-grid"><TextInput label="Subscription name *" required value={form.subscription_name} onChange={change("subscription_name")} placeholder="e.g. Google Workspace" /><TextInput label="Service provider *" required value={form.service_provider} onChange={change("service_provider")} placeholder="e.g. Google" /><Field label="Category *"><select value={form.subscription_category} onChange={change("subscription_category")}>{subscriptionCategories.map((item) => <option key={item}>{item}</option>)}</select></Field><Field label="Billing cycle *"><select value={form.billing_cycle} onChange={change("billing_cycle")}>{cycles.map((item) => <option key={item}>{item}</option>)}</select></Field><TextInput label="Subscription cost (INR) *" type="number" min="0.01" step="0.01" required value={form.subscription_cost} onChange={change("subscription_cost")} placeholder="0.00" /><Field label="Status"><select value={form.subscription_status} onChange={change("subscription_status")}>{subStatuses.map((item) => <option key={item}>{item}</option>)}</select></Field><TextInput label="Start date *" type="date" required value={form.subscription_start_date} onChange={change("subscription_start_date")} /><TextInput label="Next renewal date *" type="date" required min={form.subscription_start_date} value={form.next_renewal_date} onChange={change("next_renewal_date")} /><TextInput label="Purchased licenses *" type="number" min="1" step="1" required value={form.total_licenses} onChange={change("total_licenses")} /><TextInput label="Used licenses *" type="number" min="0" step="1" max={form.total_licenses} required value={form.used_licenses} onChange={change("used_licenses")} /><label className="toggle-field"><input type="checkbox" checked={form.auto_renewal} onChange={change("auto_renewal")} /><span><strong>Auto-renewal enabled</strong><small>Informational only · no payment is made</small></span></label><Field className="field-wide" label="Additional notes"><textarea rows="3" value={form.notes} onChange={change("notes")} placeholder="Anything useful to know about this subscription…" /></Field></div>
    {error && <div className="form-error">{error}</div>}<div className="form-footer"><Link className="button button-secondary" to="/subscriptions">Cancel</Link><Button disabled={saving}>{saving ? "Saving…" : submitText}</Button></div>
  </form>;
}

function SubscriptionCreate() {
  const navigate = useNavigate(); const notify = useToast(); const [saving, setSaving] = useState(false); const [error, setError] = useState("");
  async function submit(form) { setSaving(true); setError(""); try { const record = await api("/subscriptions", json("POST", form)); notify("Subscription added to your workspace."); navigate(`/subscriptions/${record.id}`); } catch (reason) { setError(errorText(reason)); } finally { setSaving(false); } }
  return <div className="page-wrap narrow-page"><PageTitle eyebrow="RECURRING TECHNOLOGY" title="Add a subscription" description="Track a service, its renewal, and the licenses you use." /><SubscriptionForm onSubmit={submit} saving={saving} error={error} submitText="Add subscription" /></div>;
}

function SubscriptionDetail() {
  const { id } = useParams(); const navigate = useNavigate(); const notify = useToast();
  const { data: sub, loading, error, refresh } = useResource(() => api(`/subscriptions/${id}`), [id]);
  const expenses = useResource(() => api("/dashboard/expenses"), []);
  const [saving, setSaving] = useState(false); const [saveError, setSaveError] = useState("");
  async function update(form) { setSaving(true); setSaveError(""); try { await api(`/subscriptions/${id}`, json("PATCH", form)); notify("Subscription details saved."); refresh(); expenses.refresh(); } catch (reason) { setSaveError(errorText(reason)); } finally { setSaving(false); } }
  async function renew() { if (!window.confirm("Renew this subscription and move the renewal date forward by one billing cycle?")) return; setSaving(true); try { await api(`/subscriptions/${id}/renew`, { method: "POST" }); notify("Subscription renewed; next renewal date updated."); refresh(); } catch (reason) { setSaveError(errorText(reason)); } finally { setSaving(false); } }
  if (loading) return <div className="page-wrap"><Loading /></div>;
  if (error) return <div className="page-wrap"><ErrorState message={error} retry={refresh} /></div>;
  if (!sub) return null;
  const metric = expenses.data?.license_utilization?.find((item) => item.id === sub.id);
  const utilization = Math.round(sub.used_licenses / sub.total_licenses * 100);
  return <div className="page-wrap"><div className="back-link"><Link to="/subscriptions">← Back to subscriptions</Link></div><PageTitle eyebrow={`${sub.subscription_category.toUpperCase()} · ${sub.service_provider}`} title={sub.subscription_name} description={`${sub.billing_cycle} billing · Next renewal ${shortDate(sub.next_renewal_date)}`} action={<Status>{sub.subscription_status}</Status>} />
    <div className="detail-layout"><SubscriptionForm key={JSON.stringify(sub)} initial={sub} onSubmit={update} saving={saving} error={saveError} submitText="Save changes" />
      <aside className="detail-aside"><section className="panel"><div className="panel-heading"><div><h2>License utilization</h2><p>Purchased vs. in use</p></div><span className={`utilization-badge ${utilization < 50 ? "low" : ""}`}>{utilization}%</span></div><div className="license-progress"><div className={utilization < 50 ? "low" : ""} style={{ width: `${utilization}%` }} /></div><div className="license-stats"><span><strong>{sub.used_licenses}</strong> used</span><span><strong>{sub.total_licenses - sub.used_licenses}</strong> unused</span><span><strong>{sub.total_licenses}</strong> total</span></div>{metric && sub.subscription_status === "Active" && <div className="unused-cost"><span>Estimated unused cost / month</span><strong>{money(metric.unused_license_monthly_cost)}</strong></div>}</section>
        <section className="panel info-panel"><div className="panel-heading"><div><h2>Cost breakdown</h2><p>Active recurring equivalent</p></div></div><div className="info-row"><span>Cost per billing cycle</span><strong>{money(sub.subscription_cost)}</strong></div><div className="info-row"><span>Monthly equivalent</span><strong>{money(metric?.monthly_equivalent)}</strong></div><div className="info-row"><span>Annual equivalent</span><strong>{money(metric?.annual_equivalent)}</strong></div><div className="info-row"><span>Auto-renewal</span><strong>{sub.auto_renewal ? "Enabled" : "Disabled"}</strong></div><div className="info-row"><span>Next renewal</span><strong>{shortDate(sub.next_renewal_date)}</strong></div></section>
        {sub.subscription_status === "Active" && <Button disabled={saving} onClick={renew}>↻ Renew subscription</Button>}
      </aside>
    </div>
  </div>;
}

export default function App() {
  return <Shell><Routes><Route path="/" element={<Dashboard />} /><Route path="/employees" element={<Employees />} /><Route path="/assets" element={<AssetList />} /><Route path="/assets/new" element={<AssetCreate />} /><Route path="/assets/:id" element={<AssetDetail />} /><Route path="/subscriptions" element={<SubscriptionList />} /><Route path="/subscriptions/new" element={<SubscriptionCreate />} /><Route path="/subscriptions/:id" element={<SubscriptionDetail />} /><Route path="*" element={<div className="page-wrap"><PageTitle eyebrow="NOT FOUND" title="That page isn’t here" description="Try one of the sections in the navigation." /><Link className="button button-primary" to="/">Back to overview</Link></div>} /></Routes></Shell>;
}
