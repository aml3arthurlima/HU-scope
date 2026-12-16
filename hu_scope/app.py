from __future__ import annotations

import io
import re
import unicodedata
from pathlib import Path

import pandas as pd
import streamlit as st


st.set_page_config(page_title="HU-scope🔎", page_icon="📄", layout="wide")

CAMPOS = {
    "atividade": "Atividade de ensino",
    "curso": "Curso",
    "nome": "Nome",
    "matricula": "Matrícula",
    "cpf": "CPF",
    "email": "E-mail",
    "telefone": "Telefone",
    "semestre": "Semestre",
}
SENSIVEIS = {"matricula", "cpf", "email", "telefone"}
APELIDOS = {
    "atividade": ["atividade", "atividade de ensino", "tipo de atividade", "programa", "vinculo ensino"],
    "curso": ["curso", "nome do curso", "graduacao", "graduação"],
    "nome": ["nome", "nome completo", "discente", "aluno", "nome do aluno", "nome do estudante"],
    "matricula": ["matricula", "matrícula", "matricula do aluno", "registro academico", "ra", "id aluno"],
    "cpf": ["cpf", "documento", "cpf do aluno"],
    "email": ["email", "e-mail", "correio eletronico", "email institucional"],
    "telefone": ["telefone", "celular", "fone", "telefone celular", "contato"],
    "semestre": ["semestre", "periodo", "período", "ano semestre", "ano/semestre"],
}


def normalizar(texto: object) -> str:
    texto = unicodedata.normalize("NFKD", str(texto or ""))
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", " ", texto.casefold()).strip()


def ler_arquivo(upload) -> pd.DataFrame:
    dados = upload.getvalue()
    ext = Path(upload.name).suffix.lower()
    if ext == ".csv":
        try:
            return pd.read_csv(io.BytesIO(dados), dtype=str, sep=None, engine="python", encoding="utf-8-sig").fillna("")
        except UnicodeDecodeError:
            return pd.read_csv(io.BytesIO(dados), dtype=str, sep=None, engine="python", encoding="cp1252").fillna("")
    return pd.read_excel(io.BytesIO(dados), dtype=str).fillna("")


def detectar_coluna(colunas: list[str], campo: str) -> str:
    normalizadas = {col: normalizar(col) for col in colunas}
    aliases = {normalizar(x) for x in [CAMPOS[campo], *APELIDOS[campo]]}
    for coluna, nome in normalizadas.items():
        if nome in aliases:
            return coluna
    for coluna, nome in normalizadas.items():
        if any(alias and alias in nome for alias in aliases):
            return coluna
    return "(não mapear)"


def filtrar(df: pd.DataFrame, filtros: dict) -> pd.DataFrame:
    resultado = df.copy()
    for campo in ("atividade", "curso", "semestre"):
        valores = filtros.get(campo, [])
        if valores:
            resultado = resultado[resultado[campo].astype(str).str.strip().isin(valores)]
    for campo in ("nome", "matricula", "cpf", "email", "telefone"):
        valor = str(filtros.get(campo, "")).strip()
        if valor:
            serie = resultado[campo].astype(str)
            if campo in ("cpf", "matricula", "telefone"):
                serie = serie.str.replace(r"\D", "", regex=True)
                valor = re.sub(r"\D", "", valor)
            resultado = resultado[serie.str.contains(re.escape(valor), case=False, na=False)]
    return resultado


def limpar_cursos_e_semestres() -> None:
    st.session_state["filtro_curso"] = []
    st.session_state["filtro_semestre"] = []


def limpar_semestres() -> None:
    st.session_state["filtro_semestre"] = []


st.title("HU-scope🔎")
st.write("Carregue planilhas, combine os campos se necessário, filtre e exporte somente o que precisar.")
st.info("Por padrão, matrícula, CPF, e-mail e telefone são ocultados da prévia e podem ser removidos da exportação.", title="Privacidade")

uploads = st.file_uploader(
    "Selecione um ou mais arquivos CSV ou Excel (.xlsx/.xls)",
    type=["csv", "xlsx", "xls"], accept_multiple_files=True,
)

if not uploads:
    with st.expander("Como usar"):
        st.markdown(
            "1. Selecione os arquivos.\n"
            "2. Confira o mapeamento de colunas em cada planilha.\n"
            "3. Filtre por atividade, curso, nome, matrícula, CPF, e-mail, telefone ou semestre.\n"
            "4. Baixe o resultado em CSV ou Excel."
        )
    st.stop()

