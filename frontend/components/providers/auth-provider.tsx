"use client";

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
} from "react";
import type { User } from "@supabase/supabase-js";
import { createClient } from "@/lib/supabase/client";
import {
  fetchUserProfile,
  signOut as authSignOut,
  syncUserProfile,
} from "@/lib/auth/service";
import { mapAuthUserToProfile, type UserProfile } from "@/lib/auth/profile";

interface AuthContextValue {
  user: User | null;
  profile: UserProfile | null;
  loading: boolean;
  signOut: () => Promise<void>;
  refreshProfile: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [profile, setProfile] = useState<UserProfile | null>(null);
  const [loading, setLoading] = useState(true);

  const loadProfile = useCallback(async (authUser: User) => {
    try {
      const existingProfile = await fetchUserProfile(authUser.id);
      if (existingProfile) {
        setProfile(existingProfile);
        return;
      }

      const syncedProfile = await syncUserProfile(authUser);
      setProfile(syncedProfile);
    } catch {
      setProfile(mapAuthUserToProfile(authUser));
    }
  }, []);

  const refreshProfile = useCallback(async () => {
    const supabase = createClient();
    const {
      data: { user: authUser },
    } = await supabase.auth.getUser();

    if (!authUser) {
      setProfile(null);
      return;
    }

    await loadProfile(authUser);
  }, [loadProfile]);

  useEffect(() => {
    const supabase = createClient();
    let isMounted = true;

    const applyUser = (authUser: User | null) => {
      if (!isMounted) return;
      setUser(authUser);

      if (authUser) {
        setProfile(mapAuthUserToProfile(authUser));
        void loadProfile(authUser);
      } else {
        setProfile(null);
      }

      setLoading(false);
    };

    const initialize = async () => {
      const {
        data: { user: authUser },
        error,
      } = await supabase.auth.getUser();

      if (error) {
        applyUser(null);
        return;
      }

      applyUser(authUser);
    };

    initialize();

    const {
      data: { subscription },
    } = supabase.auth.onAuthStateChange((_event, session) => {
      applyUser(session?.user ?? null);
    });

    return () => {
      isMounted = false;
      subscription.unsubscribe();
    };
  }, [loadProfile]);

  const signOut = useCallback(async () => {
    await authSignOut();
    setUser(null);
    setProfile(null);
  }, []);

  const value = useMemo(
    () => ({ user, profile, loading, signOut, refreshProfile }),
    [user, profile, loading, signOut, refreshProfile]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error("useAuth must be used within an AuthProvider");
  }
  return context;
}
