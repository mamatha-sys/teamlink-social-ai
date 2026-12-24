// All interface text lives here, so a Telugu interface can be added later (Section 6.5).
export const m = {
  appName: "Teamlink Social AI",
  login: {
    title: "Sign in",
    email: "Email",
    password: "Password",
    submit: "Sign in",
    submitting: "Signing in…",
  },
  nav: { home: "Home", settings: "Change password", logout: "Sign out" },
  mockBanner:
    "MOCK MODE: these connections are not real yet, so no post is published and no AI cost is charged:",
  home: {
    title: "System status",
    intro: "Milestone 0 is the foundation. The brand kit and campaign wizard arrive in Milestone 1.",
    services: "Services",
    connections: "Connections",
    working: "Working",
    failing: "Not working",
    mock: "MOCK",
    live: "Live",
    refresh: "Check again",
    checking: "Checking…",
  },
  checks: {
    database: "Database",
    redis: "Redis",
    workflows: "Workflow engine and worker",
  } as Record<string, string>,
  integrations: {
    llm: "Writing AI",
    review_llm: "Reviewing AI",
    image: "Image AI",
    tts: "Telugu and English voice",
    stock: "Stock video",
    youtube: "YouTube",
    instagram: "Instagram",
    facebook: "Facebook",
  } as Record<string, string>,
  password: {
    title: "Change password",
    current: "Current password",
    next: "New password (at least 12 characters)",
    repeat: "New password again",
    submit: "Change password",
    done: "Password changed. Other devices have been signed out.",
    mismatch: "The two new passwords are not the same.",
  },
  errors: {
    invalid_credentials: "The email or password is wrong.",
    too_many_attempts: "Too many attempts. Wait 15 minutes and try again.",
    wrong_current_password: "The current password is wrong.",
    unavailable: "The server is not responding. Check that Docker is running, then try again.",
    unknown: "Something went wrong. Try again.",
  } as Record<string, string>,
};

export function errorText(code: string): string {
  return m.errors[code] ?? m.errors.unknown;
}
