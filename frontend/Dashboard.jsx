import React, { useState, useEffect, useRef } from "react";
import { CalendarDays, MapPin, Search, X, Plus } from "lucide-react";

const money = (value) =>
  Number(value).toLocaleString("en-IN", { style: "currency", currency: "INR" });
const when = (value) =>
  new Date(value).toLocaleString(undefined, {
    dateStyle: "medium",
    timeStyle: "short",
  });
const local = (value) => {
  const date = new Date(value);
  return new Date(date.getTime() - date.getTimezoneOffset() * 60000)
    .toISOString()
    .slice(0, 19);
};

function Filters({ apply }) {
  function submit(e) {
    e.preventDefault();
    const params = new URLSearchParams();
    for (const [name, value] of new FormData(e.currentTarget)) {
      if (value.trim())
        params.set(
          name,
          name.startsWith("date_")
            ? new Date(value).toISOString()
            : value.trim(),
        );
    }
    apply(params.toString());
  }
  return (
    <form className="filters" onSubmit={submit} onReset={() => apply("")}>
      {[
        "Event name",
        "Venue",
        "Category",
        "From",
        "Until",
        "Min price",
        "Max price",
      ].map((label, i) => (
        <label key={label}>
          {label}
          <input
            name={
              [
                "name",
                "venue",
                "category",
                "date_from",
                "date_to",
                "min_price",
                "max_price",
              ][i]
            }
            type={i < 3 ? "text" : i < 5 ? "datetime-local" : "number"}
            min={i >= 5 ? 0 : undefined}
            step={i >= 5 ? "0.01" : undefined}
            placeholder={i < 3 ? "Any" : "₹"}
          />
        </label>
      ))}
      <button className="primary">
        <Search size={17} />
        Search
      </button>
      <button type="reset">Reset filters</button>
    </form>
  );
}

