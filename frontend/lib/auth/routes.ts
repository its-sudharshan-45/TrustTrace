export const AUTH_ROUTES = ["/login", "/signup"] as const;

export const PROTECTED_ROUTES = [
  "/dashboard",
  "/upload",
  "/documents",
  "/verification-results",
  "/history",
  "/settings",
] as const;

export const DEFAULT_AUTH_REDIRECT = "/dashboard";
export const DEFAULT_LOGOUT_REDIRECT = "/login";

export function isProtectedRoute(pathname: string): boolean {
  return PROTECTED_ROUTES.some(
    (route) => pathname === route || pathname.startsWith(`${route}/`)
  );
}

export function isAuthRoute(pathname: string): boolean {
  return AUTH_ROUTES.some(
    (route) => pathname === route || pathname.startsWith(`${route}/`)
  );
}
