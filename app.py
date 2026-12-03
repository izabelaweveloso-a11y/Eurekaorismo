from groq import Groq
import streamlit as st
from supabase import create_client

client = Groq(api_key=st.secrets["GROQ_API_KEY"])
supabase = create_client(st.secrets["SUPABASE_URL"], st.secrets["SUPABASE_KEY"])

st.title("🌱 Sistema Inteligente do Patrulheiro Eureka")
st.subheader("Plataforma Digital Integrada à Agenda do Patrulheiro")

# --- IDENTIFICAÇÃO DO PATRULHEIRO NA BARRA LATERAL ---
st.sidebar.header("👤 Identificação do Patrulheiro")
nome_patrulheiro = st.sidebar.text_input(
    "Nome Completo:", placeholder="Ex: Maria Clara Souza"
)
idade_patrulheiro = st.sidebar.number_input(
    "Idade:", min_value=5, max_value=99, value=10, step=1
)
nome_joia = st.sidebar.text_input(
    "Nome da sua JOIA (Opcional):", placeholder="Ex: Colmeia Dourada"
)

if nome_patrulheiro:
  st.sidebar.success(
      f"Bem-vindo(a), Patrulheiro(a) {nome_patrulheiro} ({idade_patrulheiro}"
      " anos)!"
  )
else:
  st.sidebar.warning("Preencha seu nome completo para salvar seus registros.")

st.sidebar.markdown("---")

menu = st.sidebar.selectbox(
    "Escolha a Ferramenta:",
    [
        "📸 Registrar minha folha da Agenda",
        "📂 Meu Portfólio (Histórico)",
        "🐝 Pergunte às Abelhas",
    ],
)


def obter_modelo_disponivel():
  try:
    modelos = client.models.list().data
    modelos_texto = [
        m.id
        for m in modelos
        if "whisper" not in m.id.lower() and "guard" not in m.id.lower()
    ]
    if modelos_texto:
      return modelos_texto[0]
  except Exception:
    pass
  return "llama3-8b-8192"


# --- ABA 1: REGISTRAR MINHA FOLHA DA AGENDA ---
if menu == "📸 Registrar minha folha da Agenda":
  st.header("Registro e Análise Inteligente da Agenda 📖")

  tipo_folha = st.selectbox(
      "1. Qual instrumento / folha da Agenda você está registrando?",
      [
          "FA01 — Diário de tarefas do dia",
          "FA04 — Caderno de Descobertas",
          "FA05 — Cartão da Missão",
          "FA06 — Ficha científica de uma observação",
          "Ficha de espécie",
          "Banco de sementes",
          "Livro de visitas",
          "Registro do Encontro EUREKA (Cerimônia / Rito)",
          "Outro registro de rotina (FA02–FA12)",
      ],
  )

  foto_enviada = st.file_uploader(
      "2. (Opcional) Tire ou envie uma foto da folha física:",
      type=["jpg", "jpeg", "png"],
  )

  if foto_enviada is not None:
    st.image(
        foto_enviada, caption="Foto enviada pelo Patrulheiro", width=300
    )

  relato_patrulheiro = st.text_area(
      "3. Descreva o que você escreveu, observou ou vivenciou (incluindo"
      " encontros, visitas ou dias sem atividade):"
  )

  if st.button("Analisar e Salvar Registro"):
    if not nome_patrulheiro:
      st.error(
          "⚠️ Por favor, preencha seu **Nome Completo** na barra lateral"
          " esquerda antes de enviar!"
      )
    elif relato_patrulheiro or foto_enviada:
      with st.spinner(
          "O Guardião Eureka está analisando e salvando seu registro..."
      ):
        try:
          modelo_ativo = obter_modelo_disponivel()
          contexto_joia = f" (JOIA: {nome_joia})" if nome_joia else ""

          prompt_registro = (
              "Você é o assistente pedagógico e acolhedor do projeto"
              f" EUREKADORISMO. O Patrulheiro {nome_patrulheiro}, de"
              f" {idade_patrulheiro} anos{contexto_joia}, enviou um registro"
              f" referente ao documento: '{tipo_folha}'. Relato do"
              f" Patrulheiro: '{relato_patrulheiro}'\n\nDIRETRIZES DA AGENDA"
              " EUREKA PARA SUA RESPOSTA:\n1. LINGUAGEM POR IDADE: Adapte seu"
              " vocabulário perfeitamente para uma pessoa de"
              f" {idade_patrulheiro} anos.\n2. VERIFICAÇÃO DO DOCUMENTO:"
              " Confira se o relato combina com o documento escolhido (ex:"
              " Diário de tarefas, Caderno de Descobertas, Cartão da Missão,"
              " Ficha científica, Ficha de espécie, Banco de sementes, Livro de"
              " visitas ou Registro do Encontro EUREKA). Se parecer trocado,"
              " avise de forma gentil e divertida.\n3. CONSTÂNCIA E EVIDÊNCIAS:"
              " Valorize a constância (mesmo se relatar erros ou dias sem"
              " atividade). Nunca dê nota punitiva. Verifique quais etapas"
              " aparecem (Observação, Pergunta, Investigação, Aprendizado,"
              " Transformação, Próximo passo).\n4. FEEDBACK E PRÓXIMO PASSO:"
              " Dê um retorno encorajador e sugira um próximo passo alinhado à"
              " jornada."
          )

          chat_completion = client.chat.completions.create(
              messages=[{"role": "user", "content": prompt_registro}],
              model=modelo_ativo,
          )

          resposta_ia = chat_completion.choices[0].message.content

          # Salva no banco de dados Supabase
          supabase.table("registros_eureka").insert({
              "patrulheiro_nome": nome_patrulheiro.strip(),
              "idade": int(idade_patrulheiro),
              "nome_joia": nome_joia.strip(),
              "tipo_folha": tipo_folha,
              "relato": relato_patrulheiro,
              "analise_ia": resposta_ia,
          }).execute()

          st.success(
              "✅ Registro salvo com sucesso no seu Portfólio Digital!"
          )
          st.markdown("### 📊 Retorno do Guardião Eureka:")
          st.write(resposta_ia)

        except Exception as e:
          st.error(f"Erro ao processar ou salvar o registro: {e}")
    else:
      st.warning(
          "Por favor, envie uma foto ou escreva a descrição do seu registro"
          " antes de continuar."
      )

