import type { AuthError, Session, User } from "@supabase/supabase-js";
import { createClient } from "@/lib/supabase/client";
import {
  getAvatarUrl,
  getDisplayName,
  mapDbProfile,
  type UserProfile,
} from "@/lib/auth/profile";
import { DEFAULT_AUTH_REDIRECT } from "@/lib/auth/routes";

export type AuthResult = { error: AuthError | null };

function getRedirectOrigin(): string {
  if (typeof window === "undefined") {
    return process.env.NEXT_PUBLIC_SITE_URL || "http://localhost:3000";
  }
  return window.location.origin;
}

export async function signInWithPassword(
  email: string,
  password: string
): Promise<AuthResult> {
  const supabase = createClient();
  const { error } = await supabase.auth.signInWithPassword({ email, password });
  return { error };
}

export async function signUpWithPassword(
  email: string,
  password: string,
  name: string
): Promise<AuthResult> {
  const supabase = createClient();
  const { error } = await supabase.auth.signUp({
    email,
    password,
    options: { data: { name, full_name: name } },
  });
  return { error };
}

export async function signInWithGoogle(
  redirectPath: string = DEFAULT_AUTH_REDIRECT
): Promise<AuthResult> {
  const supabase = createClient();
  const redirectTo = `${getRedirectOrigin()}/auth/callback?next=${encodeURIComponent(redirectPath)}`;

  const { error } = await supabase.auth.signInWithOAuth({
    provider: "google",
    options: {
      redirectTo,
      queryParams: {
        access_type: "online",
        prompt: "select_account",
      },
    },
  });

  return { error };
}

export async function signOut(): Promise<AuthResult> {
  const supabase = createClient();
  const { error } = await supabase.auth.signOut();
  return { error };
}

export async function getSession(): Promise<Session | null> {
  const supabase = createClient();
  const {
    data: { session },
  } = await supabase.auth.getSession();
  return session;
}

export async function getCurrentUser(): Promise<User | null> {
  const supabase = createClient();
  const {
    data: { user },
  } = await supabase.auth.getUser();
  return user;
}

export async function fetchUserProfile(userId: string): Promise<UserProfile | null> {
  const supabase = createClient();
  const { data, error } = await supabase
    .from("users")
    .select("id, name, email, created_at, avatar_url")
    .eq("id", userId)
    .maybeSingle();

  if (error) {
    const fallback = await supabase
      .from("users")
      .select("id, name, email, created_at")
      .eq("id", userId)
      .maybeSingle();

    if (fallback.error || !fallback.data) {
      return null;
    }

    return mapDbProfile({ ...fallback.data, avatar_url: null });
  }

  if (!data) {
    return null;
  }

  return mapDbProfile(data);
}

export async function syncUserProfile(user: User): Promise<UserProfile> {
  const supabase = createClient();
  const profilePayload = {
    id: user.id,
    name: getDisplayName(user),
    email: user.email ?? "",
    avatar_url: getAvatarUrl(user),
  };

  const { data, error } = await supabase
    .from("users")
    .upsert(profilePayload, { onConflict: "id" })
    .select("id, name, email, avatar_url, created_at")
    .maybeSingle();

  if (error || !data) {
    const basicPayload = {
      id: user.id,
      name: profilePayload.name,
      email: profilePayload.email,
    };

    const fallback = await supabase
      .from("users")
      .upsert(basicPayload, { onConflict: "id" })
      .select("id, name, email, created_at")
      .maybeSingle();

    if (fallback.data) {
      return mapDbProfile({ ...fallback.data, avatar_url: profilePayload.avatar_url });
    }

    return {
      id: user.id,
      name: profilePayload.name,
      email: profilePayload.email,
      avatarUrl: profilePayload.avatar_url,
    };
  }

  return mapDbProfile(data);
}

export function getAuthErrorMessage(error: AuthError | null): string {
  if (!error) return "An unexpected authentication error occurred.";

  const message = error.message.toLowerCase();

  if (message.includes("popup") || message.includes("closed")) {
    return "Google sign-in was cancelled. Please try again.";
  }

  if (message.includes("access_denied")) {
    return "Google sign-in was denied. Please grant the required permissions.";
  }

  return error.message;
}
