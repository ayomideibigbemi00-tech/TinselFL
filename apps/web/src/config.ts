export type AuthMode = "clerk" | "development";

export const clerkPublishableKey: string =
  import.meta.env.VITE_CLERK_PUBLISHABLE_KEY ?? "";

/** Clerk when a publishable key is set, unless development is asked for. */
export const authMode: AuthMode =
  import.meta.env.VITE_AUTH_MODE === "development" || !clerkPublishableKey
    ? "development"
    : "clerk";
