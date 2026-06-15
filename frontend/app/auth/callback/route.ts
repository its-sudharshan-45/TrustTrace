import { NextResponse } from "next/server";
import { createClient } from "@/lib/supabase/server";
import { getDisplayName, getAvatarUrl } from "@/lib/auth/profile";
import { DEFAULT_AUTH_REDIRECT } from "@/lib/auth/routes";

export async function GET(request: Request) {
  const { searchParams, origin } = new URL(request.url);
  const code = searchParams.get("code");
  const next = searchParams.get("next") ?? DEFAULT_AUTH_REDIRECT;
  const oauthError = searchParams.get("error");
  const errorDescription = searchParams.get("error_description");

  if (oauthError) {
    const message = errorDescription || oauthError;
    return NextResponse.redirect(
      `${origin}/login?error=${encodeURIComponent(message)}`
    );
  }

  if (!code) {
    return NextResponse.redirect(
      `${origin}/login?error=${encodeURIComponent("Missing authentication code. Please try again.")}`
    );
  }

  const supabase = await createClient();
  const { data, error } = await supabase.auth.exchangeCodeForSession(code);

  if (error || !data.user) {
    return NextResponse.redirect(
      `${origin}/login?error=${encodeURIComponent(error?.message || "Authentication failed. Please try again.")}`
    );
  }

  const user = data.user;
  await supabase.from("users").upsert(
    {
      id: user.id,
      name: getDisplayName(user),
      email: user.email ?? "",
      avatar_url: getAvatarUrl(user),
    },
    { onConflict: "id" }
  );

  const safeNext = next.startsWith("/") ? next : DEFAULT_AUTH_REDIRECT;
  return NextResponse.redirect(`${origin}${safeNext}`);
}
