# -*- coding: utf-8 -*-
"""Dashboard Streamlit — Risco Intraday · OBY Capital"""

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from datetime import date
from supabase_client import supabase
from momentum_score_widget import render_momentum_score

st.set_page_config(page_title="Risco Intraday · OBY Capital", page_icon="📊", layout="wide", initial_sidebar_state="collapsed")

SCHEMA = "risco_intraday"
REFRESH_MS = 180_000
FUNDOS_ORDEM = ["LO1", "LSH1", "LSH2", "OH1", "LSO1", "LS Total"]
FUNDOS_DASHBOARD = ["LO1", "LSH1", "LSH2", "LSO1", "LS Total"]  # exclui OH1 das abas de exposição/opções/etc
COR_FUNDO = {"LO1": "#3B82F6", "LSH1": "#10B981", "LSH2": "#8B5CF6", "LSO1": "#F59E0B", "LS Total": "#F59E0B", "OH1": "#06B6D4"}

st.markdown("""<style>
html, body, [class*="css"] { font-family: 'Inter', sans-serif; background-color: #0A0E1A; color: #E2E8F0; }
.block-container { padding-top: 1.5rem; max-width: 1600px; }

/* Tabs */
.stTabs [data-baseweb="tab-list"] {
    gap: 4px;
    border-bottom: 1px solid #1E293B;
    background: transparent;
    padding-bottom: 0;
}
.stTabs [data-baseweb="tab"] {
    font-size: .78rem; font-weight: 600; letter-spacing: .06em; text-transform: uppercase;
    color: #64748B; padding: .45rem 1rem; border-radius: 6px 6px 0 0;
    border-bottom: 2px solid transparent; background: transparent;
}
.stTabs [data-baseweb="tab"]:hover { color: #CBD5E1; background: #1E293B; }
.stTabs [aria-selected="true"] {
    color: #F1F5F9 !important;
    background: #1E3A5F !important;
    border-bottom: 2px solid #3B82F6 !important;
    border-radius: 6px 6px 0 0 !important;
}

/* Metric cards */
.mc { background: #111827; border: 1px solid #1E293B; border-radius: 10px; padding: 1rem 1.25rem; min-height: 90px; }
.ml { font-size: .72rem; font-weight: 600; letter-spacing: .07em; text-transform: uppercase; color: #475569; margin-bottom: .35rem; }
.mv { font-size: 1.5rem; font-weight: 300; letter-spacing: -.02em; }
.ms { font-size: .72rem; color: #475569; margin-top: .2rem; }
.pos { color: #10B981; } .neg { color: #F87171; } .neu { color: #94A3B8; }

/* Section titles */
.st { font-size: .72rem; font-weight: 600; letter-spacing: .1em; text-transform: uppercase;
      color: #94A3B8; margin: 1.5rem 0 .75rem 0; padding-bottom: .5rem; border-bottom: 1px solid #1E293B; }

/* Header */
.hdr { display: flex; align-items: center; justify-content: space-between;
       padding: .75rem 0 1.25rem 0; border-bottom: 1px solid #1E3A5F; margin-bottom: 1.5rem; }
.logo { font-size: 1.05rem; font-weight: 800; letter-spacing: .12em; color: #1D4ED8; text-transform: uppercase; }
.ttl { font-size: 1.4rem; font-weight: 300; color: #94A3B8; letter-spacing: -.01em; margin-top: .1rem; }
.hra { font-size: .75rem; color: #64748B; text-align: right; line-height: 2; white-space: nowrap; }
.hra span { display: block; font-size: 1.25rem; font-weight: 700; color: #E2E8F0; letter-spacing: -.01em; }
/* Botão refresh discreto */
div[data-testid="stButton"] button {
    background: transparent;
    border: 1px solid #1E3A5F;
    color: #475569;
    font-size: .72rem;
    font-weight: 500;
    letter-spacing: .05em;
    padding: .25rem .75rem;
    border-radius: 6px;
    transition: all .15s;
}
div[data-testid="stButton"] button:hover {
    border-color: #3B82F6;
    color: #94A3B8;
    background: #0F172A;
}
</style>""", unsafe_allow_html=True)

@st.cache_data(ttl=170)
def load(table, cols="*"):
    try:
        r = supabase.schema(SCHEMA).table(table).select(cols).execute()
        return pd.DataFrame(r.data) if r.data else pd.DataFrame()
    except Exception as e:
        st.error(f"Erro ao carregar {table}: {e}")
        return pd.DataFrame()

def filt(df, d):
    if not df.empty and "data_referencia" in df.columns:
        return df[df["data_referencia"] == d]
    return df

def pct(v, dec=2):
    if pd.isna(v): return "—"
    return f"{v*100:.{dec}f}%"

PL = dict(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
    font=dict(family="Inter,sans-serif", color="#94A3B8", size=11),
    margin=dict(l=0,r=60,t=28,b=0),
    xaxis=dict(gridcolor="#1E293B", zerolinecolor="#1E293B"),
    yaxis=dict(gridcolor="#1E293B", zerolinecolor="#1E293B"),
    legend=dict(bgcolor="rgba(0,0,0,0)", font=dict(size=10)))

try:
    from streamlit_autorefresh import st_autorefresh
    st_autorefresh(interval=REFRESH_MS, key="ar")
except: pass

# carrega
df_res    = load("db_resumo")
df_hora   = load("db_hora")
df_ng     = load("db_net_gross_fundos")
df_exp    = load("db_exposicao_ativos")
df_op     = load("db_table_options")
df_pa     = load("db_perf_att_master")
df_vol    = load("db_volume_intraday")
df_mktcap = load("db_exp_mkt_cap")
df_exp_d1 = load("db_exposicao_delta_1")
df_ng_d1  = load("db_net_gross_delta_1")
df_st_res = load("db_stress_resumo")
df_st_exp = load("db_stress_exposicao")
df_st_op  = load("db_stress_opcoes")
df_st_pa  = load("db_stress_perf_att")

d_ref     = df_res["data_referencia"].max() if not df_res.empty and "data_referencia" in df_res.columns else str(date.today())
df_res    = filt(df_res, d_ref); df_ng  = filt(df_ng, d_ref);  df_exp    = filt(df_exp, d_ref)
df_op     = filt(df_op, d_ref);  df_pa  = filt(df_pa, d_ref);  df_mktcap = filt(df_mktcap, d_ref)
df_exp_d1 = filt(df_exp_d1, d_ref); df_ng_d1 = filt(df_ng_d1, d_ref)
df_st_res = filt(df_st_res, d_ref); df_st_exp = filt(df_st_exp, d_ref); df_st_op = filt(df_st_op, d_ref)
df_st_pa  = filt(df_st_pa, d_ref)
hora      = df_hora["hora_risco"].iloc[0] if not df_hora.empty else "—"

st.markdown(f'''<div class="hdr"><div><div class="logo">OBY Capital</div><div class="ttl">Risco Intraday</div></div>
<div class="hra">Última atualização<span>{hora}</span>{d_ref}</div></div>''', unsafe_allow_html=True)

