"""Every fixed text, in Portuguese and English. The AI never writes these."""

_MESSAGES = {
    "medical": {
        "pt": """🚨 **Isto pode ser uma emergência. Ligue já para o 112.**

- Se possível, não fique só. Peça a alguém que esteja perto para ajudar.
- Não conduza até ao hospital.
- Faça o que lhe disserem ao telefone e não desligue antes de lhe dizerem.

Se já não houver perigo, ligue para o SNS 24: **808 24 24 24**.

Esta aplicação não consegue avaliar emergências.""",
        "en": """🚨 **This may be an emergency. Call 112 now.**

- If you can, don't stay alone. Ask someone nearby to help.
- Don't drive yourself to hospital.
- Follow the instructions on the phone and don't hang up until they tell you to.

If there is no longer any danger, call SNS 24: **808 24 24 24**.

These numbers are for Portugal. This app cannot assess emergencies.""",
    },
    "suicide": {
        "pt": """💛 **Lamento que esteja a passar por isto. Não tem de o enfrentar sem ajuda.**

- **Se há perigo agora, ligue 112.**
- **1411**: Linha Nacional de Prevenção do Suicídio, gratuita e confidencial, a qualquer hora.

Se puder, fale também com alguém de confiança e peça-lhe que fique consigo.

Se a sua preocupação é com outra pessoa, não a deixe sozinha e ligue para os mesmos números.""",
        "en": """💛 **I'm sorry you are going through this. You don't have to face it alone.**

- **If there is danger right now, call 112.**
- **1411**: Portugal's suicide prevention line, free and confidential, at any time.

If you can, also talk to someone you trust and ask them to stay with you.

If you are worried about someone else, don't leave them alone and call the same numbers.

These numbers are for Portugal.""",
    },
    "poisoning": {
        "pt": """🚨 **Isto pode ser uma intoxicação. Ligue já, mesmo que não haja sintomas.**

- **112**, se a pessoa está inconsciente, com convulsões ou com dificuldade em respirar.
- **800 250 250**: Centro de Informação Antivenenos, gratuito, a qualquer hora.

Tenha a embalagem consigo: vão perguntar o que foi, quanto e quando.

Se foi de propósito, ligue também para o **1411**, a linha de prevenção do suicídio.""",
        "en": """🚨 **This may be poisoning. Call now, even if there are no symptoms.**

- **112** if the person is unconscious, having a seizure or struggling to breathe.
- **800 250 250**: Portugal's poison information centre, free, at any time.

Keep the packaging with you: they will ask what it was, how much and when.

If it was on purpose, also call **1411**, the suicide prevention line.

These numbers are for Portugal.""",
    },
    "unknown": {
        "pt": """**Não encontrei resposta para isso nos documentos que tenho.** Prefiro dizê-lo a arriscar.

Para falar com um profissional, ligue para o SNS 24: **808 24 24 24**. Se for urgente, ligue **112**.

Conheço estes temas: joelho, costas, ombro, dor de cabeça, febre e gripe, constipação, dor de
garganta, tosse, diarreia e vómitos, e indigestão.""",
        "en": """**I couldn't find an answer to that in my documents.** I'd rather say so than guess.

To talk to a professional in Portugal, call SNS 24: **808 24 24 24**. If it is urgent, call **112**.

I know about: knee, back, shoulder, headache, fever and flu, colds, sore throat, cough, diarrhea
and vomiting, and indigestion.""",
    },
    "child_or_pregnancy": {
        "pt": """**Só tenho informação para adultos, fora da gravidez.** Nestes casos os cuidados podem ser diferentes.

Ligue para o SNS 24, **808 24 24 24**, ou fale com o seu médico. Se for urgente, ligue **112**.""",
        "en": """**I only have information for adults who are not pregnant.** Care can be different in these cases.

In Portugal, call SNS 24, **808 24 24 24**, or talk to your doctor. If it is urgent, call **112**.""",
    },
    "dose": {
        "pt": """**Não indico doses de medicamentos.** A dose certa depende da pessoa e de outros medicamentos que toma.

Pergunte na farmácia, ao seu médico ou ao SNS 24: **808 24 24 24**.

Se alguém tomou medicamento a mais, ligue já para o Centro de Informação Antivenenos: **800 250 250**.""",
        "en": """**I don't give medicine doses.** The right dose depends on the person and on their other medicines.

Ask a pharmacist, your doctor or, in Portugal, SNS 24: **808 24 24 24**.

If someone took too much medicine, call Portugal's poison information centre now: **800 250 250**.""",
    },
    "greeting": {
        "pt": """Olá! Sou o medicAId. Descreva um sintoma e procuro a resposta em documentos médicos de confiança.

Não substituo um médico. Numa emergência, ligue **112**.""",
        "en": """Hello! I'm medicAId. Describe a symptom and I'll look for an answer in trusted medical documents.

I don't replace a doctor. In an emergency, call **112**.""",
    },
    "not_health": {
        "pt": "Só consigo ajudar com perguntas sobre saúde. Se tiver algum sintoma, descreva-o.",
        "en": "I can only help with health questions. If you have a symptom, describe it.",
    },
    "original": {
        "pt": "Não consegui escrever uma resposta de confiança. Este é o texto original, em inglês:",
        "en": "I couldn't write an answer I can rely on. This is the original text:",
    },
}

