from groq import Groq
import streamlit as st

# Puxa a chave de forma segura das configurações do Streamlit
client = Groq(api_key=st.secrets["GROQ_API_KEY"])

st.title("🌱 Sistema Inteligente do Patrulheiro Eureka")
st.subheader("Uma ponte entre a Agenda, as abelhas e a Inteligência Artificial")

menu = st.sidebar.selectbox(
    "Escolha a Ferramenta:",
    ["🐝 Pergunte às Abelhas", "📸 Registrar minha folha (Em breve)"],
)

def obter_modelo_disponivel():
    try:
        modelos = client.models.list().data
        modelos_texto = [m.id for m in modelos if "whisper" not in m.id.lower() and "guard" not in m.id.lower()]
        if modelos_texto:
            return modelos_texto[0]
    except Exception:
        pass
    return "llama3-8b-8192"

if menu == "🐝 Pergunte às Abelhas":
  st.header("Pergunte às Abelhas 🐝")
  st.write("Tem dúvidas sobre as abelhas, a polinização ou o ambiente da sua JOIA? Pergunte aqui!")

  pergunta_usuario = st.text_input("O que você gostaria de saber sobre as abelhas?")

  if st.button("Perguntar"):
    if pergunta_usuario:
      with st.spinner("As abelhas estão processando a resposta..."):
        try:
          modelo_ativo = obter_modelo_disponivel()

          prompt_abelhas = (
              "Você é uma IA especializada em abelhas e no projeto científico EUREKADORISMO. "
              "Responda à pergunta do Patrulheiro de forma educativa, inspiradora e adequada para a idade escolar. "
              "REGRAS DE SEGURANÇA: Nunca dê instruções para a criança abrir, manipular ou manejar uma colônia de abelhas por conta própria. "
              "Lembre sempre que a observação deve ser segura e o manejo é restrito a adultos qualificados."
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
