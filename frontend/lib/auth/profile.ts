import type { User } from "@supabase/supabase-js";

export interface UserProfile {
  id: string;
  name: string;
  email: string;
  avatarUrl: string | null;
  createdAt?: string;
}

export function getDisplayName(user: User): string {
  const metadata = user.user_metadata ?? {};
  return (
    metadata.full_name ||
    metadata.name ||
    user.email?.split("@")[0] ||
    "User"
  );
}

export function getAvatarUrl(user: User): string | null {
  const metadata = user.user_metadata ?? {};
  return metadata.avatar_url || metadata.picture || null;
}

export function mapAuthUserToProfile(user: User): UserProfile {
  return {
    id: user.id,
    name: getDisplayName(user),
    email: user.email ?? "",
    avatarUrl: getAvatarUrl(user),
  };
}

export function mapDbProfile(row: {
  id: string;
  name: string;
  email: string;
  avatar_url?: string | null;
  created_at?: string;
}): UserProfile {
  return {
    id: row.id,
    name: row.name,
    email: row.email,
    avatarUrl: row.avatar_url ?? null,
    createdAt: row.created_at,
  };
}

export function getInitials(name: string, email?: string): string {
  if (name && name !== "User") {
    return name
      .split(" ")
      .map((part) => part[0])
      .join("")
      .toUpperCase()
      .slice(0, 2);
  }
  return email?.[0]?.toUpperCase() || "U";
}
