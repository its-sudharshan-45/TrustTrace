import threading
from supabase import create_client, Client

from app.config import settings


class ThreadLocalSupabaseProxy:
    def __init__(self):
        # Initialize thread-local storage using object.__setattr__ to avoid recursion
        object.__setattr__(self, "_local", threading.local())

    def _get_client(self) -> Client:
        if not hasattr(self._local, "client"):
            self._local.client = create_client(settings.supabase_url, settings.supabase_service_role_key)
        return self._local.client

    def __getattr__(self, name):
        return getattr(self._get_client(), name)

    def __setattr__(self, name, value):
        setattr(self._get_client(), name, value)

    def __delattr__(self, name):
        delattr(self._get_client(), name)


def get_supabase_client() -> Client:
    return create_client(settings.supabase_url, settings.supabase_service_role_key)


# The global supabase client is a thread-safe proxy that instantiates a unique Client instance per thread.
supabase: Client = ThreadLocalSupabaseProxy()  # type: ignore

