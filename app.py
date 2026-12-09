import base64
import hashlib
from groq import Groq
import streamlit as st
from supabase import create_client

client = Groq(api_key=st.secrets["GROQ_API_KEY"])
supabase = create_client(st.secrets["SUPABASE_URL"], st.secrets["SUPABASE_KEY"])


def gerar_hash_senha(senha):
  return hashlib.sha256(senha.encode()).hexdigest()


def obter_modelo_texto():
  try:
    modelos = client.models.list().data
    modelos_validos = [
        m.id
        for m in modelos
        if "whisper" not in m.id.lower()
        and "guard" not in m.id.lower()
        and "vision" not in m.id.lower()
    ]
    if modelos_validos:
      return modelos_validos[0]
  except Exception:
    pass
  return "llama-3.3-70b-versatile"


def obter_modelo_visao():
  try:
    modelos = client.models.list().data
    for m in modelos:
      if "vision" in m.id.lower() or "llama-3.2-90b" in m.id.lower():
        return m.id
  except Exception:
    pass
  return "llama-3.2-11b-vision-preview"


if "usuario_logado" not in st.session_state:
  st.session_state["usuario_logado"] = None

st.title("🌱 Sistema Inteligente do Patrulheiro Eureka")
st.subheader("Plataforma Digital Integrada à Agenda do Patrulheiro")

# =====================================================================
# TELA DE LOGIN / CADASTRO
# =====================================================================
if st.session_state["usuario_logado"] is None:
  st.info(
      "👋 Olá, Patrulheiro(a)! Faça login ou crie sua conta para acessar sua"
      " Agenda Digital e seu Portfólio."
  )

  aba_login, aba_cadastro = st.tabs(
      ["🔑 Entrar na minha conta", "✨ Criar nova conta"]
  )

  with aba_login:
    usuario_login = (
        st.text_input("Nome de usuário (apelido sem espaços):")
        .strip()
        .lower()
    )
    senha_login = st.text_input("Sua senha:", type="password")

    if st.button("Entrar"):
      if usuario_login and senha_login:
        try:
          senha_hash = gerar_hash_senha(senha_login)
          res = (
              supabase.table("patrulheiros")
              .select("*")
              .eq("usuario", usuario_login)
              .eq("senha_hash", senha_hash)
              .execute()
          )
          if res.data:
            st.session_state["usuario_logado"] = res.data[0]
            st.rerun()
          else:
            st.error(
                "Usuário ou senha incorretos. Verifique e tente novamente!"
            )
        except Exception as e:
          st.error(f"Erro ao entrar: {e}")
      else:
        st.warning("Preencha o usuário e a senha para entrar.")

  with aba_cadastro:
    novo_nome = st.text_input(
        "Seu Nome Completo:", placeholder="Ex: Maria Clara Souza"
    ).strip()
    novo_usuario = (
        st.text_input(
            "Escolha um Nome de Usuário (para entrar depois):",
            placeholder="Ex: mariaclara",
        )
        .strip()
        .lower()
    )
    nova_idade = st.number_input(
        "Sua Idade:", min_value=5, max_value=99, value=10, step=1
    )
    nova_joia = st.text_input(
        "Nome da sua JOIA (Opcional):", placeholder="Ex: Colmeia Dourada"
    ).strip()
    nova_senha = st.text_input("Crie uma Senha:", type="password")
    confirma_senha = st.text_input("Confirme sua Senha:", type="password")

    if st.button("Cadastrar e Entrar"):
      if not (novo_nome and novo_usuario and nova_senha):
        st.warning("Preencha todos os campos obrigatórios!")
      elif " " in novo_usuario:
        st.warning(
            "O nome de usuário não pode ter espaços (ex: use mariaclara)."
        )
      elif nova_senha != confirma_senha:
        st.error("As senhas não coincidem!")
      else:
        try:
          existe = (
              supabase.table("patrulheiros")
              .select("id")
              .eq("usuario", novo_usuario)
              .execute()
          )
          if existe.data:
            st.error("Esse nome de usuário já está em uso. Escolha outro!")
          else:
            novo_registro = {
                "usuario": novo_usuario,
                "nome_completo": novo_nome,
                "idade": int(nova_idade),
                "nome_joia": nova_joia,
                "senha_hash": gerar_hash_senha(nova_senha),
            }
            inserido = (
                supabase.table("patrulheiros").insert(novo_registro).execute()
            )
            if inserido.data:
              st.success("Conta criada com sucesso! Entrando...")
              st.session_state["usuario_logado"] = inserido.data[0]
              st.rerun()
            else:
              st.error(
                  "Não foi possível concluir o cadastro. Tente novamente."
              )
        except Exception as e:
          st.error(f"Erro ao cadastrar: {e}")

