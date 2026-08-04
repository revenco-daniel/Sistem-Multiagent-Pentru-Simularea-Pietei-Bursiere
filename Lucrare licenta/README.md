# Sistem Multiagent Adaptiv + Algoritmi Genetici — Simulare Piață Bursieră

Simulator agent-based al unei piețe bursiere: patru tipuri de participanți reali (investitori
retail, investitori instituționali, brokeri/dealeri, market makeri) tranzacționează pe un order
book cu matching continuu, iar un motor de optimizare bazat pe Algoritmi Genetici le evoluează
strategiile pe parcursul mai multor generații simulate. Backend Python (FastAPI), frontend React
(TypeScript, Vite) cu vizualizare live prin WebSocket.

## Inovații față de soluțiile ABM standard

1. **Microstructură cu order book real (LOB)**, nu preț de clearing tip Walrasian (ca în modelul
   clasic Santa Fe). Prioritate preț-timp, fill parțial, spread bid-ask real, adâncime a
   book-ului — semnale de microstructură pe care agenții adaptivi le folosesc explicit în decizii.
2. **Taxonomie de agenți pe niveluri, nu arhetipuri abstracte**: investitor retail (sentiment +
   herding), investitor instituțional (mean-reversion la valoare fundamentală, execuție pe tranșe
   stil TWAP/VWAP), broker/dealer (internalizare de flux client + hedging cu markup — un nivel de
   intermediere absent din majoritatea simulărilor ABM simple), market maker (cotare bid/ask cu
   inventory-skew). Fiecare tip modelează explicit rolul lui real de pe piață.
3. **Adaptivitate pe două niveluri**, arhitectural separate în cod:
   - *Micro-nivel (intra-generație)*: fiecare agent are un mecanism propriu de auto-ajustare
     tick-cu-tick (`within_lifetime_update()`) — încredere/herding social la retail, agresivitate
     de execuție la instituțional, markup adaptiv la broker/dealer, agresivitate de cotare la
     market maker.
   - *Macro-nivel (GA, la fiecare N zile = 1 generație)*: selecție turnir, crossover aritmetic,
     mutație gaussiană cu bounds, elitism — separat per arhetip (nu se încrucișează retail cu
     market maker).
4. **Circuit-breaker cu ancoră fundamentală**: pe lângă banda limit-up/limit-down per-tick (ca la
   bursele reale), o a doua bandă ține prețul tranzacționat într-un interval rezonabil față de
   valoarea fundamentală exogenă — previne divergența nerealistă atunci când o cascadă de tip
   „bulă" (retail momentum + herding) depășește temporar capacitatea de short-selling a pieței.

## Structură

```
backend/    FastAPI + motorul de simulare (piață, agenți, GA)
frontend/   React + TypeScript, dashboard live (Vite)
```

## Prerechizite

- Python 3.11+
- Node.js 20.19+ sau 22.12+ (proiectul a fost dezvoltat/testat și pe Node 22.11 cu Vite 6, dar
  Vite 8+ cu rolldown necesită versiunea minimă exactă)

## Rulare backend

```
cd backend
python -m venv venv
venv\Scripts\activate        # Windows
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

API docs interactive (Swagger): http://localhost:8000/docs

## Rulare frontend

```
cd frontend
npm install
npm run dev -- --port 5173
```

Deschide http://localhost:5173, apasă **Start**.

## Rulare test headless (fără server/frontend)

Util pentru dezvoltare și pentru secțiunea de reproductibilitate a lucrării:

```
cd backend
python scripts/run_headless.py --generations 5 --seed 42
```

## Validare față de piața reală (fapte stilizate)

Panoul "Fapte stilizate" din dashboard (și scriptul CLI `scripts/analyze_stylized_facts.py`)
compară statistici standard din literatura de econofizică (exces de curtoză/cozi grase,
volatility clustering, autocorelația randamentelor) calculate din simulare cu aceleași statistici
calculate pe date reale, preluate live de la Yahoo Finance (fără cheie API, fără pachete
suplimentare instalate). E o comparație **calitativă** a regularităților documentate în
literatură, nu o calibrare cantitativă a simulării față de piața reală — vezi nota afișată sub
tabelul de rezultate.

```
cd backend
python scripts/analyze_stylized_facts.py --generations 15 --symbol ^GSPC
```

## Teste

```
cd backend
pytest
```

## Limitări v1 (decizii de scoping intenționate)

- Fără autentificare, fără bază de date/persistență — starea trăiește doar în memoria procesului
  backend și se pierde la restart. E un tool de simulare/demonstrație, nu un sistem de producție.
- Un singur instrument tranzacționat, proces unic (nu suportă acces concurent multi-utilizator).
- Fără Docker (rulare directă cu cele două comenzi de mai sus e suficient de simplă pentru v1).
- Investitorii instituționali pot face short-selling doar până la propria limită de poziție
  (`position_limit`), nu nelimitat — o simplificare de risc, nu o limitare a modelului economic.
- Broker/dealer-ul internalizează fluxul de ordine al clienților folosind un proxy simplu
  (dezechilibrul recent de tranzacții), nu rutare explicită a ordinelor individuale — o
  simplificare documentată, nu o limitare a arhitecturii de bază.
