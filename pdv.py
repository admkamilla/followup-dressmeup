"""PDV de acessórios · DRESS ME UP Goiânia

Aba do app de follow-up. As vendedoras vendem e consultam o estoque;
só a Kami cadastra peças, ajusta estoque e vê custos, comissões e etiquetas.
"""
import base64
import io
import json
from datetime import date, datetime, timezone
from zoneinfo import ZoneInfo

import streamlit as st

FUSO = ZoneInfo("America/Sao_Paulo")
CATEGORIAS = ["Brinco", "Colar", "Pulseira", "Anel", "Bolsa", "Cabelo", "Cinto", "Xale", "Outro"]
PAGAMENTOS = ["Pix", "Débito", "Crédito", "Dinheiro"]
MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro",
         "novembro", "dezembro"]

CSS = """
<style>
.st-key-pdv_aba [role="radiogroup"]{display:inline-flex!important;gap:4px!important;background:#fff;border:1px solid var(--linha);
 border-radius:10px;padding:4px;width:auto;flex-wrap:wrap}
.st-key-pdv_aba [data-testid="stRadio"] [role="radiogroup"] label{display:flex!important;align-items:center;justify-content:center;
 border-radius:7px;padding:6px 16px!important;margin:0!important;cursor:pointer;width:auto!important;min-width:max-content;white-space:nowrap}
.st-key-pdv_aba label>div:first-child{display:none!important}
.st-key-pdv_aba label input{position:absolute;opacity:0;width:0;height:0}
.st-key-pdv_aba label>div:last-child{padding:0!important;margin:0!important}
.st-key-pdv_aba label p{font-size:13px!important;font-weight:600;color:var(--cinza2);margin:0;text-align:center}
.st-key-pdv_aba label:has(input:checked){background:var(--bege2);box-shadow:0 0 0 1px var(--tinta)}
.st-key-pdv_aba label:has(input:checked) p{color:var(--tinta)!important}
[class*="st-key-pdvpeca_"]{background:#fff;border:1px solid var(--linha)!important;border-radius:10px;padding:10px 12px}
/* o Streamlit fixa a largura de cada item em pixels; dentro dos quadros com margem interna, tudo segue a largura do quadro */
[class*="st-key-pdvpeca_"],.st-key-pdv_carrinho,.st-key-pdv_painel{box-sizing:border-box!important;width:100%!important;max-width:100%!important}
[class*="st-key-pdvpeca_"] [data-testid="stElementContainer"],.st-key-pdv_carrinho [data-testid="stElementContainer"],.st-key-pdv_painel [data-testid="stElementContainer"],
[class*="st-key-pdvpeca_"] [data-testid="stVerticalBlock"],.st-key-pdv_carrinho [data-testid="stVerticalBlock"],.st-key-pdv_painel [data-testid="stVerticalBlock"],
.st-key-pdv_carrinho [data-testid="stHorizontalBlock"],.st-key-pdv_painel [data-testid="stHorizontalBlock"],
.st-key-pdv_carrinho [data-testid="stForm"],.st-key-pdv_painel [data-testid="stForm"]{width:100%!important;max-width:100%!important;box-sizing:border-box}
[class*="st-key-pdvpeca_"] .stButton,[class*="st-key-pdvpeca_"] .stButton button,.st-key-pdv_carrinho .stButton,.st-key-pdv_carrinho .stButton button,
.st-key-pdv_carrinho [data-baseweb="select"],.st-key-pdv_carrinho [data-testid="stSelectbox"],.st-key-pdv_carrinho [data-testid="stTextInput"]{width:100%!important;max-width:100%!important}
[class*="st-key-pdvpeca_"] div,.st-key-pdv_carrinho div,.st-key-pdv_painel div{max-width:100%!important;box-sizing:border-box}
[class*="st-key-pdvpeca_"] [data-testid="stMarkdown"],[class*="st-key-pdvpeca_"] [data-testid="stMarkdownContainer"],
.st-key-pdv_carrinho [data-testid="stMarkdown"],.st-key-pdv_carrinho [data-testid="stMarkdownContainer"],
[class*="st-key-pdvpeca_"] [data-testid="stImage"],[class*="st-key-pdvpeca_"] [data-testid="stImage"] img,
[class*="st-key-pdvpeca_"] [data-testid="stImageContainer"]{width:100%!important;max-width:100%!important}
.pdv-nome{overflow-wrap:anywhere}
[class*="st-key-pdvpeca_"] .pdv-nome{min-height:2.6em}
[class*="st-key-pdvm_"] button,[class*="st-key-pdvp_"] button{padding:0!important;min-height:2.2rem}
[class*="st-key-pdvpeca_"] img{border-radius:6px;aspect-ratio:1;object-fit:cover}
.st-key-pdv_carrinho,.st-key-pdv_painel{background:#fff;border:1px solid var(--linha);border-radius:10px;padding:14px 18px}
.pdv-nome{font-size:14px;font-weight:600;color:var(--tinta);margin:0;line-height:1.3}
.pdv-meta{font-size:12px;color:var(--cinza);margin:0}
.pdv-preco{font-size:15px;font-weight:700;color:var(--tinta);margin:2px 0 4px}
.pdv-total{display:flex;justify-content:space-between;align-items:baseline;margin:8px 0}
.pdv-total b{font-size:28px;color:var(--tinta)}
.pdv-total span{color:var(--cinza2)}
</style>
"""


