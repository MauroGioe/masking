from pathlib import Path
from langchain_community.document_loaders import PyPDFLoader
from gliner import GLiNER
from ollama import chat
import spacy_transformers
import spacy
import re
from collections import namedtuple
import fitz
import pandas as pd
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
        for data in data_to_mask:
            areas = page.search_for(data)
            # drawing outline over sensitive datas
            [page.add_redact_annot(area, fill=(0, 0, 0)) for area in areas]

        # applying the redaction
        page.apply_redactions()

        # saving it to a new pdf
    doc.save("./redacted/" + pdf_name)
    doc.close()

for pdf_path in pdf_files:
    try:
        loader = PyPDFLoader(str(pdf_path))
        docs = loader.load()
        text = docs[0].page_content
        response = chat(model='qwen3:8b', messages=[
            {
                'role': 'user',
                'content': f'Identifica nel seguente testo, se presenti, il nome dell\'imputato e dell\'avvocato difensore.'
                           f'Appena trovi la prima occorrenza di ciascun dato, fermati e usa quella, se non trovi occorrenze scrivi non presente: Testo:{text}. Rispondi solamente nel'
                           f'seguente formato, se sono presenti più imputati devi ripetere lo schema: Imputato: cognome e nome imputato \nAvvocato difensore: nome e cognome avvocato difensore',
            }
        ]
                        )
        print(response.message.content)
        imputato = [x.strip() for x in re.findall(r"Imputato: (.*)[\n,]", response.message.content)]
        print(imputato)
        avvocato = re.findall(r"Avvocato difensore: (.*)", response.message.content)[0].strip()
        print(avvocato)
        # numero = re.findall(r"Numero sentenza: (.*)[\n,]", response.message.content)[0].strip()
        # print(numero)
        # anno = re.findall(r"Anno della sentenza: (.*)", response.message.content)[0].strip()
        # print(anno)
        for i,imp in enumerate(imputato):
            # S = Sentenza(imp, avvocato, numero, anno)
            D = Dati_sens(imp,avvocato)
            first_last = " ".join(D.imputato.split(" ")[1:]) + " " + D.imputato.split(" ")[0] #tiene conto dei doppi nomi
            last_name =  D.imputato.split(" ")[0]
            if D.avvocato_difensore != "non presente":
                augmented_data = (D.imputato, D.avvocato_difensore, first_last, last_name)
            else:
                augmented_data = (D.imputato, first_last, last_name)
            # risultati.append(S)
            risultati.append(D)
            print(augmented_data)
            # redaction(pdf_path, pdf_path.name, augmented_data)
            if i==0:
                if len(imputato)>1:
                    redaction(pdf_path, "temp_"+pdf_path.name, augmented_data)
                else:
                    redaction(pdf_path, pdf_path.name, augmented_data)

            else:
                new_pdf_path = Path(*[part if part != "input" else "redacted" for part in pdf_path.parts])
                p = Path(new_pdf_path.parts[-1])
                new_pdf_path = new_pdf_path.parent /  p.with_name("temp_" +p.stem + p.suffix)
                redaction(new_pdf_path, pdf_path.name, augmented_data)


    except Exception as e:
        print(f"Error: {e}")


res_df = pd.DataFrame(risultati,columns=Dati_sens._fields)

res_df.to_csv("./risultati.csv")

folder = Path("./redacted")

for file in folder.glob("*temp*.pdf"):
    file.unlink()  # elimina il file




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

#
# import spacy
#
# nlp = spacy.load("it_core_news_lg")
# pdf_path = pdf_files[2]
# print(pdf_path)
# loader = PyPDFLoader(str(pdf_path))
# docs = loader.load()
# text = docs[0].page_content
# anal_doc = nlp(text)
#
# for ent in anal_doc.ents:
#     print(ent.text, ent.label_)