# --- ABA 2: MEU PORTFÓLIO (HISTÓRICO) ---
elif menu == "📂 Meu Portfólio (Histórico)":
  st.header("Meu Portfólio da Jornada EUREKA 🌱")

  if not nome_patrulheiro:
    st.info(
        "👈 Digite seu **Nome Completo** na barra lateral esquerda para"
        " carregar seus registros salvos."
    )
  else:
    st.write(f"Mostrando jornada de: **{nome_patrulheiro}**")
    try:
      dados = (
          supabase.table("registros_eureka")
          .select("*")
          .ilike("patrulheiro_nome", nome_patrulheiro.strip())
          .order("created_at", desc=True)
          .execute()
      )

      if dados.data:
        for item in dados.data:
          data_formatada = item["created_at"][:10]
          with st.expander(f"📄 {item['tipo_folha']} — Data: {data_formatada}"):
            if item.get("nome_joia"):
              st.caption(f"🐝 JOIA: {item['nome_joia']}")
            st.markdown(f"**Registro:** {item['relato']}")
            st.markdown("---")
            st.markdown(f"**Análise do Guardião:**\n{item['analise_ia']}")
      else:
        st.warning(
            "Nenhum registro encontrado ainda com esse nome. Que tal fazer o"
            " primeiro?"
        )
    except Exception as e:
      st.error(f"Erro ao buscar histórico: {e}")

# --- ABA 3: PERGUNTE ÀS ABELHAS ---
elif menu == "🐝 Pergunte às Abelhas":
  st.header("Pergunte às Abelhas 🐝")
  st.write(
      "Tem dúvidas sobre as abelhas, a polinização ou o ambiente da sua JOIA?"
      " Pergunte aqui!"
  )

  pergunta_usuario = st.text_input(
      "O que você gostaria de saber sobre as abelhas?"
  )

  if st.button("Perguntar"):
    if pergunta_usuario:
      with st.spinner("As abelhas estão processando a resposta..."):
        try:
          modelo_ativo = obter_modelo_disponivel()

          prompt_abelhas = (
              "Você é uma IA especializada em abelhas e no projeto científico"
              " EUREKADORISMO. Responda à pergunta do Patrulheiro"
              f" {nome_patrulheiro} (idade: {idade_patrulheiro} anos) de forma"
              f" educativa, inspiradora e adequada para {idade_patrulheiro}"
              " anos. REGRAS DE SEGURANÇA: Nunca dê instruções para a criança"
              " abrir, manipular ou manejar uma colônia de abelhas por conta"
              " própria. Lembre sempre que a observação deve ser segura e o"
              " manejo é restrito a adultos qualificados."
              f"\n\nPergunta do Patrulheiro: {pergunta_usuario}"
          )

          chat_completion = client.chat.completions.create(
              messages=[{"role": "user", "content": prompt_abelhas}],
              model=modelo_ativo,
          )

          st.markdown("### Resposta:")
          st.write(chat_completion.choices[0].message.content)

        except Exception as e:
          st.error(f"Erro ao consultar a IA: {e}")
    else:
      st.warning("Por favor, digite uma pergunta antes de enviar.")
