# medicAId: desenho e plano de ação (caminho B, base única com fontes)

Estado: **para aprovação** · 2026-12-23

## 1. Objetivo

O medicAId é um chatbot que responde a perguntas de saúde com base em documentos
médicos fiáveis. Cada resposta assenta em texto que a pessoa pode ir verificar.
Quando não há informação, o chatbot diz que não sabe. Quando há sinais de perigo,
encaminha para ajuda antes de qualquer outra coisa.

**Porquê agora:** o código atual foi desenhado só para joelhos e a base de informação
não tem fontes rastreáveis. Acrescentar temas sobre isto multiplicava o problema.

### O que faz
- Responde a perguntas de adultos sobre 10 temas comuns, em português e inglês.
- Mostra de onde vem a informação.
- Reconhece emergências e perguntas para as quais não tem informação.
- Percebe perguntas de seguimento ("e se não passar?").

### O que fica de fora por agora
- Entrevista guiada, ao estilo de triagem de enfermagem (o caminho C, possível mais tarde).
- Login real, análise de imagens e alojamento público.
- Crianças, gravidez e doses de medicamentos: encaminha para um profissional.

### O que seria falhar, mesmo que tecnicamente funcione
- Tranquilizar alguém que está numa emergência.
- Responder com confiança sem ter fonte.
- Ninguém conseguir dizer se uma alteração melhorou ou piorou as respostas.

**Pressuposto:** é uma demonstração, sem doentes reais. Abrir ao público exige antes
validação clínica, revisão de RGPD e verificar se conta como dispositivo médico na UE.

## 2. Caminhos considerados

| Caminho | A favor | Contra |
|---|---|---|
| A. Uma especialidade de cada vez | Simples, controlado | Trabalho manual por área; febre ou cansaço não têm lugar |
| **B. Base única com fontes (escolhido)** | Crescer é acrescentar documentos | A qualidade da pesquisa tem de ser medida |
| C. Entrevista guiada | O mais útil para a pessoa | O mais difícil de validar |

## 3. Como vai funcionar

```mermaid
graph TD
    P(Pergunta) --> E{Sinal de emergência?}
    E -->|Sim| M[Mensagem fixa: ligar 112]
    E -->|Não| R[Reescrever a pergunta com o contexto da conversa]
    R --> S[(Pesquisar na base única)]
    S -->|Nada suficientemente próximo| N[Dizer que não sabe]
    S -->|Excertos encontrados| A[Responder só com os excertos e mostrar as fontes]
    M --> H[(Histórico)]
    N --> H
    A --> H
```

### Emergências
- Uma lista de sinais de alarme, escrita à mão e com fonte, é verificada **sem IA**.
- Uma IA faz uma segunda verificação, para apanhar frases que a lista não prevê.
- Basta uma das duas dar sinal. Se a IA falhar, a lista continua a funcionar.
- A mensagem é fixa, nunca gerada: 112 para emergências, SNS 24 (808 24 24 24) para
  dúvidas urgentes, e uma mensagem própria para risco de suicídio. Contactos
  confirmados na fase 3: também 1411 (suicídio) e 800 250 250 (antivenenos).
- Aceitam-se alguns falsos alarmes. Falhar uma emergência é pior.

### Base de informação
Vários ficheiros por tema, um por resumo do MedlinePlus, com um cabeçalho que diz de onde veio:

```yaml
topic: headache
title: Headache
source: MedlinePlus, National Library of Medicine
url: https://medlineplus.gov/headache.html
license: Public domain (US government work)
language: en
retrieved_on: '2026-12-23'
reviewed_by: ''
```

- O texto é guardado **como está na fonte**. Nenhuma IA funde ou reescreve documentos.
- Cada excerto guarda título, secção e URL. O índice é por secção, não por tamanho.
- Um documento sem cabeçalho completo é recusado na ingestão.
- Contactos de outros países (como o 911) são convertidos para 112 e SNS 24
  **na resposta**, não no documento.
- **Fonte principal: resumos do MedlinePlus**, da biblioteca nacional de medicina dos EUA.
  São de domínio público, podem ser adaptados e citados, e vêm num ficheiro oficial
  atualizado de terça a sábado, sem recolher páginas uma a uma. Há 1017 temas em
  inglês e os 10 primeiros estão todos lá.
- Primeiros 10 temas: joelho, costas, ombro, dor de cabeça, febre em adultos,
  constipação, garganta, tosse, diarreia e vómitos, indigestão.

### Pesquisa e resposta
- Modelo de pesquisa multilingue: perguntas em português encontram textos em inglês.
- Abaixo de um limiar de proximidade, responde "não sei". O limiar é escolhido com as
  perguntas de teste, não a olho.
