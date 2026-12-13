import React, { useState, useEffect, useLayoutEffect, useRef } from "react";
import { Link } from "react-router-dom";
import { CalendarDays, MapPin, Search, SlidersHorizontal, X, Minus, Plus, AlertTriangle, Ticket } from "lucide-react";

const fmt = (v) =>
  "₹" + Number(v).toLocaleString("en-IN", { minimumFractionDigits: 0, maximumFractionDigits: 0 });
const when = (v) =>
  new Date(v).toLocaleString("en-IN", { dateStyle: "medium", timeStyle: "short" });
const local = (v) => {
  const d = new Date(v);
  return new Date(d.getTime() - d.getTimezoneOffset() * 60000).toISOString().slice(0, 16);
};

const CATEGORIES = ["Concert", "Conference", "Sports", "Theatre", "Festival", "Workshop", "Other"];

const categoryColor = (cat) => {
  const map = { Concert: "#ede9ff", Conference: "#e0f0ff", Sports: "#e6f9f0", Theatre: "#ffe9f0", Festival: "#fff3e0", Workshop: "#f0f4ff" };
  return map[cat] || "#f0f0f0";
};
const categoryText = (cat) => {
  const map = { Concert: "#5636c5", Conference: "#1a6fa8", Sports: "#1a7a52", Theatre: "#a8265a", Festival: "#a85a00", Workshop: "#2a4ab5" };
  return map[cat] || "#444";
};

function Badge({ label, color, textColor }) {
  return (
    <span style={{ background: color || categoryColor(label), color: textColor || categoryText(label), padding: "3px 10px", borderRadius: 20, fontSize: 12, fontWeight: 700 }}>
      {label}
    </span>
  );
}

function SeatsBadge({ seats }) {
  if (seats === 0) return <span className="seats-badge sold">Sold out</span>;
  if (seats <= 10) return <span className="seats-badge low">Only {seats} seats left</span>;
  return <span className="seats-badge ok">{seats} seats left</span>;
}

function StatusBadge({ status }) {
  if (status === "confirmed") return <span className="status-badge confirmed">Confirmed</span>;
  return <span className="status-badge cancelled">Cancelled</span>;
}

function FiltersPanel({ apply, activeCount }) {
  const [open, setOpen] = useState(false);
  const [minPrice, setMinPrice] = useState("");
  function submit(e) {
    e.preventDefault();
    const params = new URLSearchParams();
    for (const [name, value] of new FormData(e.currentTarget)) {
      if (value.trim())
        params.set(name, name.startsWith("date_") ? new Date(value).toISOString() : value.trim());
    }
    apply(params.toString());
  }
  function reset() {
    setMinPrice("");
    apply("");
  }
  return (
    <form className="filters-wrap" onSubmit={submit} onReset={reset}>
      <div className="filters-top">
        <label className="filter-name">
          Search by name
          <input name="name" type="text" placeholder="Jazz, summit, derby" />
        </label>
        <label className="filter-cat">
          Category
          <select name="category">
            <option value="">All categories</option>
            {CATEGORIES.map((c) => <option key={c}>{c}</option>)}
          </select>
        </label>
        <div className="filter-actions">
          <button type="button" className="btn-outline filters-toggle" onClick={() => setOpen(!open)}>
            <SlidersHorizontal size={16} />
            Filters
            {activeCount > 0 && <span className="filter-count">{activeCount}</span>}
          </button>
          <button className="btn-primary">
            <Search size={16} />
            Search
          </button>
        </div>
      </div>
      {open && (
        <div className="filters-extra">
          <label>
            Venue
            <input name="venue" type="text" placeholder="Any venue" />
          </label>
          <label>
            From
            <input name="date_from" type="date" />
          </label>
          <label>
            Until
            <input name="date_to" type="date" />
          </label>
          <label>
            Min price (₹)
            <input name="min_price" type="number" min="0" step="0.01" value={minPrice} onChange={e => setMinPrice(e.target.value)} placeholder="500" />
          </label>
          <label>
            Max price (₹)
            <input name="max_price" type="number" min="0" step="0.01" placeholder="No limit" />
          </label>
          <div className="filter-extra-actions">
            <button type="reset" className="btn-ghost">Reset filters</button>
          </div>
        </div>
      )}
    </form>
  );
}