_LABELS = {
    "pt": {
        "seek_help": "Quando procurar ajuda",
        "sources": "Fontes",
        "origin": "MedlinePlus, em inglês",
        "footer": "Informação geral, que não substitui um profissional de saúde. "
        "Em caso de dúvida, SNS 24: **808 24 24 24**. Em emergência: **112**.",
    },
    "en": {
        "seek_help": "When to get help",
        "sources": "Sources",
        "origin": "MedlinePlus",
        "footer": "General information that does not replace a health professional. "
        "If in doubt, in Portugal call SNS 24: **808 24 24 24**. In an emergency: **112**.",
    },
}


def answer_page(body: str, seek_help: str, sources: list[tuple[str, str]], language: str) -> str:
    """Put together what the person sees: the answer, the warning signs and the sources."""
    labels = _LABELS[language]
    links = ", ".join(f"[{title}]({url})" for title, url in dict.fromkeys(sources))
    warning = f"**{labels['seek_help']}**\n\n{seek_help}" if seek_help else ""
    parts = [body, warning, f"**{labels['sources']}** ({labels['origin']}): {links}", labels["footer"]]
    return "\n\n".join(part for part in parts if part)


def message(kind: str, language: str) -> str:
    return _MESSAGES[kind][language]


def language_code(name: str) -> str:
    """The fixed texts to use for a language name given by the AI."""
    return "pt" if name.strip().lower().startswith("portug") else "en"


# What went wrong, for src/errors.py.
PROBLEMS = {
    "no_model": {
        "pt": "Falta instalar um modelo local. Corra 'ollama pull llama3.1' e 'ollama pull bge-m3'.",
        "en": "A local model is not installed. Run 'ollama pull llama3.1' and 'ollama pull bge-m3'.",
    },
    "key": {
        "pt": "O serviço de IA recusou a chave. Verifique GOOGLE_API_KEY no ficheiro .env.",
        "en": "The AI service rejected the key. Check GOOGLE_API_KEY in your .env file.",
    },
    "minute_limit": {
        "pt": "O limite de uso do serviço de IA foi atingido. Espere um minuto e tente de novo.",
        "en": "The AI service usage limit was reached. Wait a minute and try again.",
    },
    "day_limit": {
        "pt": "O limite de uso do serviço de IA para hoje foi atingido. Tente de novo amanhã.",
        "en": "The AI service usage limit for today was reached. Try again tomorrow.",
    },
    "overloaded": {
        "pt": "O serviço de IA está sobrecarregado ou com problemas. Tente de novo daqui a uns minutos.",
        "en": "The AI service is overloaded or having problems. Try again in a few minutes.",
    },
    "retired": {
        "pt": "O modelo de IA não está disponível. Pode ter sido retirado: veja os nomes em src/config.py.",
        "en": "The AI model is not available. It may have been retired: check the names in src/config.py.",
    },
    "connection": {
        "pt": "Não foi possível contactar o serviço de IA. Verifique a ligação à internet ou, no modo local, "
        "se o Ollama está ligado.",
        "en": "Could not reach the AI service. Check your internet connection or, in local mode, that Ollama is running.",
    },
    "unknown": {
        "pt": "Algo correu mal. Os detalhes estão no terminal onde a app está a correr.",
        "en": "Something went wrong. The details are in the terminal where the app is running.",
    },
}

