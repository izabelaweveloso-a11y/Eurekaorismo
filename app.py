from groq import Groq
import streamlit as st

client = Groq(api_key=st.secrets["GROQ_API_KEY"])

st.title("🌱 Sistema Inteligente do Patrulheiro Eureka")
st.subheader("Plataforma Digital Integrada à Agenda do Patrulheiro")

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

 if st.button("Analisar Registro com o Guardião"):
    if relato_patrulheiro or foto_enviada:
      with st.spinner("O Guardião Eureka está analisando o seu registro..."):
        try:
          modelo_ativo = obter_modelo_disponivel()

          prompt_registro = (
              f"Você é o assistente pedagógico e carinhoso do projeto EUREKADORISMO. "
              f"O Patrulheiro indicou que está preenchendo a folha: '{tipo_folha}'. "
              f"Descrição/Relato do Patrulheiro: '{relato_patrulheiro}'\n\n"
              "TAREFAS DA SUA ANÁLISE:\n"
              "1. VERIFICAÇÃO DE TIPO: Analise se o conteúdo descrito combina com o tipo de folha escolhido. "
              "Se perceber que ele selecionou o tipo de folha errado por engano, avise-o de forma gentil e divertida.\n"
              "2. AVALIAÇÃO DOS ELEMENTOS: Verifique quais etapas estão presentes no registro (Observação, Pergunta, Investigação, Aprendizado, Transformação, Próximo passo).\n"
              "3. FEEDBACK E PRÓXIMO PASSO: Dê um retorno encorajador, focado em evidências e evolução, e sugira um próximo passo pedagógico."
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
      st.warning(
          "Por favor, envie uma foto ou escreva a descrição do seu registro"
          " antes de continuar."
      )