# ── STRESS (db_stress_*): compara cenário com o risco atual (db_net_gross_fundos / db_exposicao_ativos / db_table_options)
FUNDOS_STRESS = ["LO1", "LSH1", "LSH2", "OH1", "LSO1"]

def _sel_choque(df, choque, modo="beta"):
    if df.empty or "choque" not in df.columns:
        return pd.DataFrame()
    m = (pd.to_numeric(df["choque"], errors="coerce") - choque).abs() < 1e-9
    if "modo" in df.columns:
        m &= df["modo"] == modo
    return df[m].copy()

def _tabela_html(rows, cols, labels):
    def cor(v):
        try:
            n = float(str(v).replace("%", "").replace("pp", "").replace("+", ""))
            if n > 0: return "color:#34D399;font-weight:500"
            if n < 0: return "color:#FB7185;font-weight:500"
        except: pass
        return "color:#E2E8F0;font-weight:400"
    h = '<table style="width:100%;border-collapse:collapse;font-size:.84rem;"><thead><tr style="background:#0F172A">'
    for c in cols:
        h += f'<th style="text-align:left;padding:8px 12px;border-bottom:2px solid #1E3A5F;color:#94A3B8;font-weight:700;font-size:.7rem;letter-spacing:.07em;text-transform:uppercase">{labels.get(c, c)}</th>'
    h += "</tr></thead><tbody>"
    for i, r in enumerate(rows):
        bg = "#111827" if i % 2 == 0 else "#0F172A"
        h += f'<tr style="background:{bg}">'
        for j, c in enumerate(cols):
            v = r[c]
            stl = "padding:9px 12px;border-bottom:1px solid #1E293B;" + ("color:#CBD5E1;font-weight:700;" if j == 0 else cor(v) + ";")
            h += f'<td style="{stl}">{v}</td>'
        h += "</tr>"
    return h + "</tbody></table>"

def _pp(v, dec=2):
    if pd.isna(v): return "—"
    return f"{v*100:+.{dec}f}pp"

