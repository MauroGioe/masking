from pathlib import Path
from langchain_community.document_loaders import PyPDFLoader
from gliner import GLiNER
from ollama import chat
import spacy_transformers
import spacy
import re
from collections import namedtuple
import fitz

#base_path = Path(__file__)
base_path = Path(r"C:\Users\mauro\PycharmProjects\mask")
source_path = base_path / "input"

pdf_files = list(source_path.glob("**/*.pdf"))

print(f"Caricamento di {len(pdf_files)} file PDF...")

Sentenza = namedtuple('Sentenza', ['imputato', 'avvocato_difensore', 'numero_sentenza', "anno_sentenza"])
Dati_sens = namedtuple('Dati_sens', ['imputato', 'avvocato_difensore'])
risultati = []


def redaction(pdf_path, pdf_name, data_to_mask):
    doc = fitz.open(pdf_path)
    for page in doc:
        page.wrap_contents()
        # getting the rect boxes which consists the matching email regex
        for data in data_to_mask:
            areas = page.search_for(data)
            # drawing outline over sensitive datas
            [page.add_redact_annot(area, fill=(0, 0, 0)) for area in areas]

        # applying the redaction
        page.apply_redactions()

        # saving it to a new pdf
    doc.save("./redacted/" + pdf_name)


for pdf_path in pdf_files:
    try:
        loader = PyPDFLoader(str(pdf_path))
        docs = loader.load()
        text = docs[0].page_content
        response = chat(model='qwen3:4b', messages=[
            {
                'role': 'user',
                'content': f'Identifica nel seguente testo, se presenti, il nome dell\'imputato, dell\'avvocato difensore, numero e anno della sentenza,'
                           f'tieni conto della prima occorrenza nel testo, se non trovi occorrenze scrivi non presente: Testo:{text}. Ritorna una risposta nel'
                           f'seguente formato: Imputato: risposta \nAvvocato difensore: risposta \nNumero sentenza: risposta \nAnno della sentenza: risposta',
            },
        ])
        print(response.message.content)
        imputato = re.findall(r"Imputato: (.*)[\n,]", response.message.content)[0].strip()
        print(imputato)
        avvocato = re.findall(r"Avvocato difensore: (.*)[\n,]", response.message.content)[0].strip()
        print(avvocato)
        numero = re.findall(r"Numero sentenza: (.*)[\n,]", response.message.content)[0].strip()
        print(numero)
        anno = re.findall(r"Anno della sentenza: (.*)", response.message.content)[0].strip()
        print(anno)
        S = Sentenza(imputato, avvocato, numero, anno)
        D = Dati_sens(imputato,avvocato)
        last_first = " ".join(D.imputato.split(" ")[::-1])
        last_name =  D.imputato.split(" ")[0]
        if D.avvocato_difensore != "non presente":
            augmented_data = (D.imputato, D.avvocato_difensore, last_first, last_name)
        else:
            augmented_data = (D.imputato, last_first, last_name)
        risultati.append(S)
        print(augmented_data)
        redaction(pdf_path, pdf_path.name, augmented_data)
    except Exception as e:
        print(f"Error: {e}")



#model = GLiNER.from_pretrained("urchade/gliner_large-v2.1")

# labels = ["Person", "award", "date", "competitions", "teams"]
# response = chat(model='llama3.2', messages=[
#   {
#     'role': 'user',
#     'content': f'Translate in english the following text: {text}. Do it in the following format, Translation: ',
#   },
# ])
# text_ner=response.message.content.split("Translation:")[1]
# print(response.message.content)


# nlp = spacy.load("en_core_web_trf")
#
# anal_doc = nlp(text_ner)
#
# for ent in anal_doc.ents:
#     print(ent.text, "|", ent.label, "|", spacy.explain(ent.label))

#entities = model.predict_entities(text_ner, labels,threshold=0.05)




