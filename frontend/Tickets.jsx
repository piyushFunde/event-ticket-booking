import React, { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { Printer, Ticket } from "lucide-react";
import "./tickets.css";

export function TicketPage({ api }) {
  const { id } = useParams();
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  useEffect(() => {
    let active = true;
    setData(null);
    setError("");
    Promise.all([api("/bookings/me"), api("/bookings/" + id + "/tickets")])
      .then(([rows, tickets]) => {
        const booking = rows.find((row) => row.id === id);
        if (!booking) throw Error("Booking unavailable");
        if (active) setData({ booking, tickets });
      })
      .catch((err) => {
        if (active) setError(err.message);
      });
    return () => {
      active = false;
    };
  }, [api, id]);
  if (error)
    return (
      <p role="alert" className="alert">
        {error}
      </p>
    );
  if (!data) return <p role="status">Loading tickets…</p>;
  const { booking, tickets } = data;
  return (
    <main className="ticket-page">
      <div className="pass-actions">
        <Link to="/bookings">← My bookings</Link>
        <button className="btn-primary" onClick={() => window.print()}>
          <Printer size={18} />
          Print tickets
        </button>
      </div>
      {tickets.map((ticket) => (
        <section className="pass" key={ticket.ordinal}>
          <div className="pass-top">
            <div>
              <Ticket /> Seatline
            </div>
            <span>{ticket.status}</span>
          </div>
          <div className="pass-body">
            <h1>{booking.event_name}</h1>
            <p>
              {booking.venue} ·{" "}
              {new Date(booking.scheduled_at).toLocaleString(undefined, {
                dateStyle: "medium",
                timeStyle: "short",
              })}
            </p>
            <dl>
              <dt>Ticket holder</dt>
              <dd>{ticket.holder}</dd>
              <dt>Ticket price</dt>
              <dd>₹{booking.unit_price}</dd>
              <dt>Booking reference</dt>
              <dd>{booking.id}</dd>
            </dl>
          </div>
          <div className="stub">
            <p>
              Ticket {ticket.ordinal} of {tickets.length}
            </p>
            {ticket.status === "confirmed" && booking.status === "confirmed" ? (
              <>
                <span>Ticket number</span>
                <code>{ticket.number}</code>
              </>
            ) : (
              <strong>
                {ticket.status === "used" ? "Already admitted" : "Cancelled"}
              </strong>
            )}
          </div>
        </section>
      ))}
    </main>
  );
}

export function Verification({ api }) {
  const [events, setEvents] = useState([]);
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    api("/tickets/events")
      .then(setEvents)
      .catch((err) => setError(err.message));
  }, [api]);
  async function submit(e) {
    e.preventDefault();
    const form = e.currentTarget;
    const admit = e.nativeEvent.submitter?.value === "admit";
    const body = Object.fromEntries(new FormData(form));
    body.number = body.number.trim();
    setBusy(true);
    setError("");
    setResult(null);
    try {
      const data = await api(
        admit ? "/tickets/verify" : "/tickets/lookup",
        "POST",
        body,
      );
      setResult({ ...data, admitted: admit });
      if (admit) form.elements.number.value = "";
    } catch (err) {
      setError(
        err.status === 422 ? "Enter a valid ticket number." : err.message,
      );
    } finally {
      setBusy(false);
    }
  }
  return (
    <main className="ticket-page">
      <form
        className="gate"
        onSubmit={submit}
        onChange={() => {
          setResult(null);
          setError("");
        }}
      >
        <h1>Verify tickets</h1>
        <fieldset disabled={busy}>
          <label>
            Event
            <select name="event_id" required>
              <option value="">Select event</option>
              {events.map((event) => (
                <option key={event.id} value={event.id}>
                  {event.name} · {event.code}
                </option>
              ))}
            </select>
          </label>
          <label>
            Ticket number
            <input
              name="number"
              required
              autoComplete="off"
              spellCheck="false"
            />
          </label>
          <button className="btn-outline" type="submit">
            {busy ? "Checking…" : "Check ticket"}
          </button>
          {error && (
            <p role="alert" className="alert">
              {error}
            </p>
          )}
          {result && (
            <div role="status">
              <strong>{result.event_name}</strong>
              <p>
                {result.admitted
                  ? "Entry recorded"
                  : result.matches === false
                    ? "Wrong event · " + result.status
                    : result.status}
              </p>
              {result.matches !== false && result.status === "confirmed" && (
                <button className="btn-primary" type="submit" value="admit">
                  Mark as used
                </button>
              )}
            </div>
          )}
        </fieldset>
      </form>
    </main>
  );
}