def render_stress(choque, key):
    rs = _sel_choque(df_st_res, choque)
    if rs.empty:
        st.info("Sem dados de stress para este cenário.")
        return
    lbl = f"{choque*100:+.0f}%"
    hora_st = rs["hora_risco"].dropna().iloc[0] if "hora_risco" in rs.columns and rs["hora_risco"].notna().any() else "—"
    if hora_st != hora:
        st.warning(f"Stress calculado às {hora_st}; risco atual às {hora}.")

    fundos_st = [f for f in FUNDOS_STRESS if f in rs["fundo"].unique()]
    base = df_ng.set_index("fundo") if not df_ng.empty else pd.DataFrame()
    rs = rs.set_index("fundo")

    # Cards: impacto na cota
    st.markdown(f"<div class='st'>Impacto na cota — Ibov {lbl} (beta)</div>", unsafe_allow_html=True)
    cc = st.columns(len(fundos_st))
    for c, f in zip(cc, fundos_st):
        dv = rs.at[f, "delta_cota"]; rv = rs.at[f, "retorno_cenario"]
        cls = "pos" if dv > 0 else "neg"
        with c:
            st.markdown(f'<div class="mc"><div class="ml">{f}</div><div class="mv {cls}">{pct(dv)}</div>'
                        f'<div class="ms">Retorno do dia no cenário: {pct(rv)}</div></div>', unsafe_allow_html=True)

    # Medidas de risco: cenário e variação vs atual
    st.markdown("<div class='st'>Medidas de risco — cenário vs atual</div>", unsafe_allow_html=True)
    metr = [("net", "Net", 2), ("gross", "Gross", 2), ("exp_ind", "% Índice", 2), ("beta_ajustado", "Beta", 1),
            ("te_ex_ante", "TE", 2), ("bvar", "BVaR", 2), ("cvar", "CVaR", 2)]
    cols = ["Fundo"]; labels = {}
    for m, l, _ in metr:
        cols += [m, m + "_d"]; labels[m] = l; labels[m + "_d"] = "Δ " + l
    rows = []
    for f in fundos_st:
        r = {"Fundo": f}
        for m, _, dec in metr:
            v = rs.at[f, m] if m in rs.columns else float("nan")
            b = base.at[f, m] if (not base.empty and f in base.index and m in base.columns) else float("nan")
            r[m] = pct(v, dec); r[m + "_d"] = _pp(v - b, dec)
        rows.append(r)
    st.markdown(_tabela_html(rows, cols, labels), unsafe_allow_html=True)

    # Decomposição do net: cash / opções / índice
    if {"soma_cash", "soma_opcao"}.issubset(rs.columns):
        st.markdown("<div class='st'>Composição da exposição no cenário</div>", unsafe_allow_html=True)
        rows = [{"Fundo": f, "c": pct(rs.at[f, "soma_cash"]), "o": pct(rs.at[f, "soma_opcao"]),
                 "i": pct(rs.at[f, "exp_ind"]), "n": pct(rs.at[f, "net"])} for f in fundos_st]
        st.markdown(_tabela_html(rows, ["Fundo", "c", "o", "i", "n"],
                    {"c": "Cash", "o": "Opções (delta)", "i": "Índice futuro", "n": "Net"}), unsafe_allow_html=True)

    ex = _sel_choque(df_st_exp, choque)
    if ex.empty:
        return
    c_sel, c_busca = st.columns([2, 3])
    with c_sel:
        fsel = st.selectbox("Fundo", fundos_st, index=min(1, len(fundos_st) - 1), key=f"fst_{key}")
    with c_busca:
        busca = st.text_input("Buscar ativo", placeholder="PETR, VALE...", key=f"bst_{key}")

    def por_par(df):
        return (df.groupby(["ativo_par", "subsetor"]).agg(
            Cash=("exposure_cash_net", "sum"), Opcao=("exposure_opcao", "sum"),
            Net=("exposure_net", "sum"), Beta=("beta_ajustado", "sum")).reset_index())

    ef = por_par(ex[ex["fundo"] == fsel])
    eb = por_par(df_exp[df_exp["fundo"] == fsel]) if not df_exp.empty else pd.DataFrame(columns=["ativo_par", "subsetor", "Net"])
    t = ef.merge(eb[["ativo_par", "Net"]].rename(columns={"Net": "Net atual"}), on="ativo_par", how="outer").fillna(0)
    t["subsetor"] = t["subsetor"].replace(0, "—")
    t["Δ Net"] = t["Net"] - t["Net atual"]
    t = t[(t["Net"].abs() > 1e-6) | (t["Net atual"].abs() > 1e-6)]
    if busca:
        t = t[t["ativo_par"].str.contains(busca.upper(), na=False)]
    t = t.sort_values("Net", ascending=False)

    c1, c2 = st.columns([1, 1])
    with c1:
        st.markdown(f"<div class='st'>Por ativo par — {fsel}</div>", unsafe_allow_html=True)
        tt = t[["ativo_par", "subsetor", "Cash", "Opcao", "Net", "Net atual", "Δ Net", "Beta"]].copy()
        tt.columns = ["Par", "Setor", "Cash", "Opção", "Net", "Net atual", "Δ Net", "Beta"]
        for c in ["Cash", "Opção", "Net", "Net atual", "Δ Net", "Beta"]:
            tt[c] = tt[c] * 100
        st.dataframe(tt.set_index("Par"), use_container_width=True, height=680,
            column_config={**{c: st.column_config.NumberColumn(format="%.2f%%") for c in ["Cash", "Opção", "Net", "Net atual", "Δ Net"]},
                           "Beta": st.column_config.NumberColumn(format="%.1f%%")})

    with c2:
        st.markdown(f"<div class='st'>Por setor — {fsel}</div>", unsafe_allow_html=True)
        sa = (t.groupby("subsetor")[["Cash", "Opcao", "Net", "Net atual", "Beta"]].sum().reset_index())
        sa["Δ Net"] = sa["Net"] - sa["Net atual"]
        sa = sa.sort_values("Net", ascending=False)
        ts = sa[["subsetor", "Cash", "Opcao", "Net", "Net atual", "Δ Net", "Beta"]].copy()
        ts.columns = ["Setor", "Cash", "Opção", "Net", "Net atual", "Δ Net", "Beta"]
        for c in ["Cash", "Opção", "Net", "Net atual", "Δ Net", "Beta"]:
            ts[c] = ts[c] * 100
        st.dataframe(ts.set_index("Setor"), use_container_width=True, height=420,
            column_config={**{c: st.column_config.NumberColumn(format="%.2f%%") for c in ["Cash", "Opção", "Net", "Net atual", "Δ Net"]},
                           "Beta": st.column_config.NumberColumn(format="%.1f%%")})

        op = _sel_choque(df_st_op, choque)
        op = op[op["fundo"] == fsel] if not op.empty else op
        if not op.empty:
            st.markdown("<div class='st'>Opções — delta atual vs cenário</div>", unsafe_allow_html=True)
            ob = df_op[df_op["fundo"] == fsel][["codigo_ativo", "delta", "exposure"]] if not df_op.empty else pd.DataFrame(columns=["codigo_ativo", "delta", "exposure"])
            od = op[["codigo_ativo", "ativo_objeto", "tipo_opcao", "strike", "spot", "delta", "exposure"]].merge(
                ob.rename(columns={"delta": "Delta atual", "exposure": "Exp. atual"}), on="codigo_ativo", how="left")
            od["Δ Exp."] = od["exposure"] - od["Exp. atual"]
            od = od.sort_values("Δ Exp.")
            od.columns = ["Opção", "Objeto", "Tipo", "Strike", "Spot cenário", "Delta cenário", "Exp. cenário", "Delta atual", "Exp. atual", "Δ Exp."]
            for c in ["Exp. cenário", "Exp. atual", "Δ Exp."]:
                od[c] = od[c] * 100
            st.dataframe(od.set_index("Opção"), use_container_width=True,
                column_config={"Strike": st.column_config.NumberColumn(format="%.2f"),
                               "Spot cenário": st.column_config.NumberColumn(format="%.2f"),
                               "Delta cenário": st.column_config.NumberColumn(format="%.3f"),
                               "Delta atual": st.column_config.NumberColumn(format="%.3f"),
                               **{c: st.column_config.NumberColumn(format="%.2f%%") for c in ["Exp. cenário", "Exp. atual", "Δ Exp."]}})

    # ── Performance attribution do cenário (mesmo formato da aba PERFORMANCE)
    pa_s = _sel_choque(df_st_pa, choque)
    pa_s = pa_s[pa_s["fundo"] == fsel] if not pa_s.empty else pa_s
    if not pa_s.empty:
        for c in ["contrib_dia", "contrib_dia_cash", "contrib_dia_opcao",
                  "contrib_dia_base", "delta_contrib_dia", "delta_contrib_dia_cash", "delta_contrib_dia_opcao"]:
            if c in pa_s.columns:
                pa_s[c] = pd.to_numeric(pa_s[c], errors="coerce").fillna(0)
        st.markdown(f"<div class='st'>Performance attribution no cenário — {fsel}</div>", unsafe_allow_html=True)
        cards = [("Total cenário", pa_s["contrib_dia"].sum()),
                 ("Δ Total (choque)", pa_s["delta_contrib_dia"].sum()),
                 ("Δ Cash + Fut", pa_s["delta_contrib_dia_cash"].sum()),
                 ("Δ Opções", pa_s["delta_contrib_dia_opcao"].sum())]
        cc = st.columns(len(cards))
        for cst, (lbl_c, val) in zip(cc, cards):
            cls = "pos" if val > 0 else "neg"
            with cst:
                st.markdown(f'<div class="mc"><div class="ml">{lbl_c}</div><div class="mv {cls}">{pct(val, 3)}</div></div>',
                            unsafe_allow_html=True)

        p1, p2 = st.columns(2)
        with p1:
            st.markdown("<div class='st'>Por papel</div>", unsafe_allow_html=True)
            tp = (pa_s.groupby(["ativo_par", "subsetor"])
                  .agg(Total=("contrib_dia", "sum"), Atual=("contrib_dia_base", "sum"),
                       Delta=("delta_contrib_dia", "sum"), Cash_Fut=("delta_contrib_dia_cash", "sum"),
                       Opcao=("delta_contrib_dia_opcao", "sum"))
                  .reset_index().sort_values("Delta"))
            tp.columns = ["Par", "Setor", "Cenário", "Atual", "Δ Total", "Δ Cash/Fut", "Δ Opção"]
            if busca:
                tp = tp[tp["Par"].str.contains(busca.upper(), na=False)]
            num = ["Cenário", "Atual", "Δ Total", "Δ Cash/Fut", "Δ Opção"]
            tp[num] = tp[num] * 100
            st.dataframe(tp.set_index("Par"), use_container_width=True, height=420,
                column_config={**{c: st.column_config.NumberColumn(format="%.3f%%") for c in num},
                               "Setor": st.column_config.TextColumn(width="medium")})
        with p2:
            st.markdown("<div class='st'>Δ por setor (efeito do choque)</div>", unsafe_allow_html=True)
            sp = pa_s.groupby("subsetor")["delta_contrib_dia"].sum().reset_index().sort_values("delta_contrib_dia")
            cp = ["#10B981" if v >= 0 else "#F87171" for v in sp["delta_contrib_dia"]]
            fp = go.Figure(go.Bar(y=sp["subsetor"], x=sp["delta_contrib_dia"] * 100, orientation="h", marker_color=cp,
                text=[f"{v*100:.2f}%" for v in sp["delta_contrib_dia"]], textposition="outside",
                textfont=dict(size=9, color="#94A3B8")))
            fp.update_layout(**{**PL, "height": 420,
                "xaxis": dict(gridcolor="#1E293B", ticksuffix="%", zerolinecolor="#334155"),
                "yaxis": dict(gridcolor="rgba(0,0,0,0)", tickfont=dict(size=10))})
            st.plotly_chart(fp, use_container_width=True, key=f"pa_set_{key}")

_, col_btn = st.columns([6, 1])
with col_btn:
    if st.button("⟳ Refresh", use_container_width=True, type="secondary"):
        st.cache_data.clear()
        st.rerun()

tab1,tab2,tab8,tab3,tab4,tab9,tab10,tab5,tab6,tab7 = st.tabs(["RESUMO","EXPOSIÇÃO","DELTA 1","OPÇÕES","PERFORMANCE","STRESS −5%","STRESS +5%","VOLUME","TRADES","MOMENTUM"])