function useModalDialog() {
  const dialog = useRef(null);
  useLayoutEffect(() => {
    const element = dialog.current;
    element.showModal();
    // Close before React removes the node so the browser restores opener focus.
    return () => element.close?.();
  }, []);
  return dialog;
}

function BookDialog({ item, close, save }) {
  const dialog = useModalDialog();
  const [qty, setQty] = useState(1);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const max = item.available_seats;
  const total = Math.round(Number(item.ticket_price) * 100 * qty) / 100;

  async function submit(e) {
    e.preventDefault();
    setBusy(true);
    try { await save({ tickets: qty }); }
    catch (err) { setError(err.message); setBusy(false); }
  }

  return (
    <dialog ref={dialog} onCancel={e => { e.preventDefault(); if (!busy) close(); }}>
      <div className="dialog-header">
        <div>
          <h2>Book tickets</h2>
          <p className="dialog-sub">{item.name} · {when(item.scheduled_at)}</p>
        </div>
        <button type="button" className="btn-icon" onClick={close} disabled={busy}><X size={18} /></button>
      </div>
      <form onSubmit={submit}>
        <div className="qty-box">
          <div>
            <div className="qty-label">Number of tickets</div>
            <div className="qty-sub">{max} seats left in total</div>
          </div>
          <div className="qty-controls">
            <button type="button" className="qty-btn" onClick={() => setQty(q => Math.max(1, q - 1))} disabled={qty <= 1}><Minus size={16} /></button>
            <span className="qty-val">{qty}</span>
            <button type="button" className="qty-btn" onClick={() => setQty(q => Math.min(max, q + 1))} disabled={qty >= max}><Plus size={16} /></button>
          </div>
        </div>
        <div className="price-breakdown">
          <div className="price-row"><span>Price per ticket</span><span>{fmt(item.ticket_price)}</span></div>
          <div className="price-row"><span>Tickets</span><span>× {qty}</span></div>
          <div className="price-row total"><span>Total</span><span>{fmt(total)}</span></div>
        </div>
        {error && <p className="dialog-error">{error}</p>}
        <div className="dialog-footer">
          <button type="button" className="btn-outline" onClick={close} disabled={busy}>Not now</button>
          <button type="submit" className="btn-primary" disabled={busy}>{busy ? "Booking…" : "Confirm booking"}</button>
        </div>
      </form>
    </dialog>
  );
}

function CancelDialog({ item, close, save }) {
  const dialog = useModalDialog();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function confirm() {
    setBusy(true);
    try { await save({}); }
    catch (err) { setError(err.message); setBusy(false); }
  }

  return (
    <dialog ref={dialog} onCancel={e => { e.preventDefault(); if (!busy) close(); }}>
      <div className="cancel-icon"><AlertTriangle size={28} color="#c0392b" /></div>
      <h2>Cancel this booking?</h2>
      <p className="dialog-sub" style={{ marginTop: 8 }}>
        {item.event_name} · {item.tickets} ticket{item.tickets !== 1 ? "s" : ""} · {fmt(item.total_price)}. The tickets go back on sale straight away, and a cancelled booking cannot be restored.
      </p>
      <div className="cancel-note">
        You can cancel until the event starts on {when(item.scheduled_at)}.
      </div>
      {error && <p className="dialog-error">{error}</p>}
      <div className="dialog-footer">
        <button type="button" className="btn-outline" onClick={close} disabled={busy}>Keep booking</button>
        <button type="button" className="btn-danger" onClick={confirm} disabled={busy}>{busy ? "Cancelling…" : "Yes, cancel booking"}</button>
      </div>
    </dialog>
  );
}