function Action({ action, item, close, save }) {
  const dialog = useRef(null);
  const [quantity, setQuantity] = useState("1"),
    [busy, setBusy] = useState(false),
    [error, setError] = useState("");
  useEffect(() => {
    dialog.current.showModal?.();
  }, []);
  const edit = action === "Edit",
    book = action === "Book tickets",
    cancel = action === "Cancel booking";
  async function submit(e) {
    e.preventDefault();
    const body = Object.fromEntries(new FormData(e.currentTarget));
    if (body.scheduled_at) {
      body.scheduled_at =
        edit && body.scheduled_at === local(item.scheduled_at)
          ? item.scheduled_at
          : new Date(body.scheduled_at).toISOString();
      body.available_seats = edit
        ? item.available_seats
        : Number(body.available_seats);
    }
    if (body.tickets) body.tickets = Number(body.tickets);
    if (body.seats) body.seats = Number(body.seats);
    setBusy(true);
    try {
      await save(body);
    } catch (err) {
      setError(err.message);
      setBusy(false);
    }
  }
  return (
    <dialog
      ref={dialog}
      aria-label={action}
      onCancel={(e) => {
        e.preventDefault();
        if (!busy) close();
      }}
    >
      <form onSubmit={submit}>
        <div className="flex justify-between">
          <h2>{action}</h2>
          <button
            type="button"
            aria-label="Close"
            disabled={busy}
            onClick={close}
          >
            <X />
          </button>
        </div>
        <p>{item.event_name || item.name}</p>
        {book && (
          <>
            <label>
              Tickets
              <input
                name="tickets"
                type="number"
                min="1"
                max={item.available_seats}
                required
                value={quantity}
                onChange={(e) => setQuantity(e.target.value)}
              />
            </label>
            <p>
              Total ·{" "}
              {money(
                (Math.round(Number(item.ticket_price) * 100) *
                  Number(quantity)) /
                  100,
              )}
            </p>
          </>
        )}
        {action === "Add seats" && (
          <label>
            Seats
            <input
              required
              name="seats"
              type="number"
              min="1"
              max="2147483647"
            />
          </label>
        )}
        {cancel && (
          <p>Release {item.tickets} ticket(s)? This cannot be undone.</p>
        )}
        {action === "Delete" && <p>Delete this event permanently?</p>}
        {(edit || action === "Create event") && (
          <>
            {Object.entries({
              code: 64,
              name: 200,
              venue: 200,
              category: 100,
            }).map(([key, max]) => (
              <label key={key}>
                {key[0].toUpperCase() + key.slice(1)}
                <input
                  name={key}
                  required
                  pattern={".*\\S.*"}
                  maxLength={max}
                  defaultValue={item[key]}
                />
              </label>
            ))}
            <label>
              Start time (local)
              <input
                name="scheduled_at"
                type="datetime-local"
                step="1"
                required
                defaultValue={edit ? local(item.scheduled_at) : ""}
              />
            </label>
            <label>
              Ticket price (₹)
              <input
                name="ticket_price"
                type="number"
                required
                min="0"
                max="9999999999.99"
                step=".01"
                defaultValue={item.ticket_price}
              />
            </label>
            {!edit && (
              <label>
                Available seats
                <input
                  name="available_seats"
                  type="number"
                  min="0"
                  max="2147483647"
                  required
                />
              </label>
            )}
          </>
        )}
        {error && <p role="alert">{error}</p>}
        <button className="primary w-full mt-5" disabled={busy}>
          {busy
            ? "Saving…"
            : book
              ? "Confirm booking"
              : cancel
                ? "Confirm cancellation"
                : action === "Delete"
                  ? "Confirm delete"
                  : "Save"}
        </button>
      </form>
    </dialog>
  );
}
export default function Dashboard({ page, api }) {
  const admin = page === "Admin",
    mine = page === "My bookings";
  const [rows, setRows] = useState(null),
    [query, setQuery] = useState(""),
    [modal, open] = useState(null),
    [message, notify] = useState(""),
    [revision, reload] = useState(0);
  const [error, setError] = useState("");
  useEffect(() => {
    let active = true;
    setError("");
    setRows(null);
    api(mine ? "/bookings/me" : query ? "/events/search?" + query : "/events")
      .then((data) => {
        if (active) setRows(data);
      })
      .catch((err) => {
        if (active) setError(err.message);
      });
    return () => {
      active = false;
    };
  }, [query, revision]);
  async function save(body) {
    const { item, action } = modal;
    const path = "/events/" + item.id;
    const [url, method, success] = {
      "Book tickets": [path + "/book", "POST", "Booking confirmed"],
      "Cancel booking": [
        "/bookings/" + item.id + "/cancel",
        "POST",
        "Booking cancelled",
      ],
      "Add seats": [path + "/add-seats", "POST", "Seats added"],
      "Create event": ["/events", "POST", "Event created"],
      Edit: [path, "PUT", "Event updated"],
      Delete: [path, "DELETE", "Event deleted"],
    }[action];
    try {
      await api(url, method, Object.keys(body).length ? body : undefined);
      notify(success);
      open(null);
    } finally {
      reload((n) => n + 1);
    }
  }
  return (
    <main className="dashboard">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h1>{mine ? page : admin ? "Manage events" : "Upcoming events"}</h1>
        {admin && (
          <button
            className="primary"
            onClick={() => open({ action: "Create event", item: {} })}
          >
            <Plus />
            Create event
          </button>
        )}
      </div>
      {!mine && (
        <Filters
          apply={(value) => {
            notify("");
            setQuery(value);
            reload((n) => n + 1);
          }}
        />
      )}
      {message && <p role="status">{message}</p>}
      {error ? (
        <p role="alert">
          {error}
          <button onClick={() => reload((n) => n + 1)}>Retry</button>
        </p>
      ) : !rows ? (
        <p role="status">Loading…</p>
      ) : !rows.length ? (
        <div className="empty">
          <CalendarDays size={40} />
          <h2>
            {mine
              ? "No bookings yet"
              : query
                ? "No matching events"
                : "No upcoming events"}
          </h2>
          <p>
            {mine
              ? "Tickets you book will appear here."
              : query
                ? "Try a different search or reset the filters."
                : "Check back for new dates."}
          </p>
        </div>
      ) : (
        <section className="cards">
          {rows.map((item) => {
            const started = new Date(item.scheduled_at) <= new Date();
            const sold = item.available_seats === 0;
            const button = (action, disabled = false) => (
              <button
                key={action}
                disabled={disabled}
                onClick={() => open({ action, item })}
              >
                {action}
              </button>
            );
            return (
              <article key={item.id}>
                <div className="flex justify-between gap-2">
                  <small>{item.status || item.category}</small>
                  <strong>
                    {money(item.total_price ?? item.ticket_price)}
                  </strong>
                </div>
                <h2>{item.event_name || item.name}</h2>
                <p>
                  <CalendarDays />
                  {when(item.scheduled_at)}
                </p>
                <p>
                  <MapPin />
                  {item.venue}
                </p>
                <footer>
                  {mine ? (
                    <>
                      <span>
                        {item.tickets} × {money(item.unit_price)}
                      </span>
                      {item.status === "confirmed" &&
                        !started &&
                        button("Cancel booking")}
                    </>
                  ) : (
                    <>
                      <span>{item.available_seats} seats left</span>
                      {admin
                        ? ["Edit", "Add seats", "Delete"].map((action) =>
                            button(action),
                          )
                        : button(
                            started
                              ? "Started"
                              : sold
                                ? "Sold out"
                                : "Book tickets",
                            started || sold,
                          )}
                    </>
                  )}
                </footer>
              </article>
            );
          })}
        </section>
      )}
      {modal && <Action {...modal} close={() => open(null)} save={save} />}
    </main>
  );
}
