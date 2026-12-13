import React from "react";
import { test, expect, vi, afterEach } from "vitest";
import { screen, render, cleanup, fireEvent } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import App from "./App";

afterEach(() => {
  cleanup();
  sessionStorage.clear();
  vi.unstubAllGlobals();
});
HTMLDialogElement.prototype.showModal = function () {
  this.setAttribute("open", "");
};
function start(role) {
  sessionStorage.setItem(
    "seatline_session",
    JSON.stringify({ role, token: "mock" }),
  );
  const booking = {
    id: "b",
    event_name: "Recital",
    scheduled_at: "2099-01-01T10:00:00Z",
    created_at: "2026-01-01T12:00:00Z",
    status: "confirmed",
    tickets: 2,
    venue: "Hall",
    unit_price: "10.25",
    total_price: "20.50",
  };
  const ticket = {
    number: "abc",
    holder: "demo@example.com",
    status: "confirmed",
    event_name: "Recital",
  };
  vi.stubGlobal(
    "fetch",
    vi.fn(async (url) =>
      Response.json(
        {
          "/api/bookings/me": [booking],
          "/api/bookings/b/tickets": [
            { ...ticket, ordinal: 1 },
            { ...ticket, ordinal: 2, number: "xyz" },
          ],
          "/api/tickets/events": [{ id: "e", name: "Recital", code: "R" }],
          "/api/tickets/lookup": ticket,
          "/api/tickets/verify": { ...ticket, status: "used" },
        }[url],
      ),
    ),
  );
  render(
    <MemoryRouter initialEntries={["/bookings"]}>
      <App />
    </MemoryRouter>,
  );
}
test("owner opens separate printable tickets", async () => {
  start("user");
  const link = await screen.findByRole("link", { name: "View Ticket" });
  expect(link.getAttribute("href")).toBe("/bookings/b/tickets");
  expect(link.querySelector('svg[aria-hidden="true"]')).toBeTruthy();
  fireEvent.click(link);
  await screen.findByText("abc");
  await screen.findByText("xyz");
  screen.getByText("Ticket 1 of 2");
  screen.getByText("Ticket 2 of 2");
  expect(screen.queryByText("Verify tickets")).toBeNull();
});
test("staff preview then admit once", async () => {
  start("admin");
  fireEvent.click(await screen.findByText("Verify tickets"));
  await screen.findByRole("option", { name: /Recital/ });
  fireEvent.change(screen.getByLabelText("Event"), { target: { value: "e" } });
  fireEvent.change(screen.getByLabelText("Ticket number"), {
    target: { value: "abc" },
  });
  fireEvent.click(screen.getByText("Check ticket"));
  fireEvent.click(await screen.findByText("Mark as used"));
  await screen.findByText("Entry recorded");
  expect(screen.queryByText("Mark as used")).toBeNull();
});