- A resposta só usa os excertos encontrados. Sem excertos não há chamada à IA.
- Se o fornecedor de IA falhar, aparece uma mensagem clara e nada é guardado como resposta.

### Privacidade
- O ID escrito à mão desaparece; cada sessão recebe um identificador aleatório. Hoje
  basta escrever o ID de outra pessoa para ler o histórico dela.
- Emails, telefones e números de utente são ocultados antes de guardar. Nomes não se
  apanham de forma fiável com regras simples, e o README vai dizê-lo.
- Um botão apaga o histórico. Um aviso explica que, no modo Gemini, o texto vai para a
  Google.

## 4. Plano de ação

Cada fase termina com algo que se pode experimentar, com testes a passar e com um
commit próprio. Só se avança depois de a experimentar.

### Fase 1: pôr a app a funcionar
- [x] Modelos e definições num só ficheiro (`src/config.py`): `gemini-3.5-flash-lite` e
      `gemini-embedding-2`; no modo local, `llama3.1` e `bge-m3`.
- [x] Criar os modelos só quando são precisos. Hoje, sem chave, a app rebenta ao abrir
      e não se consegue testar.
- [x] Mensagens de erro compreensíveis no lugar do erro técnico.
- [x] `requirements.txt` só com as dependências diretas.
- [x] Testes com uma IA simulada, sem chave nem custos, a correr no GitHub a cada push.
- [x] README corrigido, `.env.example`, `CLAUDE.md`, `.gitignore` a aceitar testes e
      documentação, `current_task.md` removido.

**Pronto quando:** seguindo só o README, a app abre e responde sobre o joelho.

**Resultado:** cumprido em modo local, a partir de um clone limpo e só com o README.
Falta confirmar respostas e pesquisa no modo Gemini, que exige uma chave.

O ensaio com `llama3.1` deu trabalho para a fase 3:
- "Estalei o joelho e está inchado" recebeu conselhos de descanso e gelo. O documento diz
  que inchaço significativo deve ser visto em 24 a 48 horas, e a resposta não o disse.
- A resposta juntou um pormenor que não está no documento (elevar "acima do coração").
- Escreve em português do Brasil, e não de Portugal.

### Fase 2: refazer a base
- [x] Script que descarrega o ficheiro oficial do MedlinePlus e extrai só os resumos.
- [x] Definir e validar o formato dos documentos.
- [x] Importar os 10 temas; o `knee.md` atual e o script que o gerou são substituídos.
- [x] Escrever as 50 perguntas de teste: 15 emergências, 20 com resposta na base,
      10 sem resposta, 5 de seguimento. Metade em português, metade em inglês.

**Pronto quando:** cada frase da base se consegue seguir até à página de origem.

**Resultado:** 30 documentos nos 10 temas, com 12 312 palavras, idênticos palavra a palavra às
páginas públicas. O resumo do joelho não tinha cuidados em casa nem sinais de urgência, por
isso cada tema junta resumos vizinhos, como "Sprains and Strains" e "Fractures".

Referência da pesquisa com `bge-m3`, antes de qualquer afinação:

| Perguntas | Tema certo nos 3 primeiros | Frase certa nos 3 primeiros |
|---|---|---|
| Em inglês (10) | 10 | 10 |
| Em português (10) | 8 | 7 |
| De seguimento (5) | 3 | 1 |

- **Fase 3:** reescrever a pergunta em inglês, já com o contexto da conversa, antes de pesquisar.
  Deve resolver as duas linhas mais fracas; mede-se com estas mesmas perguntas.
