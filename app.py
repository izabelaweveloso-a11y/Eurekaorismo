import base64
import hashlib
import uuid
from groq import Groq
import streamlit as st
from supabase import create_client

st.set_page_config(
    page_title="Sistema Inteligente do Patrulheiro Eureka",
    page_icon="🌱",
    layout="wide",
)

client = Groq(api_key=st.secrets["GROQ_API_KEY"])
supabase = create_client(st.secrets["SUPABASE_URL"], st.secrets["SUPABASE_KEY"])
SENHA_GUARDIAO = st.secrets.get("SENHA_GUARDIAO", "eureka2026")
BUCKET_FOTOS = "fotos_agenda"

TIPOS_FOLHA = [
    "FA01 — Diário de tarefas do dia",
    "FA04 — Caderno de Descobertas",
    "FA05 — Cartão da Missão",
    "FA06 — Ficha científica de uma observação",
    "Ficha de espécie",
    "Banco de sementes",
    "Livro de visitas",
    "Registro do Encontro EUREKA (Cerimônia / Rito)",
    "Outro registro de rotina (FA02–FA12)",
]


def gerar_hash_senha(senha):
  return hashlib.sha256(senha.encode()).hexdigest()


def obter_modelo_texto():
  try:
    modelos = [m.id for m in client.models.list().data]
    bloqueados = ("whisper", "guard", "vision", "orpheus", "embed", "tts")
    modelos_texto = [
        m for m in modelos if not any(b in m.lower() for b in bloqueados)
    ]
    if modelos_texto:
      for m in modelos_texto:
        if "llama" in m.lower():
          return m
      return modelos_texto[0]
  except Exception:
    pass
  return "llama-3.1-8b-instant"


def obter_modelo_visao():
  try:
    modelos = [m.id for m in client.models.list().data]
    for m in modelos:
      if (
          "vision" in m.lower()
          or "maverick" in m.lower()
          or "scout" in m.lower()
      ):
        return m
  except Exception:
    pass
  return obter_modelo_texto()


def fazer_upload_foto(arquivo, usuario_slug):
  extensao = (
      arquivo.name.split(".")[-1].lower() if "." in arquivo.name else "jpg"
  )
  caminho = f"{usuario_slug}/{uuid.uuid4()}.{extensao}"
  supabase.storage.from_(BUCKET_FOTOS).upload(
      path=caminho,
      file=arquivo.getvalue(),
      file_options={"content-type": arquivo.type or "image/jpeg"},
  )
  return supabase.storage.from_(BUCKET_FOTOS).get_public_url(caminho)


def extrair_url_foto(relato_texto):
  if not relato_texto:
    return None, relato_texto
  marcador = "\n[FOTO_URL]: "
  if marcador in relato_texto:
    partes = relato_texto.split(marcador, 1)
    return partes[1].strip(), partes[0].strip()
  return None, relato_texto


def gerar_lembrete_inteligente(registros):
  if not registros:
    return (
        "🌱 Bem-vindo(a) à sua jornada! Que tal registrar hoje sua primeira"
        " folha da Agenda (como o FA01 — Diário de tarefas do dia ou uma"
        " observação da sua JOIA)?"
    )

  ultimo = registros[-1]
  _, texto_ultimo = extrair_url_foto(ultimo.get("relato", ""))
  tipo_ultimo = ultimo.get("tipo_folha", "")
  total_joia = sum(
      1
      for r in registros
      if "joia" in extrair_url_foto(r.get("relato", ""))[1].lower()
      or "joia" in r.get("tipo_folha", "").lower()
  )

  if total_joia >= 2:
    return (
        "🐝 Você já tem vários registros envolvendo a JOIA! Que tal comparar o"
        " que mudou desde os seus primeiros registros?"
    )
  if "Descobertas" in tipo_ultimo:
    return (
        "🔎 Você registrou uma descoberta recentemente! Se quiser aprofundar,"
        " vale anotar qual foi a fonte ou o que despertou sua curiosidade."
    )
  if "científica" in tipo_ultimo or "observação" in tipo_ultimo.lower():
    return (
        "🔬 Você registrou uma observação! Que pergunta essa observação fez"
        " surgir para você investigar?"
    )
  return (
      f"📖 Seu último registro foi em {ultimo['created_at'][:10]}"
      f" ({tipo_ultimo}). Lembre-se: constância vale mais que perfeição —"
      " até dias sem atividade ou dúvidas podem ser registrados!"
  )