# ── RESUMO
with tab1:
    if df_res.empty:
        st.info("Aguardando dados...")
    else:
        # Medidas de risco + Exposição por setor lado a lado
        col_risco, col_setor = st.columns([3, 2])

        with col_risco:
            st.markdown("<div class='st'>Medidas de risco</div>", unsafe_allow_html=True)
            tbl = df_res[df_res["Fundo"].isin(FUNDOS_ORDEM)].copy()
            tbl["_ord"] = tbl["Fundo"].map({f: i for i, f in enumerate(FUNDOS_ORDEM)})
            tbl = tbl.sort_values("_ord").drop(columns="_ord")

            def cor_val(v):
                try:
                    n = float(v.replace("%",""))
                    if n > 0: return "color:#34D399;font-weight:500"
                    if n < 0: return "color:#FB7185;font-weight:500"
                except: pass
                return "color:#E2E8F0;font-weight:400"

            cols_tbl = ["Fundo","Retorno","TE","Net","Gross","Beta","BVaR","CVaR","% Índice"]
            html = '<table style="width:100%;border-collapse:collapse;font-size:.84rem;">'
            html += '<thead><tr style="background:#0F172A">'
            for c in cols_tbl:
                html += f'<th style="text-align:left;padding:8px 12px;border-bottom:2px solid #1E3A5F;color:#94A3B8;font-weight:700;font-size:.7rem;letter-spacing:.07em;text-transform:uppercase">{c}</th>'
            html += "</tr></thead><tbody>"
            for i_row, (_, r) in enumerate(tbl.iterrows()):
                bg = "#111827" if i_row % 2 == 0 else "#0F172A"
                vals = {
                    "Fundo": r["Fundo"], "Retorno": pct(r["Retorno"]), "TE": pct(r["TE"]),
                    "Net": pct(r["Net"]), "Gross": pct(r["Gross"]),
                    "Beta": f"{r['Beta']*100:.1f}%" if pd.notna(r["Beta"]) else "—",
                    "BVaR": pct(r["BVaR"]), "CVaR": pct(r["CVaR"]), "% Índice": pct(r["% Índice"]),
                }
                html += f'<tr style="background:{bg}">'
                for i_col, c in enumerate(cols_tbl):
                    v = vals[c]
                    base = f"padding:9px 12px;border-bottom:1px solid #1E293B;"
                    if i_col == 0:
                        style = base + "color:#CBD5E1;font-weight:700;letter-spacing:.03em;"
                    else:
                        style = base + cor_val(v) + ";"
                    html += f'<td style="{style}">{v}</td>'
                html += "</tr>"
            html += "</tbody></table>"
            st.markdown(html, unsafe_allow_html=True)

        with col_setor:
            st.markdown("<div class='st'>Exposição net por setor</div>", unsafe_allow_html=True)
            if not df_exp.empty:
                fundos_disp = [f for f in FUNDOS_DASHBOARD if f in df_exp["fundo"].unique()]
                sp = (df_exp.groupby(["subsetor","fundo"])["exposure_net"].sum().reset_index()
                      .pivot(index="subsetor", columns="fundo", values="exposure_net")
                      .reindex(columns=fundos_disp).fillna(0))
                sort_col = "LSH1" if "LSH1" in sp.columns else sp.columns[0]
                sp = sp.reindex(sp[sort_col].sort_values(ascending=False).index)
                st.dataframe(
                    sp * 100,
                    use_container_width=True,
                    height=385,
                    column_config={f: st.column_config.NumberColumn(format="%.2f%%") for f in sp.columns}
                )

        # Exposição net por ativo par — fundos nas colunas
        st.markdown("<div class='st'>Exposição net por ativo par</div>", unsafe_allow_html=True)
        if not df_exp.empty:
            fundos_disp = [f for f in FUNDOS_DASHBOARD if f in df_exp["fundo"].unique()]
            ep = (df_exp.groupby(["ativo_par","fundo"])["exposure_net"].sum().reset_index()
                  .pivot(index="ativo_par", columns="fundo", values="exposure_net")
                  .reindex(columns=fundos_disp).fillna(0))
            sort_col = "LSH1" if "LSH1" in ep.columns else ep.columns[0]
            ep = ep.reindex(ep[sort_col].sort_values(ascending=False).index)
            st.dataframe(
                ep * 100,
                use_container_width=True,
                height=575,
                column_config={f: st.column_config.NumberColumn(format="%.2f%%") for f in ep.columns}
            )

        # Exposição por market cap + Small caps — lado a lado
        st.markdown("<div class='st'>Exposição por market cap &nbsp;·&nbsp; Small caps por ativo</div>", unsafe_allow_html=True)
        if not df_mktcap.empty:
            FUNDOS_MC = [f for f in ["LO1","LSH1","LSH2"] if f in df_mktcap["fundo"].unique()]

            def cat_mc(v):
                if pd.isna(v): return "Sem dados"
                if v < 10_000:  return "Small (< R$10bi)"
                if v < 30_000:  return "Mid (R$10-30bi)"
                return "Large (> R$30bi)"

            mc = df_mktcap[df_mktcap["fundo"].isin(FUNDOS_MC)].copy()
            mc = mc[mc["subsetor"] != "ETF"].copy()
            mc["categoria"] = mc["mkt_cap"].apply(cat_mc)

            col_mc, col_sm = st.columns(2)

            # ── Gráfico market cap (empilhado por categoria, barras = fundos)
            with col_mc:
                mc_agg = (mc.groupby(["fundo","categoria"])["exposure_net"]
                          .sum().reset_index())
                mc_agg["exposure_pct"] = mc_agg["exposure_net"] * 100

                CATS = ["Large (> R$30bi)", "Mid (R$10-30bi)", "Small (< R$10bi)"]
                COR_CAT = {
                    "Large (> R$30bi)": "#3B82F6",
                    "Mid (R$10-30bi)":  "#8B5CF6",
                    "Small (< R$10bi)": "#F59E0B",
                }

                fig_mc = go.Figure()
                for cat in CATS:
                    df_cat = (pd.DataFrame({"fundo": FUNDOS_MC})
                              .merge(mc_agg[mc_agg["categoria"] == cat], on="fundo", how="left")
                              .fillna(0))
                    fig_mc.add_trace(go.Bar(
                        name=cat, x=df_cat["fundo"], y=df_cat["exposure_pct"],
                        marker_color=COR_CAT[cat],
                        text=[f"{v:.1f}%" for v in df_cat["exposure_pct"]],
                        textposition="inside", textfont=dict(size=13, color="#F1F5F9"),
                    ))

                # annotations de soma total por fundo
                totais_mc = mc_agg.groupby("fundo")["exposure_pct"].sum()
                annotations_mc = []
                for fundo in FUNDOS_MC:
                    tot = totais_mc.get(fundo, 0)
                    pos_sum = mc_agg[(mc_agg["fundo"]==fundo) & (mc_agg["exposure_pct"]>0)]["exposure_pct"].sum()
                    annotations_mc.append(dict(
                        x=fundo, y=pos_sum,
                        text=f"<b>{tot:.1f}%</b>",
                        showarrow=False, yanchor="bottom",
                        font=dict(size=13, color="#1E293B"),
                        bgcolor="#F1F5F9",
                        borderpad=3,
                        yshift=6,
                    ))

                fig_mc.update_layout(**{**PL,
                    "barmode": "relative", "height": 380,
                    "showlegend": True,
                    "annotations": annotations_mc,
                    "legend": dict(bgcolor="rgba(0,0,0,0)", orientation="h",
                                   yanchor="bottom", y=1.02, font=dict(size=11)),
                    "yaxis": dict(gridcolor="#1E293B", ticksuffix="%", zerolinecolor="#334155",
                                  tickfont=dict(size=11)),
                    "xaxis": dict(gridcolor="rgba(0,0,0,0)", tickfont=dict(size=12)),
                    "margin": dict(l=0, r=0, t=50, b=20),
                })
                st.plotly_chart(fig_mc, use_container_width=True)

            # ── Gráfico small caps (empilhado por ativo, barras = fundos)
            with col_sm:
                small = mc[mc["categoria"] == "Small (< R$10bi)"].copy()
                small["exposure_total"] = small["exposure_cash"] + small["exposure_opcao"]
                small = small[small["exposure_total"] != 0]

                if small.empty:
                    st.info("Nenhuma posição em small caps.")
                else:
                    # ativos ordenados por maior absoluto cross-fundo
                    ordem_ativos = (small.groupby("codigo_ativo")["exposure_total"]
                                    .apply(lambda x: x.abs().sum())
                                    .sort_values(ascending=False)
                                    .head(12).index.tolist())

                    fig_sm = go.Figure()
                    for ativo in ordem_ativos:
                        df_a = (pd.DataFrame({"fundo": FUNDOS_MC})
                                .merge(small[small["codigo_ativo"] == ativo][["fundo","exposure_total"]],
                                       on="fundo", how="left")
                                .fillna(0))
                        fig_sm.add_trace(go.Bar(
                            name=ativo,
                            x=df_a["fundo"],
                            y=df_a["exposure_total"] * 100,
                            text=[f"{v:.1f}%" if v != 0 else "" for v in df_a["exposure_total"] * 100],
                            textposition="inside",
                            textfont=dict(size=11, color="#F1F5F9"),
                        ))

                    # annotations de soma total por fundo
                    totais_sm = (small.groupby("fundo")["exposure_total"].sum() * 100)
                    annotations_sm = []
                    for fundo in FUNDOS_MC:
                        tot = totais_sm.get(fundo, 0)
                        pos_sum = (small[small["fundo"]==fundo]["exposure_total"]
                                   .clip(lower=0).sum() * 100)
                        annotations_sm.append(dict(
                            x=fundo, y=pos_sum,
                            text=f"<b>{tot:.1f}%</b>",
                            showarrow=False, yanchor="bottom",
                            font=dict(size=13, color="#1E293B"),
                            bgcolor="#F1F5F9",
                            borderpad=3,
                            yshift=6,
                        ))

                    fig_sm.update_layout(**{**PL,
                        "barmode": "relative", "height": 380,
                        "showlegend": True,
                        "annotations": annotations_sm,
                        "legend": dict(bgcolor="rgba(0,0,0,0)", orientation="h",
                                       yanchor="bottom", y=1.02, font=dict(size=10)),
                        "yaxis": dict(gridcolor="#1E293B", ticksuffix="%", zerolinecolor="#334155",
                                      tickfont=dict(size=11)),
                        "xaxis": dict(gridcolor="rgba(0,0,0,0)", tickfont=dict(size=12)),
                        "margin": dict(l=0, r=0, t=50, b=20),
                    })
                    st.plotly_chart(fig_sm, use_container_width=True)