# ---------- utilidades ----------
def brl(c):
    s = f"{(c or 0) / 100:,.2f}"
    return "R$ " + s.replace(",", "X").replace(".", ",").replace("X", ".")


def centavos(txt):
    """'1.234,56' ou '1234.56' -> 123456. Vazio = 0. Inválido = None."""
    s = str(txt or "").strip().replace("R$", "").replace(" ", "")
    if not s:
        return 0
    if "," in s:
        s = s.replace(".", "").replace(",", ".")
    try:
        v = round(float(s) * 100)
    except ValueError:
        return None
    return v if v >= 0 else None


def editavel(c):
    return f"{(c or 0) / 100:.2f}".replace(".", ",")


def local(iso):
    try:
        return datetime.fromisoformat(str(iso).replace("Z", "+00:00")).astimezone(FUSO)
    except Exception:
        return None


def data_txt(iso):
    d = local(iso)
    return d.strftime("%d/%m/%Y %H:%M") if d else ""


def erro_txt(e):
    m = getattr(e, "message", None) or str(e)
    return m if m and len(m) < 200 and "{" not in m else "Não foi possível concluir. Tente de novo."


def _run(sb, fn):
    """Executa uma consulta; se a sessão tiver expirado, renova uma vez e repete."""
    try:
        return fn()
    except Exception as e:
        if "JWT" not in str(e) and "401" not in str(e):
            raise
        sb.auth.refresh_session()
        return fn()


# ---------- dados ----------
def carregar_pecas(sb):
    pecas = _run(sb, lambda: sb.table("pdv_pecas").select("*").execute().data) or []
    est = {r["codigo"]: r["qtd"] for r in (_run(sb, lambda: sb.table("pdv_estoque").select("codigo,qtd").execute().data) or [])}
    for p in pecas:
        p["qtd"] = int(est.get(p["codigo"], 0) or 0)
        p["preco"] = int(p.get("preco") or 0)
        p["minimo"] = int(p.get("minimo") or 0)
    return sorted(pecas, key=lambda p: p["codigo"])


def carregar_custos(sb):
    return {r["codigo"]: int(r["custo"] or 0) for r in
            (_run(sb, lambda: sb.table("pdv_custos").select("codigo,custo").execute().data) or [])}


def fotos(sb):
    """Fotos em base64, guardadas na sessão; só busca as que mudaram."""
    cache = st.session_state.setdefault("pdv_fotos", {})
    meta = _run(sb, lambda: sb.table("pdv_fotos").select("codigo,atualizado").execute().data) or []
    vivos = {m["codigo"] for m in meta}
    for cod in [c for c in cache if c not in vivos]:
        cache.pop(cod, None)
    faltam = [m["codigo"] for m in meta if cache.get(m["codigo"], (None,))[0] != m["atualizado"]]
    for i in range(0, len(faltam), 8):
        lote = faltam[i:i + 8]
        for r in _run(sb, lambda: sb.table("pdv_fotos").select("codigo,b64,atualizado").in_("codigo", lote).execute().data) or []:
            cache[r["codigo"]] = (r["atualizado"], r["b64"])
    return {c: v[1] for c, v in cache.items()}


def foto_bytes(b64):
    try:
        return base64.b64decode(b64)
    except Exception:
        return None


def reduzir_foto(arquivo, lado=600):
    from PIL import Image, ImageOps
    im = Image.open(arquivo)
    im = ImageOps.exif_transpose(im).convert("RGB")
    im.thumbnail((lado, lado))
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=80, optimize=True)
    return base64.b64encode(buf.getvalue()).decode()


def meses_opcoes(n=12):
    hoje = datetime.now(FUSO).date()
    a, m, out = hoje.year, hoje.month, []
    for _ in range(n):
        out.append((a, m))
        m -= 1
        if m == 0:
            a, m = a - 1, 12
    return out


def carregar_vendas(sb, ano, mes):
    ini = datetime(ano, mes, 1, tzinfo=FUSO)
    fim = datetime(ano + (mes == 12), mes % 12 + 1, 1, tzinfo=FUSO)
    a, b = ini.astimezone(timezone.utc).isoformat(), fim.astimezone(timezone.utc).isoformat()
    return _run(sb, lambda: sb.table("pdv_vendas").select("*, pdv_venda_itens(*)").gte("criado", a).lt("criado", b)
                .order("criado", desc=True).execute().data) or []


def situacao(p):
    if not p.get("ativo", True):
        return "Inativa"
    if p["qtd"] <= 0:
        return "Zerado"
    if p["qtd"] <= p["minimo"]:
        return "Acabando"
    return "OK"


