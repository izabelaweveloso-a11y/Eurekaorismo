from groq import Groq
import streamlit as st

client = Groq(api_key=st.secrets["GROQ_API_KEY"])

st.title("🌱 Sistema Inteligente do Patrulheiro Eureka")
st.subheader("Plataforma Digital Integrada à Agenda do Patrulheiro")

# Menu lateral para alternar entre as ferramentas
menu = st.sidebar.selectbox(
    "Escolha a Ferramenta:",
    ["🐝 Pergunte às Abelhas", "📸 Registrar minha folha da Agenda"],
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


# --- ABA 1: PERGUNTE ÀS ABELHAS ---
if menu == "🐝 Pergunte às Abelhas":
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
              " EUREKADORISMO. Responda à pergunta do Patrulheiro de forma"
              " educativa, inspiradora e adequada para a idade escolar. REGRAS"
              " DE SEGURANÇA: Nunca dê instruções para a criança abrir,"
              " manipular ou manejar uma colônia de abelhas por conta própria."
              " Lembre sempre que a observação deve ser segura e o manejo é"
              " restrito a adultos qualificados."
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

# --- ABA 2: REGISTRAR MINHA FOLHA DA AGENDA ---
elif menu == "📸 Registrar minha folha da Agenda":
  st.header("Análise Inteligente do Registro da Agenda 📖")
  st.write(
      "Selecione qual tipo de folha você preencheu e conte o que descobriu"
      " hoje!"
  )

  tipo_folha = st.selectbox(
      "Escolha o tipo de folha:",
      [
          "FA01 — Diário de tarefas do dia",
          "FA04 — Caderno de Descobertas",
          "FA05 — Cartão da Missão",
          "FA06 — Ficha científica",
      ],
  )

  # Espaço para o Patrulheiro relatar o preenchimento da folha física
   relato_patrulheiro = st.text_area(
      "O que você registrou na sua folha física hoje? (Escreva o que observou,"
      " perguntou ou aprendeu):"
  )

  if st.button("Analisar Registro"):
    if relato_patrulheiro:
      with st.spinner("O Guardião Eureka está analisando o seu registro..."):
        try:
          modelo_ativo = obter_modelo_disponivel()

          prompt_registro = (
              f"Você é o assistente pedagógico do projeto EUREKADORISMO. "
              f"Um Patrulheiro enviou um registro referente à folha: {tipo_folha}. "
              f"Relato do Patrulheiro: '{relato_patrulheiro}'\n\n"
              "Sua tarefa é avaliar o registro de forma construtiva (focada em evolução e evidências, "
              "sem notas punitivas). Verifique quais etapas aparecem no registro entre: "
              "Observação, Pergunta, Investigação, Aprendizado, Transformação e Próximo passo. "
              "Apresente um feedback acolhedor e encorajador, e sugira um próximo passo pedagógico."
          )

          chat_completion = client.chat.completions.create(
              messages=[{"role": "user", "content": prompt_registro}],
              model=modelo_ativo,
          )

          st.markdown("### 📊 Retorno do Guardião Eureka:")
          st.write(chat_completion.choices[0].message.content)

        except Exception as e:
          st.error(f"Erro ao analisar o registro: {e}")
    else:
      st.warning("Por favor, descreva o conteúdo do seu registro antes de enviar.")