# ── EXPOSIÇÃO
with tab2:
    if df_exp.empty:
        st.info("Aguardando dados...")
    else:
        c_sel,c_busca = st.columns([2,3])
        with c_sel: fundo_sel = st.selectbox("Fundo",FUNDOS_DASHBOARD,index=1,key="fe")
        with c_busca: busca = st.text_input("Buscar ativo",placeholder="PETR, AZZA...",key="be")

        exp_f = df_exp[df_exp["fundo"]==fundo_sel].copy()
        if busca: exp_f = exp_f[exp_f["ativo_par"].str.contains(busca.upper(),na=False) |
                                 exp_f["codigo_ativo"].str.contains(busca.upper(),na=False)]

        # agrupa por ativo_par
        exp_par = (exp_f.groupby(["ativo_par","subsetor"]).agg(
            exposure_cash=("exposure_cash_net","sum"),
            exposure_opcao=("exposure_opcao","sum"),
            exposure_net=("exposure_net","sum"),
            beta_ajustado=("beta_ajustado","sum"),
        ).reset_index().sort_values("exposure_net", ascending=False))

        c1,c2 = st.columns([1, 1])
        with c1:
            st.markdown("<div class='st'>Por ativo par</div>", unsafe_allow_html=True)
            t = exp_par[["ativo_par","subsetor","exposure_cash","exposure_opcao","exposure_net","beta_ajustado"]].copy()
            t.columns=["Par","Setor","Cash","Opção","Net","Beta"]
            t["Cash"]  = t["Cash"]  * 100
            t["Opção"] = t["Opção"] * 100
            t["Net"]   = t["Net"]   * 100
            t["Beta"]  = t["Beta"]  * 100
            st.dataframe(
                t.set_index("Par"),
                use_container_width=True,
                height=680,
                column_config={
                    "Cash":  st.column_config.NumberColumn(format="%.2f%%"),
                    "Opção": st.column_config.NumberColumn(format="%.2f%%"),
                    "Net":   st.column_config.NumberColumn(format="%.2f%%"),
                    "Beta":  st.column_config.NumberColumn(format="%.1f%%"),
                }
            )

        with c2:
            st.markdown("<div class='st'>Por setor</div>", unsafe_allow_html=True)
            sa = exp_par.groupby("subsetor")["exposure_net"].sum().reset_index().sort_values("exposure_net")
            cores = ["#34D399" if v>=0 else "#FB7185" for v in sa["exposure_net"]]
            fig = go.Figure(go.Bar(y=sa["subsetor"],x=sa["exposure_net"]*100,orientation="h",marker_color=cores,
                text=[f"{v*100:.1f}%" for v in sa["exposure_net"]],textposition="outside",textfont=dict(size=10,color="#94A3B8")))
            fig.update_layout(**{**PL,"height":340,"xaxis":dict(gridcolor="#1E293B",ticksuffix="%",zerolinecolor="#334155"),
                "yaxis":dict(gridcolor="rgba(0,0,0,0)",tickfont=dict(size=10)),
                "margin":dict(l=0,r=60,t=10,b=0)})
            st.plotly_chart(fig,use_container_width=True)

            if not df_op.empty:
                op_fundo = df_op[df_op["fundo"] == fundo_sel]
                if not op_fundo.empty:
                    st.markdown("<div class='st'>Exposição por opções</div>", unsafe_allow_html=True)
                    oo = op_fundo.groupby("ativo_objeto")["exposure"].sum().reset_index().sort_values("exposure")
                    cores_op = ["#34D399" if v>=0 else "#FB7185" for v in oo["exposure"]]
                    fig_op = go.Figure(go.Bar(
                        y=oo["ativo_objeto"], x=oo["exposure"]*100,
                        orientation="h", marker_color=cores_op,
                        text=[f"{v*100:.1f}%" for v in oo["exposure"]],
                        textposition="outside", textfont=dict(size=10, color="#94A3B8"),
                    ))
                    fig_op.update_layout(**{**PL,"height":280,
                        "xaxis":dict(gridcolor="#1E293B",ticksuffix="%",zerolinecolor="#334155"),
                        "yaxis":dict(gridcolor="rgba(0,0,0,0)",tickfont=dict(size=10)),
                        "margin":dict(l=0,r=60,t=10,b=0)})
                    st.plotly_chart(fig_op,use_container_width=True)