function EventFormDialog({ item, action, close, save }) {
  const dialog = useModalDialog();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const edit = action === "Edit";

  async function submit(e) {
    e.preventDefault();
    const body = Object.fromEntries(new FormData(e.currentTarget));
    if (body.scheduled_at) {
      body.scheduled_at = edit && body.scheduled_at === local(item.scheduled_at)
        ? item.scheduled_at
        : new Date(body.scheduled_at).toISOString();
      body.available_seats = edit ? item.available_seats : Number(body.available_seats);
    }
    setBusy(true);
    try { await save(body); }
    catch (err) { setError(err.message); setBusy(false); }
  }

  return (
    <dialog ref={dialog} onCancel={e => { e.preventDefault(); if (!busy) close(); }}>
      <div className="dialog-header">
        <h2>{edit ? "Edit event" : "Add event"}</h2>
        <button type="button" className="btn-icon" onClick={close} disabled={busy}><X size={18} /></button>
      </div>
      <form onSubmit={submit} className="event-form">
        <div className="form-row">
          <label>Event code<input name="code" required maxLength={64} defaultValue={item.code} /></label>
          <label>Name<input name="name" required maxLength={200} defaultValue={item.name} /></label>
        </div>
        <div className="form-row">
          <label>Venue<input name="venue" required maxLength={200} defaultValue={item.venue} /></label>
          <label>Category
            <select name="category" required defaultValue={item.category || ""}>
              <option value="" disabled>Select…</option>
              {CATEGORIES.map(c => <option key={c}>{c}</option>)}
            </select>
          </label>
        </div>
        <div className="form-row">
          <label>Date and time<input name="scheduled_at" type="datetime-local" required defaultValue={edit ? local(item.scheduled_at) : ""} /></label>
          <label>Ticket price (₹)<input name="ticket_price" type="number" required min="0" step="0.01" defaultValue={item.ticket_price} /></label>
          {!edit && <label>Seats available<input name="available_seats" type="number" required min="0" /></label>}
        </div>
        {error && <p className="dialog-error">{error}</p>}
        <div className="dialog-footer">
          <button type="button" className="btn-outline" onClick={close} disabled={busy}>Clear form</button>
          <button type="submit" className="btn-primary" disabled={busy}>{busy ? "Saving…" : "Save event"}</button>
        </div>
      </form>
    </dialog>
  );
}

function AddSeatsDialog({ item, close, save }) {
  const dialog = useModalDialog();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function submit(e) {
    e.preventDefault();
    const body = { seats: Number(Object.fromEntries(new FormData(e.currentTarget)).seats) };
    setBusy(true);
    try { await save(body); }
    catch (err) { setError(err.message); setBusy(false); }
  }

  return (
    <dialog ref={dialog} onCancel={e => { e.preventDefault(); if (!busy) close(); }}>
      <div className="dialog-header">
        <h2>Add seats</h2>
        <button type="button" className="btn-icon" onClick={close} disabled={busy}><X size={18} /></button>
      </div>
      <p className="dialog-sub">{item.name}</p>
      <form onSubmit={submit}>
        <label style={{ marginTop: 16 }}>Number of seats to add<input name="seats" type="number" required min="1" autoFocus /></label>
        {error && <p className="dialog-error">{error}</p>}
        <div className="dialog-footer">
          <button type="button" className="btn-outline" onClick={close} disabled={busy}>Cancel</button>
          <button type="submit" className="btn-primary" disabled={busy}>{busy ? "Saving…" : "Add seats"}</button>
        </div>
      </form>
    </dialog>
  );
}