# ---------- tela principal ----------
def tela_pdv(sb, nome, gestora):
    ss = st.session_state
    st.markdown(CSS, unsafe_allow_html=True)
    if "pdv_admin" not in ss:
        try:
            ss.pdv_admin = bool(_run(sb, lambda: sb.rpc("pdv_eh_admin", {}).execute().data))
        except Exception:
            ss.pdv_admin = False
    admin = ss.pdv_admin
    abas = ["Vender", "Estoque", "Vendas"] + (["Peças", "Comissões", "Etiquetas"] if admin else [])
    aba = st.radio("PDV", abas, horizontal=True, label_visibility="collapsed", key="pdv_aba")
    if ss.get("pdv_msg"):
        st.success(ss.pop("pdv_msg"))
    try:
        pecas = carregar_pecas(sb)
    except Exception:
        st.error("Não consegui carregar as peças. Confira a internet e tente de novo.")
        return
    if aba == "Vender":
        tela_vender(sb, nome, gestora or admin, pecas)
    elif aba == "Estoque":
        tela_estoque(sb, pecas, admin)
    elif aba == "Vendas":
        tela_vendas(sb, gestora, admin, pecas)
    elif aba == "Peças":
        tela_pecas(sb, pecas)
    elif aba == "Comissões":
        tela_comissoes(sb)
    else:
        tela_etiquetas(pecas)


# ---------- vender ----------
def tela_vender(sb, nome, escolhe_vendedora, pecas):
    ss = st.session_state
    cart = ss.setdefault("pdv_cart", {})
    n = ss.setdefault("pdv_n", 0)  # muda a cada venda para limpar os campos
    ativos = sorted([p for p in pecas if p.get("ativo", True)], key=lambda p: p["nome"].lower())
    por_cod = {p["codigo"]: p for p in ativos}
    for cod in [c for c in cart if c not in por_cod]:
        cart.pop(cod)

    def adicionar(cod):
        p = por_cod.get(cod)
        if not p:
            return
        if cart.get(cod, 0) >= p["qtd"]:
            ss.pdv_aviso = f"Sem mais unidades de {p['nome']} em estoque."
            return
        cart[cod] = cart.get(cod, 0) + 1

    esq, dir_ = st.columns([1.5, 1], gap="large")
    with esq:
        st.markdown('<div class="sec">Peças</div>', unsafe_allow_html=True)
        with st.form("pdv_busca_form", clear_on_submit=True, border=False):
            a, b = st.columns([4, 1], vertical_alignment="bottom")
            q = a.text_input("Bipe a etiqueta ou digite o código ou o nome", placeholder="Ex.: AC-0012 ou riviera")
            if b.form_submit_button("Buscar", use_container_width=True):
                q = q.strip()
                exata = next((p for p in ativos if p["codigo"].lower() == q.lower()), None)
                achadas = [p for p in ativos if q.lower() in p["nome"].lower()] if q else []
                if exata:
                    adicionar(exata["codigo"])
                    ss.pdv_filtro = ""
                elif len(achadas) == 1:
                    adicionar(achadas[0]["codigo"])
                    ss.pdv_filtro = ""
                else:
                    ss.pdv_filtro = q
                    if q and not achadas:
                        ss.pdv_aviso = f"Nada encontrado para “{q}”."
                st.rerun()
        if ss.get("pdv_aviso"):
            st.warning(ss.pop("pdv_aviso"))
        filtro = (ss.get("pdv_filtro") or "").lower()
        if filtro:
            c1, c2 = st.columns([4, 1], vertical_alignment="center")
            c1.caption(f"Mostrando peças com “{filtro}”.")
            if c2.button("Ver todas", key="pdv_limpa", use_container_width=True):
                ss.pdv_filtro = ""
                st.rerun()
        lista = [p for p in ativos if not filtro or filtro in p["nome"].lower() or filtro in p["codigo"].lower()]
        if not ativos:
            st.info("Nenhuma peça cadastrada ainda.")
        ft = fotos(sb) if lista else {}
        cols = st.columns(3)
        for i, p in enumerate(lista[:60]):
            resta = p["qtd"] - cart.get(p["codigo"], 0)
            with cols[i % 3].container(key=f"pdvpeca_{p['codigo']}"):
                img = foto_bytes(ft.get(p["codigo"], "")) if ft.get(p["codigo"]) else None
                if img:
                    st.image(img, use_column_width=True)
                st.markdown(f'<p class="pdv-nome">{_esc(p["nome"])}</p><p class="pdv-meta">{p["codigo"]} · '
                            f'{(str(resta) + " em estoque") if resta > 0 else "sem estoque"}</p>'
                            f'<p class="pdv-preco">{brl(p["preco"])}</p>', unsafe_allow_html=True)
                if st.button("Adicionar", key=f"pdvadd_{p['codigo']}", disabled=resta <= 0, use_container_width=True):
                    adicionar(p["codigo"])
                    st.rerun()

    with dir_:
        st.markdown('<div class="sec">Venda atual</div>', unsafe_allow_html=True)
        with st.container(key="pdv_carrinho"):
            if not cart:
                st.caption("Bipe ou toque em uma peça para começar.")
            subtotal = 0
            for cod, qtd in list(cart.items()):
                p = por_cod[cod]
                subtotal += p["preco"] * qtd
                a, b, c, d = st.columns([5, 1, 1, 2.2], vertical_alignment="center")
                a.markdown(f'<p class="pdv-nome">{_esc(p["nome"])}</p><p class="pdv-meta">{cod} · {qtd} × {brl(p["preco"])}</p>',
                           unsafe_allow_html=True)
                if b.button("−", key=f"pdvm_{cod}", use_container_width=True):
                    if qtd <= 1:
                        cart.pop(cod)
                    else:
                        cart[cod] = qtd - 1
                    st.rerun()
                if c.button("＋", key=f"pdvp_{cod}", use_container_width=True):
                    adicionar(cod)
                    st.rerun()
                d.markdown(f'<p class="pdv-preco" style="text-align:right">{brl(p["preco"] * qtd)}</p>', unsafe_allow_html=True)

            if escolhe_vendedora:
                try:
                    nomes = _run(sb, lambda: sb.rpc("pdv_vendedoras", {}).execute().data) or []
                except Exception:
                    nomes = []
                vendedora = st.selectbox("Vendedora", [""] + list(nomes), key=f"pdv_vend_{n}",
                                         format_func=lambda v: v or "Escolha")
            else:
                vendedora = nome
                st.markdown(f'<p class="pdv-meta" style="margin:6px 0 8px">Vendedora: <b>{_esc(nome)}</b></p>', unsafe_allow_html=True)
            a, b = st.columns(2)
            pagamento = a.selectbox("Pagamento", PAGAMENTOS, key=f"pdv_pag_{n}")
            parcelas = b.selectbox("Parcelas", list(range(1, 7)), key=f"pdv_parc_{n}", format_func=lambda v: f"{v}x",
                                   disabled=pagamento != "Crédito")
            a, b = st.columns(2)
            desc_txt = a.text_input("Desconto (R$)", key=f"pdv_desc_{n}", placeholder="0,00")
            cliente = b.text_input("Cliente ou nº do contrato *", key=f"pdv_cli_{n}", placeholder="Obrigatório")
            desconto = centavos(desc_txt)
            total = subtotal - (desconto or 0)
            st.markdown(f'<div class="pdv-total"><span>Total</span><b>{brl(max(0, total))}</b></div>', unsafe_allow_html=True)
            if st.button("Finalizar venda", key="pdv_ok", type="primary", use_container_width=True, disabled=not cart):
                if escolhe_vendedora and not vendedora:
                    st.error("Escolha a vendedora.")
                elif len(cliente.strip()) < 2:
                    st.error("Informe o nome da cliente ou o nº do contrato.")
                elif desconto is None or desconto > subtotal:
                    st.error("Confira o desconto.")
                else:
                    try:
                        itens = [{"codigo": c, "qtd": q} for c, q in cart.items()]
                        num = _run(sb, lambda: sb.rpc("pdv_registrar_venda", {
                            "p_itens": itens, "p_vendedora": vendedora, "p_pagamento": pagamento,
                            "p_parcelas": int(parcelas), "p_desconto": int(desconto), "p_cliente": cliente}).execute().data)
                        ss.pdv_cart = {}
                        ss.pdv_n = n + 1
                        ss.pdv_filtro = ""
                        ss.pdv_msg = f"Venda nº {num} registrada: {brl(total)}."
                        st.rerun()
                    except Exception as e:
                        st.error(erro_txt(e))