# ── OPÇÕES
with tab3:
    if df_op.empty:
        st.info("Sem dados de opções.")
    else:
        st.markdown("<div class='st'>Carteira — preço Black-Scholes</div>", unsafe_allow_html=True)
        fo = [f for f in ["LO1","LSH1","LSH2", "OH1"] if f in df_op["fundo"].unique()]
        pv = df_op[df_op["fundo"].isin(fo)].pivot_table(
            index="codigo_ativo", columns="fundo", values="quantidade_hoje", aggfunc="sum"
        ).reindex(columns=fo)
        pv["Soma"] = pv.sum(axis=1)
        pv.insert(0,"Preço",df_op.groupby("codigo_ativo")["preco_hoje"].first())
        dp = pv.copy()
        dp["Preço"] = dp["Preço"].apply(lambda v: f"{v:.2f}" if pd.notna(v) else "—")
        for c in [col for col in dp.columns if col != "Preço"]:
            dp[c] = dp[c].apply(lambda v: f"{int(v):,}" if pd.notna(v) and v != 0 else "—")
        st.dataframe(dp, use_container_width=True)

        st.markdown("<div class='st'>Detalhe</div>", unsafe_allow_html=True)
        fo_det = [f for f in ["LO1","LSH1","LSH2","LSO1","OH1"] if f in df_op["fundo"].unique()]
        fop = st.selectbox("Fundo",fo_det,index=min(1,len(fo_det)-1),key="fop")
        det = df_op[df_op["fundo"]==fop][["codigo_ativo","ativo_objeto","tipo_opcao","data_expire",
            "spot","strike","vol","preco_hoje","delta","quantidade_hoje","exposure","exposure_bps"]].copy()
        det.columns=["Opção","Objeto","Tipo","Vcto","Spot","Strike","Vol","Preço BS","Delta","Qtd","Exposure","BPS"]
        det["Exposure"] = det["Exposure"] * 100
        st.dataframe(
            det.set_index("Opção"), use_container_width=True,
            column_config={
                "Vol":      st.column_config.NumberColumn(format="%.1f%%"),
                "Exposure": st.column_config.NumberColumn(format="%.2f%%"),
                "BPS":      st.column_config.NumberColumn(format="%.2f"),
                "Delta":    st.column_config.NumberColumn(format="%.4f"),
                "Preço BS": st.column_config.NumberColumn(format="%.4f"),
                "Spot":     st.column_config.NumberColumn(format="%.2f"),
                "Strike":   st.column_config.NumberColumn(format="%.2f"),
                "Qtd":      st.column_config.NumberColumn(format="%d"),
            }
        )

# ── PERFORMANCE
with tab4:
    if df_pa.empty:
        st.info("Aguardando dados...")
    else:
        fpa = st.selectbox("Fundo",[f for f in FUNDOS_DASHBOARD if f in df_pa["fundo"].unique()],index=1,key="fpa")
        pa = df_pa[df_pa["fundo"]==fpa].sort_values("contrib_dia",ascending=False)
        tot=pa["contrib_dia"].sum(); tc=pa["contrib_dia_cash"].sum(); to=pa["contrib_dia_opcao"].sum()
        c1,c2,c3 = st.columns(3)
        for cst,val,lbl in [(c1,tot,"Total"),(c2,tc,"Cash + Fut"),(c3,to,"Opções")]:
            cls="pos" if val>0 else "neg"
            with cst:
                st.markdown(f'''<div class="mc"><div class="ml">{lbl}</div><div class="mv {cls}">{pct(val,3)}</div></div>''',unsafe_allow_html=True)
        cl,cr = st.columns(2)
        with cl:
            st.markdown("<div class='st'>Por papel</div>", unsafe_allow_html=True)
            tp = (pa.groupby(["ativo_par","subsetor"])
                  .agg(Total=("contrib_dia","sum"),
                       Cash_Fut=("contrib_dia_cash","sum"),
                       Opcao=("contrib_dia_opcao","sum"))
                  .reset_index()
                  .sort_values("Total", ascending=False))
            tp.columns = ["Par","Setor","Total","Cash/Fut","Opção"]
            tp["Total"]    = tp["Total"]    * 100
            tp["Cash/Fut"] = tp["Cash/Fut"] * 100
            tp["Opção"]    = tp["Opção"]    * 100
            st.dataframe(
                tp.set_index("Par"), use_container_width=True, height=420,
                column_config={
                    "Total":    st.column_config.NumberColumn(format="%.3f%%"),
                    "Cash/Fut": st.column_config.NumberColumn(format="%.3f%%"),
                    "Opção":    st.column_config.NumberColumn(format="%.3f%%"),
                    "Setor":    st.column_config.TextColumn(width="medium"),
                }
            )
        with cr:
            st.markdown("<div class='st'>Por setor</div>", unsafe_allow_html=True)
            sp=pa.groupby("subsetor")["contrib_dia"].sum().reset_index().sort_values("contrib_dia")
            cp=["#10B981" if v>=0 else "#F87171" for v in sp["contrib_dia"]]
            fp=go.Figure(go.Bar(y=sp["subsetor"],x=sp["contrib_dia"]*100,orientation="h",marker_color=cp,
                text=[f"{v*100:.2f}%" for v in sp["contrib_dia"]],textposition="outside",textfont=dict(size=9,color="#94A3B8")))
            fp.update_layout(**{**PL,"height":420,"xaxis":dict(gridcolor="#1E293B",ticksuffix="%",zerolinecolor="#334155"),
                "yaxis":dict(gridcolor="rgba(0,0,0,0)",tickfont=dict(size=10))})
            st.plotly_chart(fp,use_container_width=True)

