import React from "react";
import { afterEach, expect, test, vi } from "vitest";
import {
  cleanup,
  render,
  screen,
  fireEvent,
  waitFor,
} from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import App from "./App";

afterEach(() => {
  cleanup();
  sessionStorage.clear();
  vi.unstubAllGlobals();
});
const event = {
  id: "a",
  name: "Jazz",
  venue: "Hall",
  category: "Music",
  code: "J",
  scheduled_at: "2099-05-01T12:00:00Z",
  ticket_price: "10.25",
  available_seats: 2,
};
const click = async (text) =>
  fireEvent.click(await screen.findByRole("button", { name: text }));
const fill = (name, value) =>
  fireEvent.change(screen.getByLabelText(name), { target: { value } });
function start(role = "user", failure = false) {
  const mock = vi.fn(async (url, opts) => {
    let data = [event, { ...event, id: "b", name: "Rock", available_seats: 0 }];
    let status = 200;
    if (url.endsWith("/login")) {
      data = { access_token: "sample" };
      if (failure) {
        status = 401;
        data = { detail: "Invalid credentials" };
      }
    } else if (url.endsWith("/book")) {
      status = failure ? 409 : 201;
      data = failure ? { detail: "Insufficient seats" } : {};
    } else if (url.endsWith("/me"))
      data = [
        {
          ...event,
          event_name: "Jazz",
          status: "confirmed",
          tickets: 1,
          unit_price: "10.25",
          total_price: "10.25",
          created_at: "2026-01-01T12:00:00Z",
        },
      ];
    else if (opts.method !== "GET") data = {};
    return new Response(JSON.stringify(data), {
      status,
      headers: { "X-Account-Role": role },
    });
  });
  vi.stubGlobal("fetch", mock);
  render(
    <MemoryRouter initialEntries={["/login"]}>
      <App />
    </MemoryRouter>,
  );
  return mock;
}
async function login() {
  fill("Email", "fan@example.com");
  fill("Password", "a long example passphrase");
  await click("Sign in");
}
test("protected navigation and login error", async () => {
  start("user", true);
  await login();
  await screen.findByText("Invalid credentials");
});
test("register then sign in", async () => {
  const mock = start();
  await click("Create account");
  fill("Email", "fan@example.com");
  fill("Password", "a long example passphrase");
  await click("Register");
  await waitFor(() => expect(mock.mock.calls[0][0]).toBe("/api/auth/register"));
});
test("search, quantity, sold out and purchase", async () => {
  const mock = start();
  await login();
  await screen.findByText("Jazz");
  expect(screen.queryByText("Manage events")).toBeNull();
  expect(screen.getByRole("button", { name: "Sold out" }).disabled).toBe(true);
  fill("Search by name", "Jazz");
  await click("Filters");
  fill("Venue", "Hall");
  await click("Search");
  await waitFor(() => {
    const url = mock.mock.calls.at(-1)[0];
    expect(url).toContain("search?");
    expect(url).toContain("name=Jazz");
    expect(url).toContain("venue=Hall");
  });
  await click("Book tickets");
  const plus = document.querySelectorAll("dialog .qty-btn")[1];
  fireEvent.click(plus);
  expect(plus.disabled).toBe(true);
  await click("Confirm booking");
  await screen.findByText(/Booking confirmed for Jazz/);
});
test("inventory conflict", async () => {
  const mock = start();
  await login();
  await screen.findByText("Jazz");
  mock.mockResolvedValueOnce(
    new Response(JSON.stringify({ detail: "Insufficient seats" }), {
      status: 409,
    }),
  );
  await click("Book tickets");
  await click("Confirm booking");
  await screen.findByText("Insufficient seats");
});
test("cancel own booking", async () => {
  start();
  await login();
  await screen.findByText("Jazz");
  fireEvent.click(screen.getByRole("link", { name: "My bookings" }));
  await click("Cancel booking");
  await click("Yes, cancel booking");
  await screen.findByText(/Booking cancelled/);
});
test("administrator adds seats", async () => {
  const mock = start("admin");
  await login();
  await screen.findByText("Jazz");
  fireEvent.click(screen.getByRole("link", { name: "Manage events" }));
  await screen.findByRole("heading", { name: "Manage events" });
  const rowAddButtons = await screen.findAllByRole("button", { name: "Add seats" });
  fireEvent.click(rowAddButtons[0]);
  fill("Number of seats to add", "4");
  const addButtons = screen.getAllByRole("button", { name: "Add seats" });
  fireEvent.click(addButtons.at(-1));
  await waitFor(() =>
    expect(
      mock.mock.calls.some(
        ([url, opts]) =>
          url.endsWith("/add-seats") && opts.body === '{"seats":4}',
      ),
    ).toBe(true),
  );
});
test("session persists across page refresh and clears on sign out", async () => {
  sessionStorage.setItem(
    "seatline_session",
    JSON.stringify({ token: "sample", role: "user", email: "fan@example.com" }),
  );
  vi.stubGlobal(
    "fetch",
    vi.fn(async () => new Response(JSON.stringify([event]), { status: 200 })),
  );
  render(
    <MemoryRouter initialEntries={["/"]}>
      <App />
    </MemoryRouter>,
  );
  await screen.findByText("Jazz");
  await click("Sign out");
  await screen.findByText("Featured experiences");
  expect(sessionStorage.getItem("seatline_session")).toBeNull();
});
test("landing page navigates to sign in and create account", async () => {
  render(
    <MemoryRouter initialEntries={["/"]}>
      <App />
    </MemoryRouter>,
  );
  await screen.findByText("Featured experiences");
  fireEvent.click(screen.getByRole("link", { name: /Create account/i }));
  await screen.findByText("Create your account");
});

// jsdom has no native modal implementation.
HTMLDialogElement.prototype.showModal = function () {
  this.setAttribute("open", "");
};