def _esc(t):
    return str(t or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


# ---------- estoque ----------
def tela_estoque(sb, pecas, admin):
    lista = [p for p in pecas if admin or p.get("ativo", True)]
    ativos = [p for p in lista if p.get("ativo", True)]
    un = sum(p["qtd"] for p in ativos)
    repor = sum(1 for p in ativos if p["qtd"] <= p["minimo"])
    st.markdown(f'<div class="sec">Estoque <span>{len(ativos)} peças · {un} unidades'
                f'{" · " + str(repor) + " para repor" if repor else ""}</span></div>', unsafe_allow_html=True)
    if not lista:
        st.info("Nenhuma peça cadastrada ainda.")
        return
    ft = fotos(sb)
    custos = carregar_custos(sb) if admin else {}
    linhas = []
    for p in lista:
        l = {"Foto": ("data:image/jpeg;base64," + ft[p["codigo"]]) if ft.get(p["codigo"]) else None,
             "Código": p["codigo"], "Peça": p["nome"], "Categoria": p.get("categoria") or "", "Preço": brl(p["preco"])}
        if admin:
            l["Custo"] = brl(custos.get(p["codigo"], 0))
        l["Estoque"] = p["qtd"]
        l["Situação"] = situacao(p)
        linhas.append(l)
    st.dataframe(linhas, hide_index=True, use_container_width=True,
                 column_config={"Foto": st.column_config.ImageColumn("Foto", width="small")})


# ---------- vendas ----------
def _escolher_mes(chave):
    ops = meses_opcoes()
    return st.selectbox("Mês", ops, key=chave, format_func=lambda am: f"{MESES[am[1] - 1]} de {am[0]}")


def comissoes_do_mes(vendas, pcts):
    ok = [v for v in vendas if not v.get("cancelada")]
    nomes = list(pcts) + sorted({v["vendedora"] for v in ok} - set(pcts))
    out = []
    for nm in nomes:
        vs = [v for v in ok if v["vendedora"] == nm]
        tot = sum(v["total"] for v in vs)
        pct = float(pcts.get(nm, 0) or 0)
        out.append({"nome": nm, "vendas": len(vs), "total": tot, "pct": pct, "com": round(tot * pct / 100)})
    return out


def tela_vendas(sb, gestora, admin, pecas):
    todas = gestora or admin
    a, _ = st.columns([1, 3])
    with a:
        ano, mes = _escolher_mes("pdv_mes")
    try:
        vendas = carregar_vendas(sb, ano, mes)
    except Exception:
        st.error("Não consegui carregar as vendas.")
        return
    ok = [v for v in vendas if not v.get("cancelada")]
    tot = sum(v["total"] for v in ok)
    pcs = sum(i["qtd"] for v in ok for i in v.get("pdv_venda_itens") or [])
    st.markdown(f'<div class="sec">{"Vendas do mês" if todas else "Minhas vendas do mês"}</div>', unsafe_allow_html=True)
    c = st.columns(4)
    c[0].metric("Faturamento", brl(tot))
    c[1].metric("Vendas", len(ok))
    c[2].metric("Peças vendidas", pcs)
    c[3].metric("Ticket médio", brl(round(tot / len(ok)) if ok else 0))
    if not vendas:
        st.info("Nenhuma venda neste mês.")
    else:
        st.dataframe([{
            "Nº": v["id"], "Data": data_txt(v["criado"]), "Vendedora": v["vendedora"],
            "Peças": ", ".join(f'{i["qtd"]}× {i["nome"]}' for i in v.get("pdv_venda_itens") or []),
            "Cliente": v.get("cliente") or "",
            "Pagamento": v["pagamento"] + (f' {v["parcelas"]}x' if (v.get("parcelas") or 1) > 1 else ""),
            "Total": brl(v["total"]),
            "Situação": "Cancelada" if v.get("cancelada") else "OK"} for v in vendas],
            hide_index=True, use_container_width=True)
    if ok:
        with st.expander("Cancelar uma venda"):
            st.caption("A venda fica registrada como cancelada, com o seu nome e o motivo, e as peças voltam para o estoque.")
            alvo = st.selectbox("Venda", ok, key="pdv_canc_id", format_func=lambda v: f'Nº {v["id"]} · {data_txt(v["criado"])} · '
                                                                                        f'{v["vendedora"]} · {brl(v["total"])}')
            motivo = st.text_input("Motivo", key="pdv_canc_motivo")
            if st.button("Cancelar esta venda", key="pdv_canc_ok"):
                if not motivo.strip():
                    st.error("Escreva o motivo.")
                else:
                    try:
                        _run(sb, lambda: sb.rpc("pdv_cancelar_venda", {"p_id": alvo["id"], "p_motivo": motivo}).execute())
                        st.session_state.pdv_msg = f'Venda nº {alvo["id"]} cancelada.'
                        st.rerun()
                    except Exception as e:
                        st.error(erro_txt(e))
    if admin:
        try:
            xls = excel_relatorio(sb, vendas, pecas, ano, mes)
            st.download_button("Baixar relatório em Excel", xls, file_name=f"Acessorios_DressMeUp_{ano}-{mes:02d}.xlsx",
                               mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", key="pdv_xls")
        except Exception:
            st.caption("Não consegui montar o Excel agora.")


def excel_relatorio(sb, vendas, pecas, ano, mes):
    from openpyxl import Workbook
    from openpyxl.styles import Font
    vendas = list(reversed(vendas))
    ok = [v for v in vendas if not v.get("cancelada")]
    tot = sum(v["total"] for v in ok)
    custos = carregar_custos(sb)
    pcts = {r["nome"]: r["pct"] for r in (sb.table("pdv_comissoes").select("*").execute().data or [])}
    wb = Workbook()

    def aba(ws, linhas, negrito=(1,)):
        for l in linhas:
            ws.append(l)
        for n in negrito:
            for cel in ws[n]:
                cel.font = Font(bold=True)
        for col in ws.columns:
            ws.column_dimensions[col[0].column_letter].width = 20

    r = lambda c: round((c or 0) / 100, 2)
    res = [["DRESS ME UP · Vendas de acessórios"], ["Mês", f"{mes:02d}/{ano}"], [], ["Faturamento", r(tot)], ["Vendas", len(ok)],
           ["Ticket médio", r(tot / len(ok)) if ok else 0], ["Vendas canceladas", len(vendas) - len(ok)], [],
           ["Forma de pagamento", "Total"]]
    for f in PAGAMENTOS:
        res.append([f, r(sum(v["total"] for v in ok if v["pagamento"] == f))])
    aba(wb.active, res, negrito=(1, 9))
    wb.active.title = "Resumo"
    aba(wb.create_sheet("Vendas"), [["Nº", "Data", "Vendedora", "Cliente/contrato", "Pagamento", "Parcelas", "Subtotal", "Desconto",
                                     "Total", "Situação", "Cancelada por", "Motivo"]] + [
        [v["id"], data_txt(v["criado"]), v["vendedora"], v.get("cliente") or "", v["pagamento"], v.get("parcelas") or 1,
         r(v["subtotal"]), r(v["desconto"]), r(v["total"]), "Cancelada" if v.get("cancelada") else "OK",
         (v.get("cancel_por") or "").split("@")[0], v.get("cancel_motivo") or ""] for v in vendas])
    aba(wb.create_sheet("Peças vendidas"), [["Nº venda", "Data", "Vendedora", "Código", "Peça", "Categoria", "Qtd", "Preço unit.",
                                             "Total", "Custo unit. atual"]] + [
        [v["id"], data_txt(v["criado"]), v["vendedora"], i["codigo"], i["nome"], i.get("categoria") or "", i["qtd"], r(i["preco"]),
         r(i["preco"] * i["qtd"]), r(custos.get(i["codigo"], 0))] for v in ok for i in v.get("pdv_venda_itens") or []])
    aba(wb.create_sheet("Comissões"), [["Vendedora", "Vendas", "Total vendido", "%", "Comissão"]] + [
        [c["nome"], c["vendas"], r(c["total"]), c["pct"], r(c["com"])] for c in comissoes_do_mes(vendas, pcts)])
    aba(wb.create_sheet("Estoque"), [["Código", "Peça", "Categoria", "Preço", "Custo", "Estoque", "Avisar com", "Situação"]] + [
        [p["codigo"], p["nome"], p.get("categoria") or "", r(p["preco"]), r(custos.get(p["codigo"], 0)), p["qtd"], p["minimo"],
         situacao(p)] for p in pecas])
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


# ---------- peças (só admin) ----------
def tela_pecas(sb, pecas):
    ss = st.session_state
    custos = carregar_custos(sb)
    ft = fotos(sb)
    por_cod = {p["codigo"]: p for p in pecas}
    st.markdown('<div class="sec">Cadastro de peças <span>só você vê esta tela</span></div>', unsafe_allow_html=True)
    ops = [""] + [p["codigo"] for p in sorted(pecas, key=lambda p: p["codigo"], reverse=True)]
    sel = st.selectbox("Peça", ops, key="pdv_peca_sel",
                       format_func=lambda c: "Nova peça" if not c else f'{c} · {por_cod[c]["nome"]}')
    p = por_cod.get(sel)
    with st.container(key="pdv_painel"):
        with st.form(f"pdv_form_{sel or 'nova'}_{ss.get('pdv_fn', 0)}", border=False):
            a, b = st.columns([2, 1])
            nome = a.text_input("Nome da peça", value=p["nome"] if p else "", placeholder="Ex.: Brinco gota cristal dourado")
            cat_atual = (p.get("categoria") if p else None) or "Brinco"
            cats = CATEGORIAS if cat_atual in CATEGORIAS else CATEGORIAS + [cat_atual]
            categoria = b.selectbox("Categoria", cats, index=cats.index(cat_atual))
            a, b, c, d = st.columns(4)
            preco_txt = a.text_input("Preço de venda (R$)", value=editavel(p["preco"]) if p else "", placeholder="0,00")
            custo_txt = b.text_input("Custo (R$)", value=editavel(custos.get(sel, 0)) if p else "", placeholder="0,00")
            estoque = c.number_input("Em estoque", min_value=0, step=1, value=p["qtd"] if p else 0)
            minimo = d.number_input("Avisar com", min_value=0, step=1, value=p["minimo"] if p else 0)
            a, b = st.columns([1, 3], vertical_alignment="center")
            if p and ft.get(sel):
                a.image(foto_bytes(ft[sel]), width=110)
            arq = b.file_uploader("Foto (opcional)", type=["jpg", "jpeg", "png", "webp"])
            tirar = b.checkbox("Remover a foto atual") if p and ft.get(sel) else False
            ativo = st.checkbox("Peça ativa (aparece para venda)", value=p.get("ativo", True) if p else True)
            if st.form_submit_button("Salvar peça", type="primary"):
                preco, custo = centavos(preco_txt), centavos(custo_txt)
                if not nome.strip():
                    st.error("Escreva o nome da peça.")
                elif not preco:
                    st.error("Confira o preço de venda.")
                elif custo is None:
                    st.error("Confira o custo.")
                else:
                    try:
                        if p:
                            cod = sel
                        else:
                            nums = [int("".join(ch for ch in x["codigo"] if ch.isdigit()) or 0) for x in pecas]
                            cod = f"AC-{(max(nums) if nums else 0) + 1:04d}"
                        linha = {"codigo": cod, "nome": nome.strip(), "categoria": categoria, "preco": preco,
                                 "minimo": int(minimo), "ativo": bool(ativo)}
                        _run(sb, lambda: sb.table("pdv_pecas").upsert(linha).execute())
                        _run(sb, lambda: sb.table("pdv_custos").upsert({"codigo": cod, "custo": custo}).execute())
                        if not p or int(estoque) != p["qtd"]:
                            _run(sb, lambda: sb.table("pdv_estoque").upsert(
                                {"codigo": cod, "qtd": int(estoque), "atualizado": datetime.now(timezone.utc).isoformat()}).execute())
                        if arq is not None:
                            b64 = reduzir_foto(arq)
                            _run(sb, lambda: sb.table("pdv_fotos").upsert(
                                {"codigo": cod, "b64": b64, "atualizado": datetime.now(timezone.utc).isoformat()}).execute())
                        elif tirar:
                            _run(sb, lambda: sb.table("pdv_fotos").delete().eq("codigo", cod).execute())
                        ss.pdv_msg = f"Peça {cod} salva."
                        ss.pdv_fn = ss.get("pdv_fn", 0) + 1
                        st.rerun()
                    except Exception as e:
                        st.error(erro_txt(e))
    st.caption("O código (AC-0001, AC-0002…) é criado sozinho e vai na etiqueta. Para dar entrada de estoque, escolha a peça e "
               "mude o número em “Em estoque”.")
    with st.expander("Importar fotos do PDV antigo"):
        st.caption("No PDV antigo (no Claude), aba Peças e estoque, clique em “Baixar fotos para o app novo” e envie o arquivo aqui.")
        arqj = st.file_uploader("Arquivo de fotos (.json)", type=["json"], key="pdv_imp")
        if arqj is not None and st.button("Importar fotos", key="pdv_imp_ok"):
            try:
                dados = json.load(arqj)
                n = 0
                for cod, b64 in dados.items():
                    if cod in por_cod and isinstance(b64, str) and foto_bytes(b64):
                        _run(sb, lambda: sb.table("pdv_fotos").upsert(
                            {"codigo": cod, "b64": b64, "atualizado": datetime.now(timezone.utc).isoformat()}).execute())
                        n += 1
                ss.pdv_msg = f"{n} foto(s) importada(s)."
                st.rerun()
            except Exception:
                st.error("Não consegui ler esse arquivo.")


# ---------- comissões (só admin) ----------
def tela_comissoes(sb):
    a, _ = st.columns([1, 3])
    with a:
        ano, mes = _escolher_mes("pdv_mes")
    linhas_pct = _run(sb, lambda: sb.table("pdv_comissoes").select("*").order("nome").execute().data) or []
    pcts = {r["nome"]: float(r["pct"] or 0) for r in linhas_pct}
    vendas = carregar_vendas(sb, ano, mes)
    com = comissoes_do_mes(vendas, pcts)
    st.markdown(f'<div class="sec">Comissão de {MESES[mes - 1]} <span>vendas canceladas não entram</span></div>',
                unsafe_allow_html=True)
    st.dataframe([{"Vendedora": c["nome"], "Vendas": c["vendas"], "Total vendido": brl(c["total"]),
                   "%": f'{c["pct"]:g}%'.replace(".", ","), "Comissão": brl(c["com"])} for c in com]
                 + [{"Vendedora": "Total", "Vendas": sum(c["vendas"] for c in com), "Total vendido": brl(sum(c["total"] for c in com)),
                     "%": "", "Comissão": brl(sum(c["com"] for c in com))}], hide_index=True, use_container_width=True)
    st.markdown('<div class="sec">Percentual de cada vendedora</div>', unsafe_allow_html=True)
    try:
        nomes = _run(sb, lambda: sb.rpc("pdv_vendedoras", {}).execute().data) or []
    except Exception:
        nomes = []
    base = [{"Vendedora": nm, "Comissão (%)": pcts.get(nm, 0.0)} for nm in sorted(set(nomes) | set(pcts))]
    ed = st.data_editor(base, hide_index=True, key="pdv_pct", disabled=["Vendedora"],
                        column_config={"Comissão (%)": st.column_config.NumberColumn(min_value=0.0, max_value=100.0, step=0.5,
                                                                                    format="%.1f")})
    if st.button("Salvar percentuais", key="pdv_pct_ok", type="primary"):
        try:
            for l in ed:
                v = float(l["Comissão (%)"] or 0)
                _run(sb, lambda: sb.table("pdv_comissoes").upsert({"nome": l["Vendedora"], "pct": v}).execute())
            st.session_state.pdv_msg = "Percentuais salvos."
            st.rerun()
        except Exception as e:
            st.error(erro_txt(e))


# ---------- etiquetas (só admin) ----------
def _latin(t):
    return str(t or "").encode("latin-1", "replace").decode("latin-1")


def _quebrar(pdf, texto, largura, max_linhas=2):
    linhas, atual = [], ""
    for palavra in _latin(texto).split():
        teste = (atual + " " + palavra).strip()
        if pdf.get_string_width(teste) <= largura or not atual:
            atual = teste
        else:
            linhas.append(atual)
            atual = palavra
    if atual:
        linhas.append(atual)
    return linhas[:max_linhas]


def _etiqueta(pdf, w, h, f, lado, p, y0):
    import qrcode
    x0 = 0 if lado == "dir" else w - 2 * f
    qs = min(h - 3.5, f * 0.4)
    qx, qy = x0 + 2, y0 + (h - qs) / 2
    qr = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M, border=0, box_size=1)
    qr.add_data(p["codigo"])
    qr.make(fit=True)
    m = qr.modules
    c = qs / len(m)
    pdf.set_fill_color(0, 0, 0)
    for r, linha in enumerate(m):
        for k, preto in enumerate(linha):
            if preto:
                pdf.rect(qx + k * c, qy + r * c, c + 0.02, c + 0.02, style="F")
    pdf.set_text_color(0, 0, 0)
    pdf.set_font("Helvetica", "B", 6.5)
    pdf.text(qx + qs + 1.5, y0 + h / 2 + 0.9, _latin(p["codigo"]))
    bx, bw = x0 + f + 1.5, f - 3
    pdf.set_font("Helvetica", "B", 6)
    linhas = _quebrar(pdf, p["nome"], bw)
    ty = y0 + (4.1 if len(linhas) > 1 else 5)
    for l in linhas:
        pdf.text(bx, ty, l)
        ty += 2.3
    pdf.set_font("Helvetica", "B", 8)
    pdf.text(bx, min(y0 + h - 2.3, ty + 2.6), _latin(brl(p["preco"])))


def pdf_etiquetas(fila, w=95.0, h=12.0, f=30.0, g=3.2, pw=95.0, ph=147.0, lado="dir"):
    """Etiqueta de joia com rabicho: várias por página, uma embaixo da outra."""
    from fpdf import FPDF
    n = max(1, int((ph + g + 2) // (h + g)))
    lw = min(w, pw)
    pdf = FPDF(orientation="portrait", unit="mm", format=(pw, ph))
    pdf.set_auto_page_break(False)
    pdf.set_margins(0, 0, 0)
    for i, p in enumerate(fila):
        k = i % n
        if k == 0:
            pdf.add_page()
        _etiqueta(pdf, lw, h, f, lado, p, k * (h + g))
    return bytes(pdf.output()), n


def tela_etiquetas(pecas):
    ss = st.session_state
    ativos = sorted([p for p in pecas if p.get("ativo", True)], key=lambda p: (str(p.get("criado") or ""), p["codigo"]), reverse=True)
    st.markdown('<div class="sec">Etiquetas de joia <span>da peça cadastrada por último para a mais antiga</span></div>',
                unsafe_allow_html=True)
    if not ativos:
        st.info("Cadastre as peças primeiro.")
        return
    modo = ss.setdefault("pdv_etq_modo", "zero")
    a, b, _ = st.columns([1.4, 1, 3])
    if a.button("Uma por unidade em estoque", key="pdv_etq_est", use_container_width=True):
        ss.pdv_etq_modo, ss.pdv_etq_n = "estoque", ss.get("pdv_etq_n", 0) + 1
        st.rerun()
    if b.button("Zerar tudo", key="pdv_etq_zero", use_container_width=True):
        ss.pdv_etq_modo, ss.pdv_etq_n = "zero", ss.get("pdv_etq_n", 0) + 1
        st.rerun()
    base = [{"Código": p["codigo"], "Peça": p["nome"], "Estoque": p["qtd"], "Etiquetas": p["qtd"] if modo == "estoque" else 0}
            for p in ativos]
    ed = st.data_editor(base, hide_index=True, use_container_width=True, key=f"pdv_etq_{ss.get('pdv_etq_n', 0)}",
                        disabled=["Código", "Peça", "Estoque"],
                        column_config={"Etiquetas": st.column_config.NumberColumn(min_value=0, max_value=500, step=1)})
    with st.expander("Medidas da etiqueta e do papel"):
        st.caption("Já estão no ajuste que funcionou na impressora da loja. Só mexa se trocar o rolo ou a impressora.")
        c = st.columns(4)
        w = c[0].number_input("Largura total (mm)", value=95.0, step=0.5, key="pdv_e_w")
        h = c[1].number_input("Altura (mm)", value=12.0, step=0.5, key="pdv_e_h")
        f = c[2].number_input("Largura de cada face (mm)", value=30.0, step=0.5, key="pdv_e_f")
        g = c[3].number_input("Espaço entre etiquetas (mm)", value=3.2, step=0.1, key="pdv_e_g")
        c = st.columns(4)
        pw = c[0].number_input("Papel: largura (mm)", value=95.0, step=0.5, key="pdv_e_pw")
        ph = c[1].number_input("Papel: altura (mm)", value=147.0, step=0.5, key="pdv_e_ph")
        lado = c[2].selectbox("Rabicho fica", ["dir", "esq"], key="pdv_e_lado",
                              format_func=lambda v: "à direita" if v == "dir" else "à esquerda")
    por_cod = {p["codigo"]: p for p in ativos}
    fila = [por_cod[l["Código"]] for l in ed for _ in range(int(l.get("Etiquetas") or 0)) if l["Código"] in por_cod]
    if not fila:
        st.caption("Informe quantas etiquetas de cada peça para liberar o PDF.")
        return
    if not (2 * f <= pw and h >= 8 and ph > pw):
        st.error("Confira as medidas: as duas faces precisam caber na largura e o papel precisa ser em pé.")
        return
    try:
        pdf, por_pag = pdf_etiquetas(fila, w, h, f, g, pw, ph, lado)
    except Exception:
        st.error("Não consegui montar o PDF das etiquetas.")
        return
    pags = -(-len(fila) // por_pag)
    st.download_button(f"Baixar PDF · {len(fila)} etiquetas em {pags} página(s)", pdf, key="pdv_etq_pdf", type="primary",
                       file_name=f"Etiquetas_joia_{datetime.now(FUSO):%Hh%M}.pdf", mime="application/pdf")
    st.caption("Para imprimir: caixa de diálogo do sistema (Ctrl+Shift+P), impressora LABEL, papel New_etiqueta, "
               "Portrait e Verticality -6.5.")