# ── VOLUME
with tab5:
    if df_vol.empty:
        st.info("Aguardando dados...")
    else:
        st.markdown("<div class='st'>V/ADTV 30d — ranking</div>", unsafe_allow_html=True)
        dv=df_vol.sort_values("V/ADTV 30D",ascending=False)
        c1,c2=st.columns([1,2])
        with c1:
            tv = dv[["Ativo","V/ADTV 30D","VOLUME","VOLUME_AVG_30D"]].copy()
            tv["VOLUME"]         = tv["VOLUME"] / 1e6
            tv["VOLUME_AVG_30D"] = tv["VOLUME_AVG_30D"] / 1e6
            tv.columns = ["Ativo","V/ADTV","Vol. Hoje (R$M)","ADTV 30d (R$M)"]
            st.dataframe(
                tv.set_index("Ativo"), use_container_width=True, height=520,
                column_config={
                    "V/ADTV":          st.column_config.NumberColumn(format="%.2fx"),
                    "Vol. Hoje (R$M)": st.column_config.NumberColumn(format="R$ %.0fM"),
                    "ADTV 30d (R$M)":  st.column_config.NumberColumn(format="R$ %.0fM"),
                }
            )
        with c2:
            top=dv.head(20)
            cv=["#F59E0B" if v>1.5 else ("#10B981" if v>0.8 else "#475569") for v in top["V/ADTV 30D"]]
            fv=go.Figure(go.Bar(y=top["Ativo"],x=top["V/ADTV 30D"],orientation="h",marker_color=cv,
                text=[f"{v:.1f}x" for v in top["V/ADTV 30D"]],textposition="outside",textfont=dict(size=9,color="#94A3B8")))
            fv.add_vline(x=1.0,line_dash="dash",line_color="#334155",line_width=1)
            fv.update_layout(**{**PL,"height":540,"xaxis":dict(gridcolor="#1E293B",ticksuffix="x",zerolinecolor="#334155"),
                "yaxis":dict(gridcolor="rgba(0,0,0,0)",tickfont=dict(size=10))})
            st.plotly_chart(fv,use_container_width=True)

# ── TRADES
with tab6:
    df_cart = load("db_carteiras_fundos")
    df_cart = filt(df_cart, d_ref)

    if df_cart.empty:
        st.info("Aguardando dados de trades...")
    else:
        trades = df_cart[df_cart["quantidade_movimentada"] != 0].copy()

        if trades.empty:
            st.info("Nenhum trade registrado hoje.")
        else:
            trades["lado"] = trades["quantidade_movimentada"].apply(lambda v: "C" if v > 0 else "V")
            trades["ganho_pct"] = trades.apply(
                lambda r: (r["preco_hoje"] - r["preco_medio_movimentado"]) / r["preco_medio_movimentado"]
                if r["preco_medio_movimentado"] != 0 else 0, axis=1)
            trades["ganho_pct"] = trades.apply(
                lambda r: -r["ganho_pct"] if r["lado"] == "V" else r["ganho_pct"], axis=1)
            trades["ganho_fin"] = (
                trades["ganho_pct"] * trades["quantidade_movimentada"].abs() * trades["preco_medio_movimentado"])

            # ── Tabela consolidada (ativos nas linhas, fundos nas colunas)
            st.markdown("<div class='st'>Consolidado — quantidade por fundo</div>", unsafe_allow_html=True)
            fundos_tr = [f for f in ["LO1","LSH1","LSH2","OH1", "LSO1"] if f in trades["fundo"].unique()]

            consol = (trades[trades["fundo"].isin(fundos_tr)].pivot_table(
                index="codigo_ativo", columns="fundo",
                values="quantidade_movimentada", aggfunc="sum"
            ).reindex(columns=fundos_tr).fillna(0))

            consol["Soma"] = consol[fundos_tr].sum(axis=1)
            consol.insert(0, "C/V", consol["Soma"].apply(lambda v: "C" if v > 0 else "V"))

            # preço médio ponderado cross-fundo
            trades_consol = trades[trades["fundo"].isin(fundos_tr)].copy()
            pm_map = (
                trades_consol.groupby("codigo_ativo")
                .apply(lambda x: (
                    (x["preco_medio_movimentado"] * x["quantidade_movimentada"].abs()).sum()
                    / x["quantidade_movimentada"].abs().sum()
                ) if x["quantidade_movimentada"].abs().sum() > 0 else 0)
            )
            consol["Preço Médio"] = consol.index.map(pm_map)
            consol = consol.sort_index()

            st.dataframe(
                consol, use_container_width=True,
                column_config={
                    **{f: st.column_config.NumberColumn(format="%d") for f in fundos_tr},
                    "Soma":        st.column_config.NumberColumn(format="%d"),
                    "Preço Médio": st.column_config.NumberColumn(format="%.2f"),
                }
            )

            # ── Detalhe por fundo
            st.markdown("<div class='st'>Detalhe por fundo</div>", unsafe_allow_html=True)
            fundo_tr = st.selectbox("Fundo", fundos_tr, index=min(1,len(fundos_tr)-1), key="fundo_tr")
            tr = trades[trades["fundo"] == fundo_tr].copy()

            total_fin = tr["ganho_fin"].sum()
            n_trades  = len(tr)
            n_pos     = (tr["ganho_pct"] > 0).sum()
            cls_tot   = "pos" if total_fin >= 0 else "neg"

            c1, c2, c3 = st.columns(3)
            with c1:
                st.markdown(f'''<div class="mc"><div class="ml">Resultado qualidade</div>
                    <div class="mv {cls_tot}">R$ {total_fin:,.0f}</div></div>''', unsafe_allow_html=True)
            with c2:
                st.markdown(f'''<div class="mc"><div class="ml">Trades no dia</div>
                    <div class="mv neu">{n_trades}</div></div>''', unsafe_allow_html=True)
            with c3:
                taxa = n_pos / n_trades * 100 if n_trades > 0 else 0
                cls_tx = "pos" if taxa >= 50 else "neg"
                st.markdown(f'''<div class="mc"><div class="ml">Taxa de acerto</div>
                    <div class="mv {cls_tx}">{taxa:.0f}%</div></div>''', unsafe_allow_html=True)

            tr_disp = tr[["codigo_ativo","lado","quantidade_movimentada",
                           "preco_medio_movimentado","preco_hoje","ganho_pct","ganho_fin"]].copy()
            tr_disp["quantidade_movimentada"] = tr_disp["quantidade_movimentada"].abs()
            tr_disp["ganho_pct"] = tr_disp["ganho_pct"] * 100
            tr_disp.columns = ["Ativo","C/V","Qtd","Preço Médio","Preço Atual","Ganho %","Ganho Fin."]
            tr_disp = tr_disp.sort_values("Ganho Fin.", ascending=False)

            st.dataframe(
                tr_disp.set_index("Ativo"), use_container_width=True,
                column_config={
                    "Qtd":         st.column_config.NumberColumn(format="%d"),
                    "Preço Médio": st.column_config.NumberColumn(format="%.2f"),
                    "Preço Atual": st.column_config.NumberColumn(format="%.2f"),
                    "Ganho %":     st.column_config.NumberColumn(format="%.2f%%"),
                    "Ganho Fin.":  st.column_config.NumberColumn(format="R$ %.0f"),
                }
            )

# ── MOMENTUM
with tab7:
    render_momentum_score(supabase_client=supabase)

