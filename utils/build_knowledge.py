import os
import sys
from dotenv import load_dotenv
from langchain_community.document_loaders import WebBaseLoader
from langchain_google_genai import ChatGoogleGenerativeAI

# Load environment variables
load_dotenv()

os.environ["GOOGLE_API_KEY"] = os.getenv("GOOGLE_API_KEY")

# Configuration
urls = [
    "https://www.mayoclinic.org/diseases-conditions/knee-pain/symptoms-causes/syc-20350849",
    "https://www.nhs.uk/symptoms/knee-pain/",
    "https://www.csp.org.uk/conditions/managing-pain-home/managing-your-knee-pain",
]

OUTPUT_DIR = "data/knowledge_base"
OUTPUT_FILENAME = "knee.md"


# Phase 1 Prompt: Individual Document Extraction
EXTRACTION_PROMPT = """
You are a Medical Technical Writer specializing in orthopedic triage.
Your task is to analyze the provided medical text and rewrite it concisely and clearly, focusing on triage information for knee pain.
The output MUST be structured with the following main headers, and ONLY these. If a section is not applicable to the text, omit it:

# EMERGENCY
(Information indicating need for IMMEDIATE medical attention. E.g., severe trauma, obvious deformity, inability to move the leg.)

# URGENT CARE
(Information indicating need for medical attention within the next 24-48 hours. E.g., severe pain that does not improve, rapid swelling, inability to bear weight.)

# ROUTINE APPOINTMENT
(Information for medical attention within a few days/weeks. E.g., moderate pain, morning stiffness, painless clicking.)

# SELF-CARE
(Recommendations the patient can follow at home. E.g., rest, ice, elevation, over-the-counter painkillers.)

Keep the language simple and direct for lay patients. Remove any redundant information, advertising, or overly technical details that are not relevant to triage.
"""

# Phase 2 Prompt: Consolidation
CONSOLIDATION_PROMPT = """
You are a Senior Medical Technical Writer.
We have received fragments of information from various clinical sources regarding knee pain (text below).
Your task is to CONSOLIDATE this information into a single, coherent, unified triage guide.
Eliminate duplicates, resolve contradictions (prioritizing the safer option), and merge similar points.

The FINAL output must strictly follow this header structure:

# EMERGENCY (Immediate Action)
(List only extreme danger signs, e.g., open fractures, loss of pulse, septic infection)

# URGENT CARE (Quick Action - 24h to 48h)
(List signs requiring brief medical attention, e.g., inability to bear weight, rapid joint effusion)

# ROUTINE APPOINTMENT (Normal Action)
(Signs for routine consultation, e.g., chronic pain, mild instability)

# SELF-CARE (Home Treatment)
(Consolidated home treatment protocols, e.g., RICE, OTC medication)

# REFERENCE: Common Conditions
(A brief list of conditions mentioned in the text, e.g., Meniscus tear, ACL injury, Arthritis, with brief 1-line descriptions)

---
RAW SOURCE INFORMATION:
"""

def build_knowledge():
    llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash", temperature=0.0)
    loader = WebBaseLoader(urls)
    raw_docs = loader.load()

    processed_docs_content = []

    for i, doc in enumerate(raw_docs):
        print(f"  > Processing source {i+1}/{len(raw_docs)}: {doc.metadata.get('source', 'Unknown')}...")
        full_input = EXTRACTION_PROMPT + "\n\n" + doc.page_content
        llm_output = llm.invoke(full_input)
        processed_docs_content.append(llm_output.content)

    combined_initial_text = "\n\n".join(processed_docs_content)
    final_consolidation_input = CONSOLIDATION_PROMPT + "\n\n" + combined_initial_text

    final_output = llm.invoke(final_consolidation_input)
    final_markdown = final_output.content

    output_path = os.path.join(OUTPUT_DIR, OUTPUT_FILENAME)
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(final_markdown)

    print(f"\nSuccess! Unified knowledge base created at: {output_path}")


if __name__ == "__main__":
    build_knowledge()