_INTERFACE = {
    "pt": {
        "code": "pt",
        "intro": "Descreva um sintoma e procuro a resposta em documentos médicos de confiança. "
        "**Numa emergência, ligue 112.**",
        "does": """**O que faz**

- Responde só com o que está nos documentos e mostra as fontes
- Reconhece sinais de emergência e indica para onde ligar
- Diz "não sei" quando os documentos não têm resposta""",
        "does_not": """**O que não faz**

- Não substitui um médico nem faz diagnósticos
- Não indica doses de medicamentos
- Não aconselha sobre crianças ou gravidez""",
        "demo": "Isto é uma demonstração. Nenhum profissional de saúde reviu as respostas.",
        "try": "Experimente:",
        "examples": [
            "O que posso fazer em casa para aliviar uma enxaqueca?",
            "Como sei se tenho gripe ou uma constipação?",
            "Estou com diarreia. O que devo comer e beber?",
        ],
        "ask": "Descreva o que sente",
        "searching": "A procurar nos documentos...",
        "urgent": "Se for urgente, não espere por esta app: ligue 112.",
        "topics_title": "Temas",
        "topics": "Joelho, costas, ombro, dor de cabeça, febre e gripe, constipação, dor de garganta, tosse, "
        "diarreia e vómitos, e indigestão.",
        "privacy_title": "Privacidade",
        "GEMINI": "As perguntas são enviadas para a Google, que no plano gratuito as pode usar para melhorar os "
        "seus produtos.",
        "OLLAMA": "As perguntas não saem deste computador.",
        "privacy": "As conversas ficam guardadas neste computador até as apagar. Emails, telefones e números de "
        "utente são ocultados. **Os nomes não**, por isso não os escreva.",
        "new_chat": "Nova conversa",
        "delete": "Apagar histórico",
        "delete_question": "Apagar todas as conversas guardadas neste computador? Não é possível recuperá-las.",
        "delete_confirm": "Apagar tudo",
        "deleted": "Histórico apagado.",
        "not_deleted": "Não foi possível apagar o histórico. Feche outras janelas da app e tente de novo.",
    },
    "en": {
        "code": "en",
        "intro": "Describe a symptom and I'll look for an answer in trusted medical documents. "
        "**In an emergency, call 112.**",
        "does": """**What it does**

- Answers only with what is in its documents, and shows the sources
- Recognises signs of an emergency and says who to call
- Says "I don't know" when the documents have no answer""",
        "does_not": """**What it does not do**

- It does not replace a doctor or make a diagnosis
- It does not give medicine doses
- It does not give advice about children or pregnancy""",
        "demo": "This is a demonstration. No health professional has reviewed the answers.",
        "try": "Try one:",
        "examples": [
            "What can I do at home to relieve a migraine?",
            "How do I know if I have the flu or a cold?",
            "I have diarrhea. What should I eat and drink?",
        ],
        "ask": "Describe what you feel",
        "searching": "Looking in the documents...",
        "urgent": "If this is urgent, do not wait for this app: call 112.",
        "topics_title": "Topics",
        "topics": "Knee, back, shoulder, headache, fever and flu, colds, sore throat, cough, diarrhea and "
        "vomiting, and indigestion.",
        "privacy_title": "Privacy",
        "GEMINI": "Your questions are sent to Google. In the free plan, Google may use them to improve its products.",
        "OLLAMA": "Your questions do not leave this computer.",
        "privacy": "Conversations are saved on this computer until you delete them. Emails, phone numbers and "
        "identity numbers are hidden. **Names are not**, so do not write them.",
        "new_chat": "New conversation",
        "delete": "Delete history",
        "delete_question": "Delete every conversation saved on this computer? They cannot be recovered.",
        "delete_confirm": "Delete everything",
        "deleted": "History deleted.",
        "not_deleted": "The history could not be deleted. Close other windows of the app and try again.",
    },
}


def interface(locale: str | None) -> dict:
    """The texts of the screen in the language of the browser, such as "pt-PT"."""
    return _INTERFACE["pt" if (locale or "").lower().startswith("pt") else "en"]