# =====================================================================
# PLATAFORMA LOGADA
# =====================================================================
else:
  user = st.session_state["usuario_logado"]
  nome_patrulheiro = user["nome_completo"]
  idade_patrulheiro = user["idade"]
  nome_joia = user.get("nome_joia", "")

  st.sidebar.header("👤 Perfil do Patrulheiro")
  st.sidebar.success(f"**{nome_patrulheiro}**\n\nIdade: {idade_patrulheiro} anos")
  if nome_joia:
    st.sidebar.info(f"🐝 JOIA: {nome_joia}")

  if st.sidebar.button("🚪 Sair da conta"):
    st.session_state["usuario_logado"] = None
    st.rerun()

  st.sidebar.markdown("---")

  menu = st.sidebar.selectbox(
      "Escolha a Ferramenta:",
      [
          "📸 Registrar minha folha da Agenda",
          "📂 Meu Portfólio (Histórico)",
          "🐝 Pergunte às Abelhas",
      ],
  )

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
      if relato_patrulheiro or foto_enviada:
        with st.spinner(
            "O Guardião Eureka está analisando e salvando seu registro..."
        ):
          try:
            contexto_joia = f" (JOIA: {nome_joia})" if nome_joia else ""
            prompt_registro = (
                "Você é o assistente pedagógico e acolhedor do projeto"
                f" EUREKADORISMO. O Patrulheiro {nome_patrulheiro}, de"
                f" {idade_patrulheiro} anos{contexto_joia}, enviou um registro"
                f" referente ao documento: '{tipo_folha}'. Relato escrito:"
                f" '{relato_patrulheiro}'.\n\nDIRETRIZES:\n1. Se houver uma"
                " imagem anexada, leia o que está escrito ou desenhado na folha"
                " da Agenda e combine com o relato.\n2. Adapte sua linguagem"
                f" perfeitamente para {idade_patrulheiro} anos.\n3. Confira se"
                " o conteúdo combina com o documento escolhido e avise com"
                " gentileza se parecer trocado.\n4. Valorize a constância (sem"
                " notas punitivas) e identifique as etapas presentes"
                " (Observação, Pergunta, Investigação, Aprendizado,"
                " Transformação, Próximo passo).\n5. Sugira um próximo passo"
                " personalizado."
            )

            if foto_enviada is not None:
              bytes_imagem = foto_enviada.getvalue()
              base64_imagem = base64.b64encode(bytes_imagem).decode("utf-8")
              tipo_mime = foto_enviada.type

              chat_completion = client.chat.completions.create(
                  messages=[{
                      "role": "user",
                      "content": [
                          {"type": "text", "text": prompt_registro},
                          {
                              "type": "image_url",
                              "image_url": {
                                  "url": (
                                      f"data:{tipo_mime};base64,{base64_imagem}"
                                  )
                              },
                          },
                      ],
                  }],
                  model=obter_modelo_visao(),
              )
            else:
              chat_completion = client.chat.completions.create(
                  messages=[{"role": "user", "content": prompt_registro}],
                  model=obter_modelo_texto(),
              )

            resposta_ia = chat_completion.choices[0].message.content

            supabase.table("registros_eureka").insert({
                "patrulheiro_nome": nome_patrulheiro,
                "idade": int(idade_patrulheiro),
                "nome_joia": nome_joia,
                "tipo_folha": tipo_folha,
                "relato": (
                    relato_patrulheiro
                    if relato_patrulheiro
                    else "[Registro enviado por foto]"
                ),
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
    st.write(f"Mostrando jornada oficial de: **{nome_patrulheiro}**")

    try:
      dados = (
          supabase.table("registros_eureka")
          .select("*")
          .eq("patrulheiro_nome", nome_patrulheiro)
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
        st.info(
            "Nenhum registro encontrado ainda na sua conta. Que tal fazer o"
            " primeiro?"
        )
    except Exception as e:
      st.error(f"Erro ao buscar histórico: {e}")

  # --- ABA 3: PERGUNTE ÀS ABELHAS ---
  elif menu == "🐝 Pergunte às Abelhas":
    st.header("Pergunte às Abelhas 🐝")
    st.write(
        "Tem dúvidas sobre as abelhas, a polinização ou o ambiente da sua"
        " JOIA? Pergunte aqui!"
    )

    pergunta_usuario = st.text_input(
        "O que você gostaria de saber sobre as abelhas?"
    )

    if st.button("Perguntar"):
      if pergunta_usuario:
        with st.spinner("As abelhas estão processando a resposta..."):
          try:
            prompt_abelhas = (
                "Você é uma IA especializada em abelhas e no projeto científico"
                " EUREKADORISMO. Responda à pergunta do Patrulheiro"
                f" {nome_patrulheiro} (idade: {idade_patrulheiro} anos) de"
                f" forma educativa, inspiradora e adequada para"
                f" {idade_patrulheiro} anos. REGRAS DE SEGURANÇA: Nunca dê"
                " instruções para a criança abrir, manipular ou manejar uma"
                " colônia de abelhas por conta própria. Lembre sempre que a"
                " observação deve ser segura e o manejo é restrito a adultos"
                " qualificados.\n\nPergunta do Patrulheiro:"
                f" {pergunta_usuario}"
            )

            chat_completion = client.chat.completions.create(
                messages=[{"role": "user", "content": prompt_abelhas}],
                model=obter_modelo_texto(),
            )

            st.markdown("### Resposta:")
            st.write(chat_completion.choices[0].message.content)

          except Exception as e:
            st.error(f"Erro ao consultar a IA: {e}")
      else:
        st.warning("Por favor, digite uma pergunta antes de enviar.")
