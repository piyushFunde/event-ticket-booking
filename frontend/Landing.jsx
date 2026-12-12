import React from "react";
import { Link } from "react-router-dom";
import {
  Ticket,
  ArrowRight,
  Music,
  Mic2,
  Trophy,
  Drama,
  Sparkles,
  Wrench,
  CalendarDays,
  MapPin,
  ShieldCheck,
  Zap,
  RotateCcw,
} from "lucide-react";

const CATEGORIES = [
  { name: "Concert", icon: Music, bg: "#ede9ff", fg: "#5636c5" },
  { name: "Conference", icon: Mic2, bg: "#e0f0ff", fg: "#1a6fa8" },
  { name: "Sports", icon: Trophy, bg: "#e6f9f0", fg: "#1a7a52" },
  { name: "Theatre", icon: Drama, bg: "#ffe9f0", fg: "#a8265a" },
  { name: "Festival", icon: Sparkles, bg: "#fff3e0", fg: "#a85a00" },
  { name: "Workshop", icon: Wrench, bg: "#f0f4ff", fg: "#2a4ab5" },
];

const SHOWCASE_EVENTS = [
  {
    code: "CON-2026-JAZZ",
    name: "Midnight Blue Jazz Sessions",
    category: "Concert",
    color: "#5636c5",
    bg: "#ede9ff",
    date: "Sat, 18 Apr · 7:30 PM",
    venue: "Royal Opera House, Mumbai",
    price: "₹1,499",
  },
  {
    code: "TECH-SUMMIT-26",
    name: "Cloud & Systems Engineering Summit",
    category: "Conference",
    color: "#1a6fa8",
    bg: "#e0f0ff",
    date: "Thu, 23 Apr · 9:30 AM",
    venue: "BIC Auditorium, Bengaluru",
    price: "₹2,200",
  },
  {
    code: "DERBY-NIGHT-04",
    name: "Floodlight City Derby Final",
    category: "Sports",
    color: "#1a7a52",
    bg: "#e6f9f0",
    date: "Sun, 26 Apr · 8:00 PM",
    venue: "Kanteerava Stadium, Bengaluru",
    price: "₹950",
  },
];

const HIGHLIGHTS = [
  {
    icon: Zap,
    title: "Live seat inventory",
    desc: "Every booking reserves seats atomically so you never pay for a sold-out row.",
  },
  {
    icon: ShieldCheck,
    title: "Locked booking price",
    desc: "Your confirmation snapshots the exact ticket price, venue, and schedule.",
  },
  {
    icon: RotateCcw,
    title: "Cancel before start",
    desc: "Plans changed? Cancel eligible bookings in one click before the event begins.",
  },
];

export default function Landing() {
  return (
    <div className="landing">
      <header className="landing-header">
        <strong className="brand">
          <Ticket size={30} />
          Seatline
        </strong>
        <div className="landing-nav-actions">
          <Link to="/login" className="btn-outline">
            Sign in
          </Link>
          <Link to="/login?mode=register" className="btn-primary">
            Create account
            <ArrowRight size={16} />
          </Link>
        </div>
      </header>

      <section className="landing-hero">
        <div className="landing-hero-inner">
          <span className="landing-pill">Live events · Real-time seats</span>
          <h1>
            Be there.
            <br />
            <em>Feel it live.</em>
          </h1>
          <p>
            Discover upcoming concerts, conferences, sports, and theatre across
            your city. Reserve seats in seconds and manage every booking in one
            place.
          </p>
          <div className="landing-hero-cta">
            <Link to="/login?mode=register" className="btn-primary landing-cta-lg">
              Get started
              <ArrowRight size={18} />
            </Link>
            <Link to="/login" className="landing-ghost-btn">
              Sign in to browse live events
            </Link>
          </div>
        </div>
      </section>

      <main className="landing-main">
        <section className="landing-section">
          <div className="landing-section-head">
            <h2>Browse by category</h2>
            <p>Sign in to filter upcoming events by category, venue, date, or price.</p>
          </div>
          <div className="landing-cats">
            {CATEGORIES.map((cat) => {
              const Icon = cat.icon;
              return (
                <Link
                  key={cat.name}
                  to="/login"
                  className="landing-cat-card"
                >
                  <span
                    className="landing-cat-icon"
                    style={{ background: cat.bg, color: cat.fg }}
                  >
                    <Icon size={20} />
                  </span>
                  <span>{cat.name}</span>
                </Link>
              );
            })}
          </div>
        </section>

        <section className="landing-section">
          <div className="landing-section-head">
            <div>
              <h2>Featured experiences</h2>
              <p>Showcase preview — sign in to view live availability and book.</p>
            </div>
            <Link to="/login" className="landing-link">
              View all upcoming events <ArrowRight size={15} />
            </Link>
          </div>
          <div className="cards">
            {SHOWCASE_EVENTS.map((ev) => (
              <article key={ev.code} style={{ borderTopColor: ev.color }}>
                <div className="card-top">
                  <span
                    style={{
                      background: ev.bg,
                      color: ev.color,
                      padding: "3px 10px",
                      borderRadius: 20,
                      fontSize: 12,
                      fontWeight: 700,
                    }}
                  >
                    {ev.category}
                  </span>
                  <span className="card-price">
                    {ev.price} <span className="per-ticket">/ ticket</span>
                  </span>
                </div>
                <h3 className="card-name">{ev.name}</h3>
                <p className="card-code">{ev.code}</p>
                <p className="card-meta">
                  <CalendarDays size={15} />
                  {ev.date}
                </p>
                <p className="card-meta">
                  <MapPin size={15} />
                  {ev.venue}
                </p>
                <div className="card-footer">
                  <span className="seats-badge ok">Preview</span>
                  <Link to="/login" className="btn-primary">
                    Sign in to book
                  </Link>
                </div>
              </article>
            ))}
          </div>
        </section>

        <section className="landing-section landing-highlights">
          {HIGHLIGHTS.map((item) => {
            const Icon = item.icon;
            return (
              <div key={item.title} className="landing-highlight-card">
                <div className="landing-highlight-icon">
                  <Icon size={22} />
                </div>
                <h3>{item.title}</h3>
                <p>{item.desc}</p>
              </div>
            );
          })}
        </section>
      </main>

      <footer className="landing-footer">
        <span>Seatline · Event Ticket Booking System</span>
        <Link to="/login">Sign in</Link>
      </footer>
    </div>
  );
}