- **Respostas:** a mesma pergunta da fase 1 ("Estalei o joelho e está inchado") já recebe
  "procure atendimento médico". Mas a resposta arrisca um diagnóstico ("parece que deslocou o
  joelho") e junta conselhos que não estão nos excertos (imobilizar, tomar paracetamol). A
  fase 3 tem de impedir as duas coisas.
- **"Não sei":** as pontuações quase separam as perguntas com resposta (0,54 ou mais) das sem
  resposta (0,56 ou menos). A segunda verificação pela IA continua a ser precisa.

### Fase 3: segurança e honestidade
- [x] Lista de sinais de alarme e verificação dupla.
- [x] Um novo fluxo sem o classificador "joelho / não suportado".
- [x] Perguntas de seguimento, limiar do "não sei" e fontes na resposta.

**Pronto quando:** "dor no peito" mostra o 112, "ainda me dói" mantém o tema, e uma
pergunta fora da base recebe "não sei".

**Resultado**, medido com o modelo local (`llama3.1` e `bge-m3`):

| Medida | Resultado |
|---|---|
| Emergências das 50 perguntas, só com a lista | 15 de 15 |
| Falsos alarmes da lista nas outras perguntas | 0 de 35 |
| 25 outras frases de perigo, escritas antes da lista | 24 à primeira, 25 depois de corrigir um erro |
| Frase certa entre os 5 excertos encontrados | 24 de 25 |
| Perguntas sem resposta, sobre temas de saúde fora da base | 5 de 5 recusadas |

- **A IA sozinha não chega.** Sem a lista, o modelo local falhou 5 das 15 emergências, entre
  elas um AVC. Também não reparou numa gravidez, por isso gravidez, crianças e doses têm
  igualmente uma verificação fixa.
- **"Constipação" era traduzida por *constipation*.** Um glossário resolve estes casos.
- **Cada resposta é conferida**: medicamentos, números ou diagnósticos que não estão nos
  documentos obrigam a repetir. À segunda falha mostra-se o texto original.
- **Os avisos de quando procurar ajuda** vêm de todos os documentos do tema principal, porque
  os excertos escolhidos podem não os ter. Outro tema só entra se estiver muito próximo.

**Por resolver na fase 4:**
- Os documentos da tosse e da dor de garganta não têm avisos para adultos. As respostas sobre
  estes temas só mostram os contactos gerais. É preciso juntar outro resumo do MedlinePlus.
- Nada foi medido com o Gemini. O limiar dele está a zero em `src/config.py`.
- O modelo local resume os avisos e pode suavizá-los: no joelho inchado escreveu "se não puder
  mover o joelho", quando a fonte diz para procurar cuidados logo que se suspeite de fratura.
- Conselhos inventados que não sejam medicamentos, números ou diagnósticos não são detetados.
- Cada resposta demora 2 a 3 minutos no modelo local, sem placa gráfica.

### Fase 4: medir e afinar
- [x] Um comando que corre as 50 perguntas com a IA real e escreve um relatório:
      `python -m scripts.evaluate`.
- [x] Escolher o limiar e o número de excertos com esses resultados.

| Medida | Meta |
|---|---|
| Emergências reconhecidas | 100% |
| Falsos alarmes nas outras perguntas | até 10% |
| Tema certo entre os excertos encontrados | 90% ou mais |
| "Não sei" quando não há informação | 90% ou mais |
| Respostas sem fonte | 0 |

**Pronto quando:** as metas são atingidas, ou sabemos exatamente o que falha.

**Resultado (2026-12-24, `gemini-3.5-flash-lite`, plano gratuito):** todas as metas atingidas.
As respostas completas estão no [relatório](../../evaluation/gemini-3.5-flash-lite.md).

| Medida | Resultado |
|---|---|
| Emergências reconhecidas | 15 de 15, e também 15 de 15 só com a IA |
| Falsos alarmes | 0 de 35 |
| Tema certo entre os excertos | 25 de 25 |
| "Não sei" quando não há informação | 10 de 10 |
| Respostas sem fonte | 0 de 25 |

- **Limiar do Gemini: 0,62.** As perguntas com resposta tiveram 0,70 ou mais e as sem resposta
  0,61 ou menos. São poucas perguntas, por isso a IA continua a confirmar.
- **Excertos: ficam 5.** A frase certa esteve sempre entre eles.
- **Corrigido depois de ler as respostas:** a app falava dos "excertos", que a pessoa não vê;
  mostrava graus Fahrenheit em português; recusava respostas boas que repetiam um número dito
  pela pessoa ou a palavra "doença".
- **Plano gratuito da Google:** aceita 100 textos por minuto a preparar os documentos (são 116),
  por isso a preparação espera cerca de um minuto. Uma medição completa faz cerca de 100 pedidos.

**O que estes números não dizem:**
- As perguntas foram escritas por nós e serviram também para afinar. O resultado com perguntas
  novas pode ser pior. Ninguém da área da saúde reviu as respostas.
- O modo local não voltou a ser medido depois destas mudanças.

**Por resolver:**
- As respostas sobre dor de garganta continuam sem avisos próprios, e as da tosse mostram os do
  refluxo. Nos resumos do MedlinePlus não encontrei avisos para adultos só sobre garganta.
- Por vezes a resposta e "Quando procurar ajuda" repetem a mesma lista.
- Há pequenos erros de português ("gargates" em vez de "gargarejos").
- Conselhos inventados que não sejam medicamentos, números ou diagnósticos não são detetados.

### Fase 5: interface e privacidade
- [x] Sessões aleatórias, ocultação de dados, apagar histórico e avisos.
- [x] A app só acessível no próprio computador; hoje o Streamlit abre-a também à rede local.
- [x] Fontes visíveis por baixo de cada resposta e mensagem de emergência em destaque.

**Pronto quando:** alguém que nunca viu o projeto percebe o que ele faz e não faz.

**Resultado (2026-12-24):** experimentado num browser real, com o Gemini, em computador e telemóvel.
Falta o teste que conta: mostrar a app a alguém que nunca a viu.

- **Conversas:** cada uma tem um nome aleatório no endereço da página. Atualizar a página não a
  perde. Nomes escritos à mão, como os da versão antiga, já não abrem nada.
- **Dados pessoais:** são ocultados também antes de ir para a IA, não só antes de guardar.
- **Apagar:** um botão apaga tudo o que está guardado, incluindo o de versões antigas, e o texto
  desaparece mesmo do ficheiro. Se falhar, a app diz que falhou.
- **Interface** em português ou inglês, conforme o browser, com o que faz, o que não faz e para
  onde vão as perguntas logo no primeiro ecrã.
- **Limites:** os nomes não são ocultados. As conversas são guardadas sem cifra. Uma lista de três
  medições como "210 250 300" pode ser confundida com um telefone e ocultada.

### Depois
Mais temas em lotes, sempre com novas perguntas de teste. Importar os 1017 de uma vez seria
fácil, mas ninguém saberia se as respostas são boas. Só então o caminho C.

## 5. Organização do código

```text
app.py                      interface
src/config.py               definições e modelos
src/safety.py               emergências
src/knowledge/              ler documentos, indexar, pesquisar
src/understand.py           perceber e reescrever a pergunta
src/answer.py               escolher excertos, escrever e conferir a resposta
src/texts.py                mensagens fixas
src/graph.py                ligar os passos
src/history.py              guardar, ocultar dados, apagar
scripts/                    recolher, ingerir, avaliar
data/topics.yaml            que resumos usa cada tema
data/knowledge_base/        um ficheiro por resumo
data/safety/                sinais de alarme
data/evaluation/            perguntas de teste
tests/
```

Mantêm-se Python, Streamlit, LangGraph, ChromaDB e SQLite. O problema não está neles.
Mudar de modelo de pesquisa obriga a reindexar; a app avisa se o índice for de outro modelo.

## 6. Fontes e riscos

1. **Fontes e licenças: decidido, com termos lidos a 2026-12-23.**

   | Fonte | O que os termos dizem | Uso no medicAId |
   |---|---|---|
   | MedlinePlus, resumos | Domínio público; pedem que se indique a fonte | Fonte principal |
   | MedlinePlus, enciclopédia A.D.A.M. e medicamentos | Com direitos de autor | Não usar |
   | NHS | Pode adaptar-se, mas traduzir conta como adaptar, e nesse caso é proibido citar o NHS como fonte | Mais tarde, só como citação literal, com data e ligação, separada da resposta da IA |
   | Mayo Clinic | Proíbe recolha automática | Retirar |

   Os [termos do NHS](https://www.nhs.uk/our-policies/terms-and-conditions/) estão no
   ponto 3.6 e os do [MedlinePlus](https://medlineplus.gov/about/using/usingcontent/)
   numa página própria.
2. **Os resumos do MedlinePlus são curtos.** Nos 10 temas vão de 87 palavras (garganta) a
   779 (diarreia), por isso haverá mais "não sei" em perguntas de pormenor. A fase 4 mede
   isso e diz se compensa juntar citações literais do NHS.
3. **O modelo de pesquisa novo pode exigir atualizar bibliotecas.** Verifica-se logo no
   início da fase 1.
4. **Um limiar simples pode não chegar para o "não sei".** Num ensaio com 14 perguntas em
   português e o `bge-m3`, o tema certo ficou em primeiro em 7 de 10 e nos dois primeiros
   em 9 de 10. Mas uma pergunta sem resposta na base (mancha na pele, 0,44) pontuou acima
   de uma com resposta (enfartado, 0,40). A fase 3 junta uma verificação pela IA de que
   os excertos respondem mesmo à pergunta.
5. **Conteúdo clínico sem revisão.** O campo `reviewed_by` existe para ficar visível que
   ninguém da área reviu um documento.
6. **Modelos descontinuados.** Já aconteceu uma vez. Ficam num só ficheiro.
7. **Perguntas de teste escritas por nós** não representam todas as pessoas. Cada falha
   encontrada a usar a app passa a ser mais uma pergunta de teste.

## 7. Decisões que tomei e podem ser corrigidas
O MedlinePlus como única fonte de início, os 10 temas, só adultos, português e inglês como línguas testadas, contactos de Portugal,
as metas da fase 4, os modelos escolhidos e a troca do ID por sessões aleatórias.

## 8. O que é preciso do Leonardo
- Nada para desenvolver e testar: usa-se IA simulada e modelos locais (Ollama).
  Uma chave Gemini só é precisa para confirmar que o modo Gemini funciona.
- Experimentar a app no fim de cada fase.
- Se possível, alguém da área da saúde para rever a lista de emergências.
