import { act, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it } from "vitest";

import { ThemeToggle } from "../components/ThemeToggle";
import { THEME_KEY, ThemeProvider } from "./theme";

/** A stand-in for the device's light/dark setting, which jsdom doesn't have. */
function fakeDevice(dark: boolean) {
  const listeners = new Set<() => void>();
  const query = {
    matches: dark,
    media: "(prefers-color-scheme: dark)",
    addEventListener: (_: string, listener: () => void) => listeners.add(listener),
    removeEventListener: (_: string, listener: () => void) => listeners.delete(listener),
  };
  window.matchMedia = (() => query) as unknown as typeof window.matchMedia;
  return {
    set(next: boolean) {
      query.matches = next;
      listeners.forEach((listener) => listener());
    },
  };
}

function renderToggle() {
  return render(
    <ThemeProvider>
      <ThemeToggle />
    </ThemeProvider>,
  );
}

const theme = () => document.documentElement.dataset.theme;

afterEach(() => {
  // @ts-expect-error jsdom has no matchMedia of its own.
  delete window.matchMedia;
  delete document.documentElement.dataset.theme;
});

describe("theme", () => {
  it("follows the device until the learner chooses", () => {
    const device = fakeDevice(true);
    renderToggle();
    expect(theme()).toBe("dark");
    expect(screen.getByRole("button", { name: "Switch to light mode" })).toBeInTheDocument();

    act(() => device.set(false));
    expect(theme()).toBe("light");
    expect(localStorage.getItem(THEME_KEY)).toBeNull();
  });

  it("saves the learner's choice and keeps it when the device changes", async () => {
    const device = fakeDevice(false);
    renderToggle();

    await userEvent.click(screen.getByRole("button", { name: "Switch to dark mode" }));
    expect(theme()).toBe("dark");
    expect(localStorage.getItem(THEME_KEY)).toBe("dark");

    act(() => device.set(false));
    expect(theme()).toBe("dark");
  });

  it("follows the device again once switched back to the device's setting", async () => {
    fakeDevice(false);
    renderToggle();
    const toggle = screen.getByRole("button");

    await userEvent.click(toggle);
    await userEvent.click(toggle);
    expect(theme()).toBe("light");
    expect(localStorage.getItem(THEME_KEY)).toBeNull();
  });

  it("uses a saved choice over the device", () => {
    fakeDevice(true);
    localStorage.setItem(THEME_KEY, "light");
    renderToggle();
    expect(theme()).toBe("light");
  });

  it("is light when the browser can't say", () => {
    renderToggle();
    expect(theme()).toBe("light");
  });

  it("colours the phone's browser bar to match", async () => {
    const meta = document.createElement("meta");
    meta.name = "theme-color";
    meta.content = "#0B1F4D";
    document.head.append(meta);
    fakeDevice(false);
    renderToggle();

    await userEvent.click(screen.getByRole("button"));
    expect(meta.content).toBe("#0A1228");
    meta.remove();
  });
});
