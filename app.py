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
    st.header("Registro e Análise Inteligente da Agenda 📖")
    st.write(
        "Envie a foto da sua folha ou descreva o que você registrou. O sistema"
        " vai te ajudar a conferir tudo!"
    )

    tipo_folha = st.selectbox(
        "1. Qual folha da Agenda você está registrando?",
        [
            "FA01 — Diário de tarefas do dia",
            "FA04 — Caderno de Descobertas",
            "FA05 — Cartão da Missão",
            "FA06 — Ficha científica",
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
        "3. Descreva o que você escreveu ou observou na folha:"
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
                        "Se perceber que ele selecionou o tipo de folha errado por engano (por exemplo, colocar conteúdo de Caderno de Descobertas no Diário de Tarefas), avise-o de forma gentil e divertida.\n"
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
