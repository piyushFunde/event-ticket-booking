import React, { useState, useEffect } from "react";
import {
  Routes,
  Route,
  NavLink,
  Navigate,
  Link,
  useNavigate,
  useSearchParams,
} from "react-router-dom";
import { Ticket, ArrowRight, ArrowLeft, Eye, EyeOff } from "lucide-react";
import Dashboard from "./Dashboard";
import Landing from "./Landing";
import { TicketPage, Verification } from "./Tickets";
import { apiUrl } from "./apiUrl";

function Brand() {
  return (
    <strong className="brand">
      <Ticket size={32} />
      Seatline
    </strong>
  );
}

async function request(path, method = "GET", body, token) {
  const headers = {};
  if (token) headers.Authorization = "Bearer " + token;
  if (body) headers["Content-Type"] = "application/json";
  const response = await fetch(apiUrl(path), {
    method,
    headers,
    body: JSON.stringify(body),
  });
  const data =
    response.status === 204 ? null : await response.json().catch(() => null);
  if (!response.ok)
    throw Object.assign(
      new Error(
        typeof data?.detail === "string"
          ? data.detail
          : "Request failed. Check your details and try again.",
      ),
      { status: response.status },
    );
  return { data, role: response.headers.get("X-Account-Role") };
}

function Auth({ onLogin, notice }) {
  const [params] = useSearchParams();
  const [register, setRegister] = useState(params.get("mode") === "register"),
    [visible, show] = useState(false),
    [busy, setBusy] = useState(false),
    [message, setMessage] = useState(notice);
  async function submit(e) {
    e.preventDefault();
    const form = e.currentTarget;
    const body = Object.fromEntries(new FormData(form));
    setBusy(true);
    setMessage("");
    try {
      const { data, role } = await request(
        register ? "/auth/register" : "/auth/login",
        "POST",
        body,
      );
      if (register) {
        setRegister(false);
        form.reset();
        show(false);
        setMessage("Account created. Sign in to continue.");
      } else onLogin({ token: data.access_token, role, email: body.email });
    } catch (error) {
      setMessage(error.message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <main className="auth">
      <aside>
        <Brand />
        <div>
          <h1>
            Be there.
            <br />
            <em>Feel it live.</em>
          </h1>
          <p>Discover events and book your next night out.</p>
        </div>
      </aside>
      <section>
        <form onSubmit={submit}>
          <Link to="/" className="auth-back">
            <ArrowLeft size={14} />
            Back to home
          </Link>
          <Brand />
          <h2>{register ? "Create your account" : "Welcome back"}</h2>
          <p>
            {register
              ? "Sign up to discover upcoming events."
              : "Sign in to find events and manage your tickets."}
          </p>
          <label>
            Email
            <input
              required
              type="email"
              name="email"
              autoComplete="email"
              placeholder="you@example.com"
            />
          </label>
          <label htmlFor="password">Password</label>
          <div className="relative">
            <input
              required
              id="password"
              name="password"
              type={visible ? "text" : "password"}
              autoComplete={register ? "new-password" : "current-password"}
              minLength={register ? 8 : 1}
              maxLength={register ? 128 : undefined}
              placeholder="Enter your password"
              onChange={register ? (e) => {
                const p = e.target.value;
                const rules = [
                  [p.length >= 8, "At least 8 characters"],
                  [/[A-Z]/.test(p), "One uppercase letter"],
                  [/[a-z]/.test(p), "One lowercase letter"],
                  [/[0-9]/.test(p), "One number"],
                  [/[^A-Za-z0-9]/.test(p), "One special character"],
                ];
                const hint = document.getElementById("pw-hint");
                if (hint) hint.innerHTML = p.length === 0 ? "" : rules.map(([ok, label]) =>
                  `<span style="color:${ok ? "#22c55e" : "#ef4444"}">${ok ? "✓" : "✗"} ${label}</span>`
                ).join("");
              } : undefined}
            />
            <button
              className="eye"
              aria-label={visible ? "Hide password" : "Show password"}
              type="button"
              onClick={() => show(!visible)}
            >
              {visible ? <EyeOff /> : <Eye />}
            </button>
          </div>
          {register && <div id="pw-hint" style={{display:"flex",flexDirection:"column",gap:"2px",fontSize:"0.78rem",marginTop:"4px"}} />}
          {message && (
            <p role="alert" className={message.startsWith("Account created") ? "auth-success" : "auth-error"}>
              {message}
            </p>
          )}
          <button className="btn-primary" style={{width:"100%",marginTop:24,height:48,justifyContent:"center"}} disabled={busy}>
            {busy ? "Please wait…" : register ? "Register" : "Sign in"}
            <ArrowRight size={19} />
          </button>
          <div className="switch">
            {register ? "Already registered?" : "New to Seatline?"}{" "}
            <button
              disabled={busy}
              type="button"
              onClick={(e) => {
                e.currentTarget.closest("form").reset();
                setRegister(!register);
                setMessage("");
                show(false);
              }}
            >
              {register ? "Sign in" : "Create account"}
            </button>
          </div>
        </form>
      </section>
    </main>
  );
}

const SESSION_KEY = "seatline_session";

function readSession() {
  try {
    const raw = sessionStorage.getItem(SESSION_KEY);
    if (!raw) return null;
    const parsed = JSON.parse(raw);
    if (!parsed?.token) return null;
    const payload = parsed.token.split(".")[1];
    if (payload) {
      const { exp } = JSON.parse(
        atob(payload.replaceAll("-", "+").replaceAll("_", "/")),
      );
      if (exp && exp * 1000 <= Date.now()) {
        sessionStorage.removeItem(SESSION_KEY);
        return null;
      }
    }
    return parsed;
  } catch {
    sessionStorage.removeItem(SESSION_KEY);
    return null;
  }
}

export default function App() {
  const [session, setSession] = useState(readSession),
    [notice, setNotice] = useState("");
  const navigate = useNavigate();
  function logout(message = "") {
    sessionStorage.removeItem(SESSION_KEY);
    setSession(null);
    setNotice(message);
    navigate(message ? "/login" : "/", { replace: true });
  }
  useEffect(() => {
    if (!session) return;
    const payload = session.token.split(".")[1];
    if (!payload) return;
    const expiry = JSON.parse(
      atob(payload.replaceAll("-", "+").replaceAll("_", "/")),
    ).exp;
    const timer = setTimeout(
      () => logout("Session expired. Sign in again."),
      expiry * 1000 - Date.now(),
    );
    return () => clearTimeout(timer);
  }, [session]);
  if (!session)
    return (
      <Routes>
        <Route path="/" element={<Landing />} />
        <Route
          path="/login"
          element={
            <Auth
              notice={notice}
              onLogin={(value) => {
                sessionStorage.setItem(SESSION_KEY, JSON.stringify(value));
                setSession(value);
                navigate("/", { replace: true });
              }}
            />
          }
        />
        <Route path="*" element={<Navigate to={notice ? "/login" : "/"} replace />} />
      </Routes>
    );
  async function api(...args) {
    const [path, method, body] = args;
    try {
      return (await request(path, method, body, session.token)).data;
    } catch (error) {
      if (error.status === 401) logout("Session expired. Sign in again.");
      throw error;
    }
  }
  const pages = { "/": "Events", "/bookings": "My bookings" };
  // role from header; fall back to JWT claim if header was null
  const roleFromJwt = (() => {
    try {
      const payload = session.token.split(".")[1];
      return JSON.parse(atob(payload.replaceAll("-", "+").replaceAll("_", "/"))).role;
    } catch { return null; }
  })();
  const isAdmin = session.role === "admin" || roleFromJwt === "admin";
  if (isAdmin) pages["/admin"] = "Manage events";
  if (isAdmin) pages["/verify"] = "Verify tickets";
  return (
    <>
      <header>
        <Brand />
        <nav>
          {Object.entries(pages).map(([url, title]) => (
            <NavLink key={url} to={url}>
              {title}
            </NavLink>
          ))}
        </nav>
        <div className="header-right">
          {isAdmin && <span className="admin-badge">Admin</span>}
          <button className="signout-btn" onClick={() => logout()}>Sign out</button>
        </div>
      </header>
      <Routes>
        {Object.entries(pages).map(([url, title]) => (
          <Route
            key={url}
            path={url}
            element={url === "/verify" ? <Verification api={api} /> : <Dashboard key={url} page={title} api={api} />}
          />
        ))}
        <Route path="/bookings/:id/tickets" element={<TicketPage api={api} />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </>
  );
}
