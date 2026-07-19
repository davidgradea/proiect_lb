# Startup Mentor Agent

Agent conversațional care oferă mentorat pentru fondatori de startup-uri. Combină un
LLM cu tool-uri specializate (runway financiar, SWOT, analiză de piață, analiză
competitori) și o bază de cunoștințe locală interogată prin RAG (retrieval-augmented
generation). Disponibil atât ca aplicație de linie de comandă, cât și ca aplicație web.

## Funcționalități

- **CLI** (`main.py`) — interfață conversațională în terminal, cu statistici de
  tokeni și cost estimat afișate după fiecare răspuns.
- **Aplicație web** (`webapp/app.py`, Flask) — autentificare simplă pe bază de email,
  conversații multiple per utilizator, redenumire/ștergere/export/import conversații.
- **RAG pe bază de cunoștințe locală** (`knowledge/`) — documentele sunt împărțite în
  fragmente, transformate în embeddings și căutate semantic pentru a îmbogăți
  răspunsul modelului cu context relevant.
- **Tool-uri apelabile de model** (`tools/`):
  - `financial_runway` — calculează runway-ul pe baza cash-ului disponibil și a
    burn rate-ului.
  - `swot_analysis` — structurează o analiză SWOT pentru ideea descrisă.
  - `market_analysis` — analiză de piață pe baza industriei și audienței descrise.
  - `competitor_analysis` — comparație cu competitorii menționați.
- **Rutare automată a modelului** — mesajele scurte și simple sunt trimise către un
  model mic/rapid; mesajele substanțiale (lungi sau cu conținut de business) merg
  către modelul principal.
- **Compresie automată a contextului** — când conversația depășește un prag de
  tokeni, turele mai vechi sunt sumarizate automat, păstrând doar ultimele câteva
  ture în clar.

## Arhitectură

| Fișier / director | Rol |
|---|---|
| `agent.py` | Orchestrarea conversației: RAG, apelare tool-uri, selecție model, compresie context |
| `llm_client.py` | Wrapper subțire peste un client OpenAI-compatible |
| `conversation_context.py` | Istoricul conversației, sumarizare, tracking tokeni/cost |
| `document_chunker.py` | Împarte documentele din `knowledge/` în fragmente |
| `embedding_generator.py` / `embeddings_client.py` | Generează și interoghează embeddings pentru RAG |
| `knowledge/` | Baza de cunoștințe (facts, procedures, prompts), fiecare cu propriul `registry.json` |
| `tools/` | Tool-urile pe care modelul le poate apela |
| `webapp/` | Interfața web Flask (rute, șabloane, stocare utilizatori/conversații) |

## Cerințe

- Python 3.9+
- Un endpoint de chat completions compatibil OpenAI (ex: Groq)
- Un endpoint de embeddings compatibil Ollama pentru RAG (implicit unul local)

## Instalare

```bash
pip install -r requirements.txt
cp .env.example .env
```

Completează în `.env` valorile pentru `AZURE_ENDPOINT` și `API_KEY`.

### Variabile de mediu

| Variabilă | Obligatorie | Descriere |
|---|---|---|
| `AZURE_ENDPOINT` | da | URL-ul endpoint-ului OpenAI-compatible pentru chat completions |
| `API_KEY` | da | Cheia API pentru endpoint-ul de mai sus |
| `EMBEDDINGS_ENDPOINT` | nu | Endpoint pentru generarea embeddings-urilor (implicit `http://localhost:11434/api/embeddings`, adică Ollama local) |
| `FLASK_SECRET_KEY` | nu (recomandat pentru webapp) | Cheia de sesiune Flask. Dacă lipsește, se generează una aleatoare la fiecare pornire și toți utilizatorii sunt delogați la fiecare restart al serverului |

## Rulare

**CLI:**
```bash
python main.py
```

**Aplicație web:**
```bash
python webapp/app.py
```
apoi deschide `http://127.0.0.1:5000` în browser.

La prima pornire (oricare din cele două moduri), aplicația generează automat
embeddings pentru documentele din `knowledge/` și le salvează local în
`embeddings.json` — acest fișier nu este ținut în git, deoarece se regenerează
automat la nevoie. Generarea necesită ca `EMBEDDINGS_ENDPOINT` să fie accesibil.

## Loguri

Nivelul implicit de logging pentru CLI (`main.py`) este `INFO`. Pentru a vedea și
detaliile de nivel `DEBUG` (apeluri de tool-uri, selecția modelului per mesaj,
conținutul sumarizărilor), schimbă în `main.py`:

```python
logging.basicConfig(level=logging.DEBUG, ...)
```

## Limitări cunoscute

- Nu există încă o suită de teste automate.
- `webapp/app.py` rulează cu `debug=True` — de dezactivat înainte de orice expunere
  în afara mediului local de dezvoltare.
- Cache-ul de agenți din aplicația web (`_agents`) este ținut în memorie, fără limită
  sau expirare — pe termen lung poate crește nemărginit.
