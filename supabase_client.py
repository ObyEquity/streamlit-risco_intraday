"""
supabase_client.py - cliente Supabase do dashboard, autenticado.

Usa a chave PUBLICA (anon/publishable) + login de um usuario de servico do
Supabase Auth. Com RLS ligado, a chave publica sozinha nao le nada; o usuario
logado ('authenticated') so tem SELECT nas tabelas liberadas.

Compatibilidade: as paginas continuam fazendo
    from supabase_client import supabase
    supabase.schema(...).table(...)...
`supabase` e um proxy: a cada uso ele pega o cliente cacheado (que e
recriado e re-logado a cada 50 min, antes do token de 1h expirar).

Secrets (Streamlit Cloud > App settings > Secrets):
    [supabase]
    url = "https://<ref>.supabase.co"
    key = "<chave anon/publishable - NUNCA a service_role>"
    dash_email = "dashboard@..."
    dash_password = "..."
"""
import streamlit as st
from supabase import create_client, Client


@st.cache_resource(ttl=3000, show_spinner=False)
def get_client() -> Client:
    cfg = st.secrets["supabase"]
    client = create_client(cfg["url"], cfg["key"])
    try:
        client.auth.sign_in_with_password(
            {"email": cfg["dash_email"], "password": cfg["dash_password"]}
        )
    except Exception:
        st.error("Falha no login do dashboard no Supabase. Verifique os Secrets do app.")
        st.stop()
    return client


class _SupabaseProxy:
    """Repassa qualquer atributo (.schema, .table, .rpc, .auth...) para o cliente atual."""
    def __getattr__(self, nome):
        return getattr(get_client(), nome)


supabase = _SupabaseProxy()