function DeleteDialog({ item, close, save }) {
  const dialog = useModalDialog();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function confirm() {
    setBusy(true);
    try { await save({}); }
    catch (err) { setError(err.message); setBusy(false); }
  }

  return (
    <dialog ref={dialog} onCancel={e => { e.preventDefault(); if (!busy) close(); }}>
      <div className="cancel-icon"><AlertTriangle size={28} color="#c0392b" /></div>
      <h2>Delete event?</h2>
      <p className="dialog-sub" style={{ marginTop: 8 }}>{item.name} will be permanently deleted.</p>
      {error && <p className="dialog-error">{error}</p>}
      <div className="dialog-footer">
        <button type="button" className="btn-outline" onClick={close} disabled={busy}>Cancel</button>
        <button type="button" className="btn-danger" onClick={confirm} disabled={busy}>{busy ? "Deleting…" : "Confirm delete"}</button>
      </div>
    </dialog>
  );
}

export default function Dashboard({ page, api }) {
  const admin = page === "Manage events";
  const mine = page === "My bookings";
  const [rows, setRows] = useState(null);
  const [query, setQuery] = useState("");
  const [modal, open] = useState(null);
  const [message, notify] = useState("");
  const [revision, reload] = useState(0);
  const [error, setError] = useState("");
  const [filter, setFilter] = useState("All");

  useEffect(() => {
    let active = true;
    setError(""); setRows(null);
    api(mine ? "/bookings/me" : query ? "/events/search?" + query : "/events")
      .then(data => { if (active) setRows(data); })
      .catch(err => { if (active) setError(err.message); });
    return () => { active = false; };
  }, [query, revision]);

  async function save(body) {
    const { item, action } = modal;
    const path = "/events/" + item.id;
    const map = {
      "Book tickets": [path + "/book", "POST", `Booking confirmed for ${item.name}.`],
      "Cancel booking": ["/bookings/" + item.id + "/cancel", "POST",
        `Booking cancelled. ${item.tickets} ticket${item.tickets !== 1 ? "s" : ""} went back to ${item.event_name}.`],
      "Add seats": [path + "/add-seats", "POST", "Seats added."],
      "Create event": ["/events", "POST", "Event created."],
      "Edit": [path, "PUT", "Event updated."],
      "Delete": [path, "DELETE", "Event deleted."],
    };
    const [url, method, success] = map[action];
    try {
      await api(url, method, Object.keys(body).length ? body : undefined);
      notify(success);
      open(null);
    } finally {
      reload(n => n + 1);
    }
  }

  const filtered = rows
    ? mine && filter !== "All"
      ? rows.filter(r => r.status === filter.toLowerCase())
      : rows
    : null;

  const confirmedCount = rows ? rows.filter(r => r.status === "confirmed").length : 0;
  const cancelledCount = rows ? rows.filter(r => r.status === "cancelled").length : 0;

  return (
    <main className="dashboard">
      {mine ? (
        <>
          <h1>My bookings</h1>
          <p className="page-sub">Totals use the ticket price at the time you booked.</p>
          {message && <div className="success-banner">✓ {message}</div>}
          {rows && (
            <div className="filter-tabs">
              {[["All", rows.length], ["Confirmed", confirmedCount], ["Cancelled", cancelledCount]].map(([label, count]) => (
                <button key={label} className={`tab${filter === label ? " active" : ""}`} onClick={() => setFilter(label)}>
                  {label} <span className="tab-count">{count}</span>
                </button>
              ))}
            </div>
          )}
          {error ? <p className="alert">{error}</p>
            : !filtered ? <p className="muted">Loading…</p>
            : !filtered.length ? (
              <div className="empty"><CalendarDays size={40} /><h2>No bookings yet</h2><p>Tickets you book will appear here.</p></div>
            ) : (
              <div className="table-wrap">
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>EVENT</th><th>TICKETS</th><th>TOTAL</th><th>BOOKED ON</th><th>STATUS</th><th>ACTION</th>
                    </tr>
                  </thead>
                  <tbody>
                    {filtered.map(item => {
                      const started = new Date(item.scheduled_at) <= new Date();
                      const canCancel = item.status === "confirmed" && !started;
                      return (
                        <tr key={item.id}>
                          <td>
                            <div className="td-name">{item.event_name}</div>
                            <div className="td-sub">{item.venue} · {when(item.scheduled_at)}</div>
                          </td>
                          <td className="td-center">{item.tickets}</td>
                          <td className="td-price">{fmt(item.total_price)}</td>
                          <td className="td-muted">{when(item.created_at)}</td>
                          <td><StatusBadge status={item.status} /></td>
                          <td>
                            <div className="booking-actions">
                            {item.status === "confirmed" && (
                              <Link className="btn-sm view-ticket" to={`/bookings/${item.id}/tickets`}>
                                <Ticket size={16} aria-hidden="true" /> View Ticket
                              </Link>
                            )}
                            {canCancel
                              ? <button className="btn-cancel" onClick={() => open({ action: "Cancel booking", item })}>Cancel booking</button>
                              : item.status === "cancelled"
                                ? <span className="td-muted">No action needed</span>
                                : <button className="btn-disabled" disabled>Event started</button>}
                            </div>
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            )}
        </>
      ) : admin ? (
        <>
          <h1>Manage events</h1>
          <p className="page-sub">Add, update and delete events, and top up seats.</p>
          {message && <div className="success-banner">✓ {message}</div>}
          {error ? <p className="alert">{error}</p>
            : !rows ? <p className="muted">Loading…</p>
            : (
              <div className="table-wrap">
                <table className="data-table">
                  <thead>
                    <tr><th>CODE</th><th>EVENT</th><th>CATEGORY</th><th>DATE AND TIME</th><th>PRICE</th><th>SEATS</th><th></th><th>ACTIONS</th></tr>
                  </thead>
                  <tbody>
                    {rows.map(item => {
                      const sold = item.available_seats === 0;
                      const started = new Date(item.scheduled_at) <= new Date();
                      return (
                        <tr key={item.id}>
                          <td className="td-code">{item.code}</td>
                          <td>
                            <div className="td-name">{item.name}</div>
                            <div className="td-sub">{item.venue}</div>
                          </td>
                          <td><Badge label={item.category} /></td>
                          <td className="td-muted">{when(item.scheduled_at)}</td>
                          <td className="td-price">{fmt(item.ticket_price)}</td>
                          <td className="td-center">
                            {sold
                              ? <span className="seats-badge sold">Sold out</span>
                              : item.available_seats <= 10
                                ? <span className="seats-num low">{item.available_seats}</span>
                                : <span className="seats-num">{item.available_seats}</span>}
                          </td>
                          <td></td>
                          <td>
                            <div className="action-btns">
                              <button className="btn-sm" onClick={() => open({ action: "Edit", item })}>Edit</button>
                              <button className="btn-sm" disabled={started} onClick={() => open({ action: "Add seats", item })}>Add seats</button>
                              <button className="btn-sm danger" onClick={() => open({ action: "Delete", item })}>Delete</button>
                            </div>
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            )}
          <div className="add-event-box">
            <h2>Add event</h2>
            <p className="page-sub">Every event needs a unique code. The server rejects a duplicate, and the form shows why.</p>
            <AddEventInline api={api} onSaved={(msg) => { notify(msg); reload(n => n + 1); }} />
          </div>
        </>
      ) : (
        <>
          <h1>Upcoming events</h1>
          {rows && <p className="page-sub">{rows.length} event{rows.length !== 1 ? "s" : ""} match your search</p>}
          {message && <div className="success-banner">✓ {message}</div>}
          <FiltersPanel apply={v => { notify(""); setQuery(v); reload(n => n + 1); }} activeCount={query ? query.split("&").length : 0} />
          {error ? <p className="alert">{error}</p>
            : !rows ? <p className="muted">Loading…</p>
            : !rows.length ? (
              <div className="empty"><CalendarDays size={40} /><h2>{query ? "No matching events" : "No upcoming events"}</h2><p>{query ? "Try a different search or reset the filters." : "Check back for new dates."}</p></div>
            ) : (
              <div className="cards">
                {rows.map(item => {
                  const started = new Date(item.scheduled_at) <= new Date();
                  const sold = item.available_seats === 0;
                  return (
                    <article key={item.id} style={{ borderTopColor: categoryText(item.category) }}>
                      <div className="card-top">
                        <Badge label={item.category} />
                        <span className="card-price">{fmt(item.ticket_price)} <span className="per-ticket">/ ticket</span></span>
                      </div>
                      <h2 className="card-name">{item.name}</h2>
                      <p className="card-code">{item.code}</p>
                      <p className="card-meta"><CalendarDays size={15} />{when(item.scheduled_at)}</p>
                      <p className="card-meta"><MapPin size={15} />{item.venue}</p>
                      <div className="card-footer">
                        {started ? <span className="seats-badge started">Already started</span>
                          : sold ? <span className="seats-badge sold">Sold out</span>
                          : <SeatsBadge seats={item.available_seats} />}
                        <button
                          className={started || sold ? "btn-disabled" : "btn-primary"}
                          disabled={started || sold}
                          onClick={() => !started && !sold && open({ action: "Book tickets", item })}
                        >
                          {started ? "Started" : sold ? "Sold out" : "Book tickets"}
                        </button>
                      </div>
                    </article>
                  );
                })}
              </div>
            )}
        </>
      )}

      {modal?.action === "Book tickets" && <BookDialog item={modal.item} close={() => open(null)} save={save} />}
      {modal?.action === "Cancel booking" && <CancelDialog item={modal.item} close={() => open(null)} save={save} />}
      {(modal?.action === "Edit" || modal?.action === "Create event") && <EventFormDialog item={modal.item} action={modal.action} close={() => open(null)} save={save} />}
      {modal?.action === "Add seats" && <AddSeatsDialog item={modal.item} close={() => open(null)} save={save} />}
      {modal?.action === "Delete" && <DeleteDialog item={modal.item} close={() => open(null)} save={save} />}
    </main>
  );
}

function AddEventInline({ api, onSaved }) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const formRef = useRef(null);

  async function submit(e) {
    e.preventDefault();
    const body = Object.fromEntries(new FormData(e.currentTarget));
    body.scheduled_at = new Date(body.scheduled_at).toISOString();
    body.available_seats = Number(body.available_seats);
    setBusy(true); setError("");
    try {
      await api("/events", "POST", body);
      onSaved("Event created.");
      formRef.current?.reset();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <form ref={formRef} onSubmit={submit} className="inline-event-form">
      <div className="form-row">
        <label>Event code<input name="code" required maxLength={64} />{error && error.toLowerCase().includes("code") && <span className="field-error">{error}</span>}</label>
        <label>Name<input name="name" required maxLength={200} /></label>
        <label>Venue<input name="venue" required maxLength={200} /></label>
        <label>Category
          <select name="category" required defaultValue="">
            <option value="" disabled>Select…</option>
            {CATEGORIES.map(c => <option key={c}>{c}</option>)}
          </select>
        </label>
      </div>
      <div className="form-row">
        <label>Date and time<input name="scheduled_at" type="datetime-local" required /></label>
        <label>Ticket price (₹)<input name="ticket_price" type="number" required min="0" step="0.01" /></label>
        <label>Seats available<input name="available_seats" type="number" required min="0" /></label>
      </div>
      {error && !error.toLowerCase().includes("code") && <p className="dialog-error">{error}</p>}
      <div className="form-actions">
        <button type="reset" className="btn-outline" disabled={busy}>Clear form</button>
        <button type="submit" className="btn-primary" disabled={busy}>{busy ? "Saving…" : "Save event"}</button>
      </div>
    </form>
  );
}
