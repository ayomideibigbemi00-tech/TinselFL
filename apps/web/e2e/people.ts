import { expect, type Page, type APIRequestContext } from "@playwright/test";

// Seeded by tools/e2e/serve_api.py.
export const SCHOOL = "demo_school";
export const SCHOOL_NAME = "Tinsel Demo Secondary School";
export const SCHOOL_ADMIN = "Head Teacher";
export const TEACHER = "Mrs Bello";
const API = "http://127.0.0.1:8765";

/** Sign in on the developer sign-in card (the local stand-in for Clerk). */
export async function signIn(page: Page, name: string) {
  await page.goto("/sign-in");
  await page.getByLabel("Your name").fill(name);
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page.getByRole("button", { name: "Sign out" })).toBeVisible();
}

/** Call the API directly as someone (set-up steps a test is not about). */
export async function apiAs<T>(
  request: APIRequestContext,
  name: string,
  method: "GET" | "POST",
  path: string,
  body?: unknown,
): Promise<T> {
  const response = await request.fetch(API + path, {
    method,
    headers: { "X-Tinsel-Dev-User": name, "X-Tinsel-Institution": SCHOOL },
    data: body,
  });
  expect(response.ok(), `${method} ${path}: ${await response.text()}`).toBe(true);
  return (await response.json()) as T;
}