# ── DELTA 1
with tab8:
    if df_exp_d1.empty:
        st.info("Aguardando dados Delta 1...")
    else:
        # Tabela de risco (sem retorno) usando db_net_gross_delta_1
        if not df_ng_d1.empty:
            st.markdown("<div class='st'>Medidas de risco — exposição Delta 1</div>", unsafe_allow_html=True)
            ng = df_ng_d1[df_ng_d1["fundo"].isin(FUNDOS_ORDEM)].copy()
            ng["_ord"] = ng["fundo"].map({f: i for i, f in enumerate(FUNDOS_ORDEM)})
            ng = ng.sort_values("_ord").drop(columns="_ord")

            cols_ng = ["fundo","net","gross","exp_ind","beta_ajustado","vol_ex_ante","te_ex_ante","bvar","cvar"]
            cols_ng = [c for c in cols_ng if c in ng.columns]
            labels  = {"fundo":"Fundo","net":"Net","gross":"Gross","exp_ind":"% Índice",
                       "beta_ajustado":"Beta","vol_ex_ante":"Vol","te_ex_ante":"TE","bvar":"BVaR","cvar":"CVaR"}

            html = '<table style="width:100%;border-collapse:collapse;font-size:.84rem;">'
            html += '<thead><tr style="background:#0F172A">'
            for c in cols_ng:
                html += f'<th style="text-align:left;padding:8px 12px;border-bottom:2px solid #1E3A5F;color:#94A3B8;font-weight:700;font-size:.7rem;letter-spacing:.07em;text-transform:uppercase">{labels.get(c,c)}</th>'
            html += "</tr></thead><tbody>"

            def cor_val_d1(v):
                try:
                    n = float(v.replace("%",""))
                    if n > 0: return "color:#34D399;font-weight:500"
                    if n < 0: return "color:#FB7185;font-weight:500"
                except: pass
                return "color:#E2E8F0;font-weight:400"

            for i_row, (_, r) in enumerate(ng.iterrows()):
                bg = "#111827" if i_row % 2 == 0 else "#0F172A"
                vals = {"fundo": r["fundo"]}
                for c in cols_ng[1:]:
                    vals[c] = pct(r.get(c)) if c != "beta_ajustado" else f"{r.get('beta_ajustado',0)*100:.1f}%"
                html += f'<tr style="background:{bg}">'
                for i_col, c in enumerate(cols_ng):
                    v = vals[c]
                    base = "padding:9px 12px;border-bottom:1px solid #0F172A;"
                    style = base + ("color:#CBD5E1;font-weight:700;" if i_col == 0 else cor_val_d1(v) + ";")
                    html += f'<td style="{style}">{v}</td>'
                html += "</tr>"
            html += "</tbody></table>"
            st.markdown(html, unsafe_allow_html=True)

        # Filtros
        c_sel, c_busca = st.columns([2, 3])
        with c_sel:
            idx_lso1 = FUNDOS_ORDEM.index("LSO1") if "LSO1" in FUNDOS_ORDEM else 0
            fundo_d1 = st.selectbox("Fundo", FUNDOS_DASHBOARD, index=idx_lso1, key="fundo_d1")
        with c_busca:
            busca_d1 = st.text_input("Buscar ativo", placeholder="PETR, AZZA...", key="busca_d1")

        exp_d1 = df_exp_d1[df_exp_d1["fundo"] == fundo_d1].copy()
        if busca_d1:
            exp_d1 = exp_d1[exp_d1["ativo_par"].str.contains(busca_d1.upper(), na=False) |
                            exp_d1["codigo_ativo"].str.contains(busca_d1.upper(), na=False)]

        # agrupa por ativo_par, filtra exposure_net != 0
        exp_par_d1 = (exp_d1.groupby(["ativo_par","subsetor"]).agg(
            exposure_cash=("exposure_cash","sum"),
            exposure_opcao=("exposure_opcao","sum"),
            exposure_net=("exposure_net","sum"),
            beta_ajustado=("beta_ajustado","sum"),
        ).reset_index())
        exp_par_d1 = exp_par_d1[exp_par_d1["exposure_net"] != 0]
        exp_par_d1 = exp_par_d1.sort_values("exposure_net", ascending=False)

        c1, c2 = st.columns([1, 1])
        with c1:
            st.markdown("<div class='st'>Por ativo par</div>", unsafe_allow_html=True)
            t = exp_par_d1[["ativo_par","subsetor","exposure_cash","exposure_opcao","exposure_net","beta_ajustado"]].copy()
            t.columns = ["Par","Setor","Cash","Opção","Net","Beta"]
            t["Cash"]  = t["Cash"]  * 100
            t["Opção"] = t["Opção"] * 100
            t["Net"]   = t["Net"]   * 100
            t["Beta"]  = t["Beta"]  * 100
            st.dataframe(
                t.set_index("Par"), use_container_width=True, height=680,
                column_config={
                    "Cash":  st.column_config.NumberColumn(format="%.2f%%"),
                    "Opção": st.column_config.NumberColumn(format="%.2f%%"),
                    "Net":   st.column_config.NumberColumn(format="%.2f%%"),
                    "Beta":  st.column_config.NumberColumn(format="%.1f%%"),
                }
            )

        with c2:
            st.markdown("<div class='st'>Por setor</div>", unsafe_allow_html=True)
            sa = exp_par_d1.groupby("subsetor")["exposure_net"].sum().reset_index().sort_values("exposure_net")
            cores = ["#34D399" if v >= 0 else "#FB7185" for v in sa["exposure_net"]]
            fig = go.Figure(go.Bar(
                y=sa["subsetor"], x=sa["exposure_net"] * 100,
                orientation="h", marker_color=cores,
                text=[f"{v*100:.1f}%" for v in sa["exposure_net"]],
                textposition="outside", textfont=dict(size=10, color="#94A3B8"),
            ))
            fig.update_layout(**{**PL, "height": 340,
                "xaxis": dict(gridcolor="#1E293B", ticksuffix="%", zerolinecolor="#334155"),
                "yaxis": dict(gridcolor="rgba(0,0,0,0)", tickfont=dict(size=10)),
                "margin": dict(l=0, r=60, t=10, b=0),
            })
            st.plotly_chart(fig, use_container_width=True)

            # Exposição por opções por ativo par
            op_exp = exp_par_d1[exp_par_d1["exposure_opcao"] != 0].copy()
            if not op_exp.empty:
                st.markdown("<div class='st'>Exposição por opções</div>", unsafe_allow_html=True)
                op_exp = op_exp.sort_values("exposure_opcao")
                cores_op = ["#34D399" if v >= 0 else "#FB7185" for v in op_exp["exposure_opcao"]]
                fig_op = go.Figure(go.Bar(
                    y=op_exp["ativo_par"], x=op_exp["exposure_opcao"] * 100,
                    orientation="h", marker_color=cores_op,
                    text=[f"{v*100:.1f}%" for v in op_exp["exposure_opcao"]],
                    textposition="outside", textfont=dict(size=10, color="#94A3B8"),
                ))
                fig_op.update_layout(**{**PL, "height": 280,
                    "xaxis": dict(gridcolor="#1E293B", ticksuffix="%", zerolinecolor="#334155"),
                    "yaxis": dict(gridcolor="rgba(0,0,0,0)", tickfont=dict(size=10)),
                    "margin": dict(l=0, r=60, t=10, b=0),
                })
                st.plotly_chart(fig_op, use_container_width=True)

# ── STRESS −5% / +5%
with tab9:
    render_stress(-0.05, "m5")

with tab10:
    render_stress(0.05, "p5")