def montar_resumo_txt(nome_patrulheiro, idade_patrulheiro, nome_joia, registros):
  linhas = [
      "PORTFÓLIO DIGITAL — EUREKADORISMO",
      f"Patrulheiro(a): {nome_patrulheiro} ({idade_patrulheiro} anos)",
      f"JOIA: {nome_joia or 'Não informada'}",
      f"Total de registros: {len(registros)}",
      "=" * 50,
      "",
  ]
  for item in registros:
    url_foto, relato_limpo = extrair_url_foto(item.get("relato", ""))
    linhas.append(f"Data: {item['created_at'][:10]}")
    linhas.append(f"Instrumento: {item['tipo_folha']}")
    linhas.append(f"Registro: {relato_limpo}")
    if url_foto:
      linhas.append(f"Foto salva: {url_foto}")
    linhas.append(f"Análise do Guardião:\n{item.get('analise_ia', '')}")
    linhas.append("-" * 50)
    linhas.append("")
  return "\n".join(linhas)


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
      " Agenda Digital, seu Portfólio e o Guardião Eureka."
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
  usuario_slug = user.get("usuario", "patrulheiro")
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
          "🧭 Meu Guardião EUREKA",
          "📂 Meu Portfólio (Histórico)",
          "🐝 Pergunte às Abelhas",
          "🛡️ Painel do Guardião (Professor)",
      ],
  )

  # --- ABA 1: REGISTRAR MINHA FOLHA DA AGENDA ---
  if menu == "📸 Registrar minha folha da Agenda":
    st.header("Registro e Análise Inteligente da Agenda 📖")

    try:
      historico_rapido = (
          supabase.table("registros_eureka")
          .select("tipo_folha, relato, created_at")
          .eq("patrulheiro_nome", nome_patrulheiro)
          .order("created_at", desc=False)
          .execute()
          .data
          or []
      )
      st.info(gerar_lembrete_inteligente(historico_rapido))
    except Exception:
      pass

    tipo_folha = st.selectbox(
        "1. Qual instrumento / folha da Agenda você está registrando?",
        TIPOS_FOLHA,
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
            url_foto = None
            if foto_enviada is not None:
              url_foto = fazer_upload_foto(foto_enviada, usuario_slug)

            contexto_joia = f" (JOIA: {nome_joia})" if nome_joia else ""
            prompt_registro = (
                "Você é o assistente pedagógico e acolhedor do projeto"
                f" EUREKADORISMO. O Patrulheiro {nome_patrulheiro}, de"
                f" {idade_patrulheiro} anos{contexto_joia}, enviou um registro"
                f" referente ao documento: '{tipo_folha}'. Relato escrito:"
                f" '{relato_patrulheiro}'.\n\nDIRETRIZES OBRIGATÓRIAS:\n1."
                " Responda sempre em Português do Brasil, adaptando o"
                f" vocabulário para {idade_patrulheiro} anos.\n2. Se houver"
                " uma imagem anexada, transcreva/descreva o que está na folha"
                " física e integre com o relato.\n3. Confira se o conteúdo"
                " combina com o instrumento da Agenda escolhido; se parecer"
                " trocado, avise com gentileza.\n4. Valorize a constância"
                " (mesmo em dias sem atividade ou com erros) e NUNCA dê nota"
                " punitiva.\n5. Apresente um checklist visual das etapas"
                " identificadas no registro usando ✅ (presente) ou ⬜"
                " (oportunidade para explorar): Observação, Pergunta,"
                " Investigação, Aprendizado, Transformação, Próximo passo.\n6."
                " Finalize com um feedback construtivo e uma sugestão prática"
                " de próximo passo."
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
            texto_base = (
                relato_patrulheiro
                if relato_patrulheiro
                else "[Registro enviado por foto]"
            )
            relato_para_salvar = (
                f"{texto_base}\n[FOTO_URL]: {url_foto}"
                if url_foto
                else texto_base
            )

            supabase.table("registros_eureka").insert({
                "patrulheiro_nome": nome_patrulheiro,
                "idade": int(idade_patrulheiro),
                "nome_joia": nome_joia,
                "tipo_folha": tipo_folha,
                "relato": relato_para_salvar,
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

  # --- ABA 2: MEU GUARDIÃO EUREKA (ETAPA 3 - ACOMPANHAMENTO INTELIGENTE) ---
  elif menu == "🧭 Meu Guardião EUREKA":
    st.header("Meu Guardião EUREKA 🧭")
    st.write(
        "Aqui o Guardião analisa toda a sua jornada até agora, identifica"
        " padrões nas suas descobertas e sugere os próximos passos."
    )

    try:
      dados = (
          supabase.table("registros_eureka")
          .select("*")
          .eq("patrulheiro_nome", nome_patrulheiro)
          .order("created_at", desc=False)
          .execute()
      )

      registros = dados.data or []
      col1, col2, col3 = st.columns(3)
      col1.metric("Total de Registros", len(registros))
      descobertas = sum(1 for r in registros if "Descobertas" in r["tipo_folha"])
      col2.metric("Descobertas", descobertas)
      observacoes = sum(1 for r in registros if "científica" in r["tipo_folha"])
      col3.metric("Fichas Científicas", observacoes)

      if not registros:
        st.info(
            "Você ainda não tem registros salvos. Faça seu primeiro registro na"
            " aba '📸 Registrar minha folha da Agenda' para o Guardião"
            " acompanhar sua evolução!"
        )
      else:
        if st.button("✨ Gerar Análise da Minha Jornada e Recomendações"):
          with st.spinner("O Guardião está revisando todos os seus passos..."):
            resumo_historico = "\n".join([
                f"- [{r['created_at'][:10]}] ({r['tipo_folha']}):"
                f" {extrair_url_foto(r['relato'])[1]}"
                for r in registros[-15:]
            ])
            prompt_guardiao = (
                "Você é a IA 'Meu Guardião EUREKA' do projeto EUREKADORISMO."
                f" Analise o histórico de registros do Patrulheiro"
                f" {nome_patrulheiro} ({idade_patrulheiro} anos, JOIA:"
                f" {nome_joia or 'não informada'}).\n\nHISTÓRICO CRONOLÓGICO"
                f" DOS REGISTROS:\n{resumo_historico}\n\nSUA MISSÃO (em"
                " Português do Brasil, linguagem adequada para"
                f" {idade_patrulheiro} anos):\n1. PADRÕES E EVOLUÇÃO:"
                " Reconheça a constância e a evolução entre os primeiros"
                " registros e os mais recentes (sem notas punitivas).\n2."
                " RECOMENDAÇÕES INTELIGENTES: Crie 3 recomendações conectadas"
                " diretamente ao que ele escreveu (ex: se registrou uma"
                " observação, pergunte que dúvida surgiu; se registrou"
                " descoberta, sugira registrar a fonte; se tem vários registros"
                " da JOIA, sugira comparar o que mudou).\n3. PRÓXIMO PASSO DA"
                " JORNADA: Sugira qual folha da Agenda (FA01 a FA12, Ficha"
                " científica, Banco de sementes, etc.) seria legal preencher a"
                " seguir."
            )

            chat_completion = client.chat.completions.create(
                messages=[{"role": "user", "content": prompt_guardiao}],
                model=obter_modelo_texto(),
            )
            st.markdown("### 🌟 Visão do Seu Guardião:")
            st.write(chat_completion.choices[0].message.content)

    except Exception as e:
      st.error(f"Erro ao carregar o Guardião: {e}")

  # --- ABA 3: MEU PORTFÓLIO (HISTÓRICO) ---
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

      registros_usuario = dados.data or []
      if registros_usuario:
        col_filtro, col_busca = st.columns([1, 1])
        with col_filtro:
          filtro_folha = st.selectbox(
              "Filtrar por instrumento da Agenda:",
              ["Todos os instrumentos"] + TIPOS_FOLHA,
          )
        with col_busca:
          termo_busca = st.text_input(
              "Buscar palavra nos registros:",
              placeholder="Ex: abelha, semente, visita...",
          ).strip().lower()

        filtrados = []
        for item in registros_usuario:
          _, relato_limpo = extrair_url_foto(item.get("relato", ""))
          bate_folha = (
              filtro_folha == "Todos os instrumentos"
              or item.get("tipo_folha") == filtro_folha
          )
          bate_texto = (
              not termo_busca
              or termo_busca in relato_limpo.lower()
              or termo_busca in (item.get("analise_ia") or "").lower()
              or termo_busca in (item.get("tipo_folha") or "").lower()
          )
          if bate_folha and bate_texto:
            filtrados.append(item)

        resumo_txt = montar_resumo_txt(
            nome_patrulheiro, idade_patrulheiro, nome_joia, filtrados
        )
        st.download_button(
            label="📥 Baixar Resumo do Portfólio (.txt)",
            data=resumo_txt,
            file_name=f"portfolio_{usuario_slug}.txt",
            mime="text/plain",
        )

        if filtrados:
          for item in filtrados:
            data_formatada = item["created_at"][:10]
            url_foto, relato_limpo = extrair_url_foto(item["relato"])
            with st.expander(
                f"📄 {item['tipo_folha']} — Data: {data_formatada}"
            ):
              if item.get("nome_joia"):
                st.caption(f"🐝 JOIA: {item['nome_joia']}")
              if url_foto:
                st.image(url_foto, caption="Foto da folha física", width=320)
              st.markdown(f"**Registro:** {relato_limpo}")
              st.markdown("---")
              st.markdown(f"**Análise do Guardião:**\n{item['analise_ia']}")
        else:
          st.info(
              "Nenhum registro corresponde ao filtro ou busca escolhida."
          )
      else:
        st.info(
            "Nenhum registro encontrado ainda na sua conta. Que tal fazer o"
            " primeiro?"
        )
    except Exception as e:
      st.error(f"Erro ao buscar histórico: {e}")

  # --- ABA 4: PERGUNTE ÀS ABELHAS ---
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
                " EUREKADORISMO. Responda sempre em Português do Brasil à"
                f" pergunta do Patrulheiro {nome_patrulheiro} (idade:"
                f" {idade_patrulheiro} anos) de forma educativa, inspiradora e"
                f" adequada para {idade_patrulheiro} anos. REGRAS DE SEGURANÇA"
                " INVIOLÁVEIS: Nunca dê instruções para a criança abrir,"
                " manipular ou manejar uma colônia de abelhas por conta própria."
                " Lembre sempre que a observação deve ser feita com segurança"
                " à distância e o manejo é restrito a adultos qualificados."
                f"\n\nPergunta do Patrulheiro: {pergunta_usuario}"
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

  # --- ABA 5: PAINEL DO GUARDIÃO / PROFESSOR (ETAPA 4) ---
  elif menu == "🛡️ Painel do Guardião (Professor)":
    st.header("Painel do Guardião — Acompanhamento Pedagógico 🛡️")
    st.caption(
        "Ferramenta de acompanhamento de evidências e evolução (sem ranking"
        " entre Patrulheiros)."
    )

    senha_prof = st.text_input(
        "Digite o código de acesso do Guardião:", type="password"
    )

    if senha_prof == SENHA_GUARDIAO:
      try:
        todos_patrulheiros = (
            supabase.table("patrulheiros").select("*").execute().data or []
        )
        todos_registros = (
            supabase.table("registros_eureka")
            .select("*")
            .order("created_at", desc=True)
            .execute()
            .data
            or []
        )

        st.subheader("📊 Visão Geral do Projeto")
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Patrulheiros Cadastrados", len(todos_patrulheiros))
        c2.metric("Registros Realizados", len(todos_registros))
        c3.metric(
            "Descobertas",
            sum(1 for r in todos_registros if "Descobertas" in r["tipo_folha"]),
        )
        c4.metric(
            "Observações e Missões",
            sum(
                1
                for r in todos_registros
                if "científica" in r["tipo_folha"] or "Missão" in r["tipo_folha"]
            ),
        )

        st.markdown("---")
        st.subheader("🕒 Registros Recentes")
        for r in todos_registros[:5]:
          url_foto, relato_limpo = extrair_url_foto(r["relato"])
          with st.expander(
              f"[{r['created_at'][:10]}] {r['patrulheiro_nome']} —"
              f" {r['tipo_folha']}"
          ):
            if url_foto:
              st.image(url_foto, caption="Foto da folha física", width=280)
            st.write(f"**Relato:** {relato_limpo}")
            st.write(f"**Retorno da IA:** {r['analise_ia']}")

        st.markdown("---")
        st.subheader("🔍 Visão Individual por Patrulheiro")
        nomes_disponiveis = sorted(
            list({r["patrulheiro_nome"] for r in todos_registros})
        )

        if nomes_disponiveis:
          escolhido = st.selectbox(
              "Selecione um Patrulheiro para acompanhar:", nomes_disponiveis
          )
          regs_aluno = [
              r for r in todos_registros if r["patrulheiro_nome"] == escolhido
          ]
          st.write(
              f"**Total de registros de {escolhido}:** {len(regs_aluno)}"
          )

          if st.button("📋 Gerar Síntese Pedagógica para o Guardião"):
            with st.spinner("Sintetizando evidências de aprendizagem..."):
              texto_aluno = "\n".join([
                  f"- [{r['created_at'][:10]}] ({r['tipo_folha']}):"
                  f" {extrair_url_foto(r['relato'])[1]}"
                  for r in regs_aluno
              ])
              prompt_prof = (
                  "Você é um assistente pedagógico apoiando um professor"
                  " Guardião do projeto EUREKADORISMO. Analise os registros"
                  f" individuais do Patrulheiro {escolhido} e apresente: (1)"
                  " Evidências de constância e curiosidade científica; (2)"
                  " Pontos que podem ser aprofundados; (3) Sugestões de"
                  " orientação individual para o professor conversar com ele."
                  f" Não atribua notas.\n\nRegistros:\n{texto_aluno}"
              )
              resp_prof = client.chat.completions.create(
                  messages=[{"role": "user", "content": prompt_prof}],
                  model=obter_modelo_texto(),
              )
              st.info(resp_prof.choices[0].message.content)

          for r in regs_aluno:
            url_foto, relato_limpo = extrair_url_foto(r["relato"])
            with st.expander(
                f"📄 {r['created_at'][:10]} — {r['tipo_folha']}"
            ):
              if url_foto:
                st.image(url_foto, caption="Foto da folha física", width=280)
              st.markdown(f"**Relato:** {relato_limpo}")
              st.markdown(f"**Análise e Próximo Passo:**\n{r['analise_ia']}")
        else:
          st.info("Ainda não há registros enviados pelos Patrulheiros.")

      except Exception as e:
        st.error(f"Erro ao carregar dados do painel: {e}")
    elif senha_prof:
      st.error("Código do Guardião incorreto.")