frames = []
erros = []
for idx, upload in enumerate(uploads):
    try:
        bruto = ler_arquivo(upload)
        if bruto.empty and len(bruto.columns) == 0:
            erros.append(f"{upload.name}: arquivo sem cabeçalhos ou sem dados.")
            continue
        colunas = [str(c) for c in bruto.columns]
        mapa = {}
        with st.expander(f"Mapeamento de colunas — {upload.name}", expanded=(idx == 0)):
            st.caption("Associe cada campo do sistema à coluna correspondente na planilha. O reconhecimento automático é uma sugestão; confira antes de filtrar.")
            col1, col2 = st.columns(2)
            for j, (campo, rotulo) in enumerate(CAMPOS.items()):
                with (col1 if j % 2 == 0 else col2):
                    sugerida = detectar_coluna(colunas, campo)
                    escolhas = ["(não mapear)", *colunas]
                    mapa[campo] = st.selectbox(
                        rotulo, escolhas,
                        index=escolhas.index(sugerida),
                        key=f"mapa_{idx}_{campo}",
                    )
        padronizado = pd.DataFrame(index=bruto.index)
        for campo in CAMPOS:
            origem = mapa[campo]
            padronizado[campo] = bruto[origem].astype(str).str.strip() if origem != "(não mapear)" else ""
        padronizado["arquivo_origem"] = upload.name
        frames.append(padronizado)
    except Exception as exc:
        erros.append(f"{upload.name}: não foi possível ler o arquivo ({exc}).")

for erro in erros:
    st.warning(erro)
if not frames:
    st.error("Nenhum arquivo válido foi carregado.")
    st.stop()

base = pd.concat(frames, ignore_index=True).fillna("")
st.caption(f"{len(base):,} registros combinados de {len(frames)} arquivo(s).")

st.subheader("Filtros")
atividade = st.multiselect(
    "Atividade de ensino", sorted(x for x in base.atividade.unique() if x),
    key="filtro_atividade", help="Você pode selecionar várias atividades. Sem seleção, todas entram no resultado.",
    placeholder="Todas as atividades", on_change=limpar_cursos_e_semestres,
)
por_atividade = base if not atividade else base[base.atividade.isin(atividade)]
curso = st.multiselect(
    "Curso", sorted(x for x in por_atividade.curso.unique() if x),
    key="filtro_curso", help="Você pode selecionar vários cursos. Sem seleção, todos os cursos disponíveis entram no resultado.",
    placeholder="Todos os cursos", on_change=limpar_semestres,
)
por_curso = por_atividade if not curso else por_atividade[por_atividade.curso.isin(curso)]

c1, c2, c3 = st.columns(3)
with c1:
    nome = st.text_input("Nome contém")
    matricula = st.text_input("Matrícula contém", help="Pode pesquisar mesmo que a matrícula esteja ocultada na prévia.")
with c2:
    cpf = st.text_input("CPF contém", help="Pode pesquisar mesmo que o CPF esteja ocultado na prévia.")
    email = st.text_input("E-mail contém")
with c3:
    telefone = st.text_input("Telefone contém")
    semestre = st.multiselect(
        "Semestre", sorted(x for x in por_curso.semestre.unique() if x),
        key="filtro_semestre", help="Você pode selecionar vários semestres. Sem seleção, todos entram no resultado.",
        placeholder="Todos os semestres",
    )

resultado = filtrar(base, {
    "atividade": atividade, "curso": curso, "semestre": semestre,
    "nome": nome, "matricula": matricula, "cpf": cpf, "email": email, "telefone": telefone,
})
st.subheader(f"Resultado: {len(resultado):,} aluno(s)")

mostrar_sensiveis = st.checkbox("Mostrar dados sensíveis na prévia da tela", value=False)
remover_sensiveis = st.checkbox("Remover matrícula, CPF, e-mail e telefone do arquivo exportado", value=True)
colunas_previa = list(CAMPOS) + ["arquivo_origem"]
if not mostrar_sensiveis:
    colunas_previa = [c for c in colunas_previa if c not in SENSIVEIS]
st.dataframe(resultado[colunas_previa], hide_index=True, width="stretch")

exportar = resultado.copy()
if remover_sensiveis:
    exportar = exportar.drop(columns=list(SENSIVEIS))
formato = st.radio("Formato de exportação", ["Excel (.xlsx)", "CSV (.csv)"], horizontal=True)
if formato.startswith("Excel"):
    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        exportar.to_excel(writer, index=False, sheet_name="Alunos filtrados")
    st.download_button("Baixar planilha filtrada", buffer.getvalue(), "alunos_filtrados.xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", width="stretch")
else:
    conteudo = exportar.to_csv(index=False, sep=";", encoding="utf-8-sig").encode("utf-8-sig")
    st.download_button("Baixar CSV filtrado", conteudo, "alunos_filtrados.csv", "text/csv", width="stretch")
