import React, { useEffect, useMemo, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import { createClient } from "@supabase/supabase-js";
import {
  Car,
  Config,
  defaultCar,
  sortCars,
  money,
  vehicleName,
  dateTime,
} from "./domain";
import ListingEditor from "./ListingEditor";
import PublicListing from "./PublicListing";
import SystemStatus from "./SystemStatus";
import BusinessSettings from "./BusinessSettings";
import PublicBusiness from "./PublicBusiness";
import PublicShop from "./PublicShop";
import DealershipDirectory from "./DealershipDirectory";
import KnowledgeSetup from "./KnowledgeSetup";
import { Workspace } from "./business";
import Icon from "./Icon";
import "./style.css";
import "./workspace.css";
const passwordRequirements = [
  { label: "At least 8 characters", check: (value: string) => value.length >= 8 },
  { label: "An uppercase and a lowercase letter", check: (value: string) => /[A-Z]/.test(value) && /[a-z]/.test(value) },
  { label: "A number", check: (value: string) => /[0-9]/.test(value) },
  { label: "A special character, such as ! or @", check: (value: string) => /[!@#$%^&*()_+\-=\[\]{};':"\\|,.<>/?`~]/.test(value) },
];

function App() {
  const [config, setConfig] = useState<Config | null>(null),
    [token, setToken] = useState("");
  const [email, setEmail] = useState(""),
    [password, setPassword] = useState(""),
    [message, setMessage] = useState(""),
    [busy, setBusy] = useState(false);
  const lock = useRef(false);
  const [register, setRegister] = useState(false);
  const [needsWorkspace, setNeedsWorkspace] = useState(false);
  const [businessName, setBusinessName] = useState("");
  const [cars, setCars] = useState<Car[]>([]),
    [car, setCar] = useState<Car | null>(null),
    [inbox, setInbox] = useState<any[]>([]);
  const [editorStage, setEditorStage] = useState(1);
  const [listingSearch, setListingSearch] = useState("");
  const [listingFilter, setListingFilter] = useState("published");
  const [workspace, setWorkspace] = useState<Workspace | null>(null);
  const [tab, setTab] = useState(new URLSearchParams(location.search).get("view") === "request-log" ? "Request log" : "Listings"),
    [editorKey, setEditorKey] = useState(0);
  const operator = /^\/operator\/?$/.test(location.pathname);
  const lid = location.pathname.startsWith("/listing/")
    ? location.pathname.split("/")[2]
    : null;
  const shopId = location.pathname.startsWith("/shop/")
    ? location.pathname.split("/")[2]
    : null;
  const businessId = location.pathname.startsWith("/business/")
    ? location.pathname.split("/")[2]
    : null;
  const authClient = useMemo(() => operator && config?.supabaseUrl && config?.supabaseKey
    ? createClient(config.supabaseUrl, config.supabaseKey, { auth: {
      persistSession: false, autoRefreshToken: true, detectSessionInUrl: false,
    }}) : null, [operator, config?.supabaseUrl, config?.supabaseKey]);
  useEffect(() => {
    if (!authClient) return;
    const { data } = authClient.auth.onAuthStateChange((_event, session) => setToken(session?.access_token || ""));
    return () => { data.subscription.unsubscribe(); authClient.auth.stopAutoRefresh(); };
  }, [authClient]);
  async function api(path: string, method = "GET", body?: unknown) {
    const r = await fetch("/api" + path, {
      method,
      headers: {
        "Content-Type": "application/json",
        ...(token ? { Authorization: "Bearer " + token } : {}),
      },
      body: body === undefined ? undefined : JSON.stringify(body),
    });
    const data = await r.json();
    if (!r.ok) {
      if (r.status === 422 && path.endsWith("/assist") && typeof data.detail === "string")
        throw Error(data.detail);
      if (r.status === 422)
        throw Error("Please check the required fields and use valid numbers.");
      const requestId = r.headers.get("X-Request-ID");
      throw Object.assign(Error(
        typeof data.detail === "string"
          ? data.detail
          : "We could not complete that action. Please try again.",
      ), { requestId, workspaceRequired: r.headers.get("X-Workspace-Required") === "1" });
    }
    return data;
  }
  async function run(fn: () => Promise<void>) {
    if (lock.current) return;
    lock.current = true;
    setBusy(true);
    setMessage("");
    try {
      await fn();
    } catch (e) {
      setMessage(
        e instanceof Error
          ? e.message
          : "Something went wrong. Please try again.",
      );
    } finally {
      lock.current = false;
      setBusy(false);
    }
  }
  function select(c: Car | null) {
    setEditorStage(1);
    setCar(c);
    setEditorKey((k) => k + 1);
    if (c) sessionStorage.setItem("frontdesk-selected-listing", c.id);
    else sessionStorage.removeItem("frontdesk-selected-listing");
  }
  async function load() {
    const [cs, is, ws] = await Promise.all([
      api("/listings"),
      api("/inquiries"),
      api("/workspace"),
    ]);
    setCars(sortCars(cs));
    setInbox(is);
    setWorkspace(ws);
    return cs as Car[];
  }
  async function openWorkspace() {
    let cs: Car[];
    try {
      cs = await load();
    } catch (err) {
      if (!(err as { workspaceRequired?: boolean }).workspaceRequired || !config?.operatorSignupEnabled)
        throw err;
      const { id } = await api("/operator/onboarding", "POST");
      if (!id) {
        setNeedsWorkspace(true);
        return;
      }
      cs = await load();
      setTab("Business settings");
    }
    const published = cs.filter((c) => c.published_revision !== null);
    const initial = published.length ? published : cs;
    setListingFilter(published.length ? "published" : "draft");
    select(initial.find((c) => c.id === sessionStorage.getItem("frontdesk-selected-listing")) ||
      defaultCar(initial) || null);
    setNeedsWorkspace(false);
  }
  useEffect(() => {
    api("/config")
      .then(setConfig)
      .catch(() =>
        setMessage("The service is unavailable. Please reload in a moment."),
      );
  }, []);
  useEffect(() => {
    if (token && !busy && !workspace && !needsWorkspace && !message) void run(openWorkspace);
  }, [token, busy, workspace, needsWorkspace, message]);
  const salon = workspace?.profile && workspace.profile.domain !== "dealership";
  const tabs = [
    ...(!salon ? ["Listings"] : []),
    ...(workspace?.role === "owner" ? ["Owner knowledge"] : []),
    "Inquiries",
    "Business settings",
  ];
  const visibleTab = tab === "Request log" && workspace?.role === "owner"
    ? "Request log"
    : tabs.includes(tab) ? tab : "Business settings";
  return (
    <main className={token && operator && workspace ? "owner-app" : "public-app"}>
      {(!workspace || shopId || businessId || lid) && <header>
        <a className="brand" href="/">
          <Icon name="brand" /> FrontDesk <strong>AI</strong>
        </a>
        {!lid && !shopId && !businessId && (
          <a className="button" href={operator ? "/" : "/operator"}>
            {operator ? "Customer home" : "Operator sign-in"}
          </a>
        )}
      </header>}
      {config?.rehearsal && (
        <p className="notice">
          Test environment · Sample data and simulated sign-in
        </p>
      )}
      {shopId ? (
        config && <PublicShop key={shopId} id={shopId} api={api} config={config} />
      ) : businessId ? (
        <PublicBusiness id={businessId} api={api} />
      ) : lid ? (
        config && <PublicListing id={lid} api={api} config={config} />
      ) : !operator ? (
        <DealershipDirectory api={api} />
      ) : !token ? (
        <div className="login-layout">
          <div>
            <p className="eyebrow">Your business front desk</p>
            <h1>
              Clear answers.
              <br />
              Your business rules.
              <br />
              Human approval.
            </h1>
            <p className="lead">
              Publish approved business information and give customer inquiries
              a place for follow-up.
            </p>
          </div>
          <section>
            <h2>{register ? "Register your business" : "Welcome back"}</h2>
            {register ? (
              <p>{config?.rehearsal
                ? "Use an @example.invalid email for rehearsal. Email confirmation is simulated."
                : "Confirm your email, then sign in to open your workspace."}</p>
            ) : <p>Sign in with your business account.</p>}
            <form
              onSubmit={(e) => {
                e.preventDefault();
                run(async () => {
                  if (!config)
                    throw Error("Please wait for the service to connect.");
                  if (!authClient) throw Error("Sign-in configuration is unavailable.");
                  if (register) {
                    if (!passwordRequirements.every(({ check }) => check(password)))
                      throw Error("Choose a password that meets all four requirements.");
                    const name = businessName.trim();
                    if (!name) throw Error("Enter your business name.");
                    const { data, error } = await authClient.auth.signUp({
                      email: email.trim(), password,
                      options: {
                        emailRedirectTo: window.location.origin + "/operator",
                        data: { frontdesk_business_name: name },
                      },
                    });
                    if (error) throw Error(error.message);
                    setBusinessName("");
                    setPassword("");
                    setRegister(false);
                    if (data.session) {
                      setToken(data.session.access_token);
                    } else {
                      setMessage("Check your email to confirm your account, then sign in.");
                    }
                    return;
                  }
                  const { data, error } = await authClient.auth.signInWithPassword({
                    email,
                    password,
                  });
                  if (error || !data.session)
                    throw Error(
                      "Sign-in failed. Check your email and password, then try again.",
                    );
                  setToken(data.session.access_token);
                  setPassword("");
                });
              }}
            >
              {register && <label>
                Business name
                <input required maxLength={120} autoComplete="organization" value={businessName}
                  onChange={(e) => setBusinessName(e.target.value)} />
              </label>}
              <label>
                Email
                <input
                  type="email"
                  required
                  autoComplete="username"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                />
              </label>
              <label>
                Password
                <input
                  type="password"
                  required
                  autoComplete={register ? "new-password" : "current-password"}
                  aria-describedby={register ? "password-requirements" : undefined}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                />
              </label>
              {register && <ul id="password-requirements" className="password-requirements">
                {passwordRequirements.map(({ label, check }) => <li key={label}>
                  <span aria-hidden="true">{check(password) ? "✓" : "○"}</span> {label}
                </li>)}
              </ul>}
              <button className="primary" disabled={busy || !config}>
                {busy ? "Please wait…" : register ? "Create account" : "Sign in"}
              </button>
            </form>
            {config?.operatorSignupEnabled && (
              <button type="button" className="text-button" disabled={busy} onClick={() => {
                setRegister(!register);
                setPassword("");
                setMessage("");
              }}>{register ? "Back to sign in" : "Register a new business"}</button>
            )}
          </section>
        </div>
      ) : !workspace ? (
        <section>
          {needsWorkspace ? <>
            <h1>Set up your business</h1>
            <form onSubmit={(e) => {
              e.preventDefault();
              void run(async () => {
                await api("/operator/business", "POST", { name: businessName.trim() });
                setBusinessName("");
                await openWorkspace();
                setTab("Business settings");
              });
            }}>
              <label>Business name
                <input required maxLength={120} value={businessName} onChange={(e) => setBusinessName(e.target.value)} />
              </label>
              <button className="primary" disabled={busy || !businessName.trim()}>Create workspace</button>
            </form>
          </> : !message && <p role="status">Loading your workspace…</p>}
          {message && <p role="alert">{message}</p>}
          {!needsWorkspace && message && <button className="primary" disabled={busy}
            onClick={() => void run(openWorkspace)}>Retry loading workspace</button>}
          <button className="text-button" disabled={busy} onClick={() => {
            void authClient?.auth.signOut();
            setToken("");
            setNeedsWorkspace(false);
            setMessage("");
          }}>Sign out</button>
        </section>
      ) : (
        <div className="owner-shell">
          <aside className="workspace-sidebar" aria-label="Business workspace">
            <a className="brand side-brand" href="/operator"><Icon name="brand" /> FrontDesk <strong>AI</strong></a>
            <p className="sidebar-label">Workspace</p>
          <nav aria-label="Dashboard sections">
            {tabs.map((t) => (
              <button
                key={t}
                aria-current={visibleTab === t ? "page" : undefined}
                disabled={busy}
                className={visibleTab === t ? "active" : ""}
                onClick={() => {
                  setTab(t);
                  setMessage("");
                }}
              >
                <Icon name={t} /><span>{t}</span>
                {t === "Inquiries" && (
                  <span className="count">
                    {inbox.filter((i) => i.status === "open").length}
                  </span>
                )}
              </button>
            ))}
          </nav>
            <div className="sidebar-bottom">
              <div className="sidebar-account"><span className="account-avatar">{(workspace?.name || email || "B").slice(0,1).toUpperCase()}</span><span><strong>{workspace?.profile?.name || workspace?.name || "Your business"}</strong><small>{workspace?.role === "owner" ? "Owner workspace" : "Staff workspace"}</small></span></div>
              <button className="signout-button" disabled={busy} onClick={() => { authClient?.auth.signOut(); setToken(""); setTab("Business settings"); setWorkspace(null); setCars([]); setInbox([]); setCar(null); setMessage("Signed out."); }}><Icon name="logout" /> Sign out</button>
            </div>
          </aside>
          <div className="workspace-main">
            <header className="workspace-topbar">
              <strong>{visibleTab}</strong>
              {workspace && !salon && <a className="button" href={"/shop/" + workspace.id} target="_blank" rel="noreferrer">Open customer site</a>}
            </header>
            <div className="workspace-content">
              {visibleTab === "Listings" && <div className="dashboard-heading"><div><p className="eyebrow">Your business, at a glance</p><h1>Your front desk</h1></div><div className="workspace-metrics" aria-label="Workspace summary"><span><strong>{cars.filter(c => c.published_revision !== null).length}</strong> Published</span><span><strong>{cars.filter(c => c.published_revision === null).length}</strong> Private drafts</span><span><strong>{inbox.filter(i => i.status === "open").length}</strong> Open inquiries</span></div></div>}
          {message && (
            <p className="notice" role="status" aria-live="polite">
              {message}
            </p>
          )}
          {visibleTab === "Owner knowledge" && workspace && (
            <KnowledgeSetup
              api={api}
              run={run}
              busy={busy}
              notify={setMessage}
              businessId={workspace.id}
            />
          )}
          {visibleTab === "Business settings" && workspace && (
            <BusinessSettings
              workspace={workspace}
              api={api}
              run={run}
              busy={busy}
              refresh={async () => {
                await load();
              }}
              notify={setMessage}
            />
          )}
          {visibleTab === "Listings" && (
            <>
              <div className="section-heading">
                <div>
                  <h2>Listings</h2>
                  <p className="muted">
                    Prepare privately. Publish only after owner review.
                  </p>
                </div>
                <div className="actions">
                  <button
                    disabled={busy}
                    onClick={() =>
                      run(async () => {
                        const cs = await load();
                        const visible = cs.filter((c) => listingFilter === "all" ||
                          (listingFilter === "published") === (c.published_revision !== null));
                        select(visible.find((c) => c.id === car?.id) || defaultCar(visible) || null);
                        setMessage("Saved records refreshed.");
                      })
                    }
                  >
                    Refresh records
                  </button>
                  <button
                    className="primary"
                    disabled={busy}
                    onClick={() => select(null)}
                  >
                    + New listing
                  </button>
                </div>
              </div>
              <div className="workspace">
                <aside className="listing-list" aria-label="Saved vehicles">
                  <div className="listing-tools">
                    <label>Find a vehicle<input type="search" placeholder="Make, model or year" value={listingSearch} onChange={e => setListingSearch(e.target.value)} /></label>
                    <label>Show<select aria-label="Filter listings" value={listingFilter} onChange={e => {
                      const filter = e.target.value;
                      setListingFilter(filter);
                      if (filter !== "all" && (!car || (filter === "published") !== (car.published_revision !== null))) {
                        select(defaultCar(cars.filter((c) => (filter === "published") === (c.published_revision !== null))) || null);
                      }
                    }}><option value="published">Published</option><option value="draft">Private drafts</option><option value="all">All listings</option></select></label>
                  </div>
                  {cars.length === 0 && (
                    <p className="empty">
                      No vehicles yet. Create your first listing.
                    </p>
                  )}
                  {cars.filter(c => vehicleName(c.facts).toLowerCase().includes(listingSearch.toLowerCase()) && (listingFilter === "all" || (listingFilter === "published" ? c.published_revision !== null : c.published_revision === null))).map((c) => {
                    const matches = cars.filter(
                      (v) => vehicleName(v.facts) === vehicleName(c.facts),
                    );
                    const duplicate = matches.length > 1;
                    return (
                      <button
                        className={
                          "vehicle-card " + (c.id === car?.id ? "selected" : "")
                        }
                        key={c.id}
                        disabled={busy}
                        onClick={() => select(c)}
                      >
                        <span
                          className={
                            "badge " +
                            (c.published_revision !== null ? "green" : "")
                          }
                        >
                          {c.published_revision !== null
                            ? "Published"
                            : "Draft"}
                        </span>
                        <strong>{vehicleName(c.facts)}</strong>
                        <span>
                          {money(c.facts.price)} ·{" "}
                          {c.facts.mileage.toLocaleString()} miles
                        </span>
                        <small>
                          Saved r{c.revision} · Public{" "}
                          {c.published_revision === null
                            ? "none"
                            : "r" + c.published_revision}
                        </small>
                        {c.published_at && (
                          <small>Published {dateTime(c.published_at)}</small>
                        )}
                        {duplicate && (
                          <span className="duplicate">
                            {defaultCar(matches)?.id === c.id
                              ? "Latest published copy"
                              : "Earlier listing"}
                          </span>
                        )}
                      </button>
                    );
                  })}
                </aside>
                <ListingEditor
                  key={editorKey}
                  stage={editorStage}
                  setStage={setEditorStage}
                  car={car}
                  api={api}
                  run={run}
                  busy={busy}
                  aiEnabled={!!config?.aiEnabled}
                  refresh={async () => {
                    await load();
                  }}
                  onSaved={(c) => {
                    setCar(c);
                    if (listingFilter !== "all") setListingFilter(c.published_revision === null ? "draft" : "published");
                    setEditorKey((k) => k + 1);
                    sessionStorage.setItem("frontdesk-selected-listing", c.id);
                  }}
                  onDeleted={() => select(null)}
                  notify={setMessage}
                />
              </div>
            </>
          )}
          {visibleTab === "Inquiries" && (
            <section>
              <div className="section-heading">
                <div>
                  <p className="eyebrow">Customer follow-up</p>
                  <h1>Inquiries</h1>
                </div>
                <button
                  disabled={busy}
                  onClick={() =>
                    run(async () => {
                      await load();
                      setMessage("Inbox refreshed.");
                    })
                  }
                >
                  Refresh inquiries
                </button>
              </div>
              <p className="muted">
                Newest first. Follow up using the customer’s contact details.
              </p>
              {inbox.length === 0 ? (
                <div className="empty">
                  <h3>You’re all caught up</h3>
                  <p>Customer handoffs will appear here.</p>
                </div>
              ) : (
                inbox.map((i) => (
                  <article className="inquiry" key={i.id}>
                    <div>
                      <span
                        className={
                          "badge " + (i.status === "resolved" ? "green" : "")
                        }
                      >
                        {i.status}
                      </span>
                      <h3>{i.vehicle_name}</h3>
                      <p className="inquiry-question">{i.message}</p>
                      <p>
                        <strong>Contact:</strong> {i.contact}
                      </p>
                      {i.kind === "business" && (
                        <dl>
                          {Object.entries(i.answers).map(([key, value]) => (
                            <div key={key}>
                              <dt>
                                {i.answer_labels?.[key] ||
                                  key.replaceAll("-", " ")}
                              </dt>
                              <dd>{String(value)}</dd>
                            </div>
                          ))}
                        </dl>
                      )}
                      {i.kind === "shopping" && (
                        <details>
                          <summary>
                            Customer requirements and selected vehicles
                          </summary>
                          <dl>
                            {Object.entries(i.context.preferences).map(
                              ([key, value]) => (
                                <div key={key}>
                                  <dt>{key.replaceAll("_", " ")}</dt>
                                  <dd>
                                    {key === "budget_cents" && value !== null
                                      ? money(Number(value))
                                      : Array.isArray(value)
                                        ? value.join(", ") || "None"
                                        : value === null
                                          ? "Not specified"
                                          : String(value)}
                                  </dd>
                                </div>
                              ),
                            )}
                          </dl>
                          {i.context.listings.map((l: any) => (
                            <p key={l.id}>
                              {vehicleName(l.facts)} · {money(l.facts.price)} ·
                              approved revision {l.revision}
                            </p>
                          ))}
                        </details>
                      )}
                      <time dateTime={i.created_at}>
                        {dateTime(i.created_at)}
                      </time>
                    </div>
                    <label>
                      Status
                      <select
                        aria-label={"Status for " + i.vehicle_name + " inquiry"}
                        disabled={busy}
                        value={i.status}
                        onChange={(e) =>
                          run(async () => {
                            await api(
                              (i.kind === "shopping"
                                ? "/shopping/inquiries/"
                                : i.kind === "business"
                                  ? "/business/inquiries/"
                                  : "/inquiries/") + i.id,
                              "PATCH",
                              { status: e.target.value },
                            );
                            await load();
                            setMessage("Inquiry status saved.");
                          })
                        }
                      >
                        {["open", "pending", "resolved"].map((s) => (
                          <option key={s} value={s}>
                            {s[0].toUpperCase() + s.slice(1)}
                          </option>
                        ))}
                      </select>
                    </label>
                  </article>
                ))
              )}
            </section>
          )}
          {visibleTab === "Request log" && <SystemStatus api={api} />}
          {workspace?.role === "owner" && visibleTab !== "Request log" && (
            <footer className="owner-utilities">
              <button className="text-button" onClick={() => { setTab("Request log"); window.scrollTo(0, 0); }}>Request log</button>
            </footer>
          )}
            </div>
          </div>
        </div>
      )}
      {!token && message && (
        <p role="alert" className="notice">
          {message}
        </p>
      )}
      {!token && <footer>FrontDesk AI</footer>}
    </main>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
