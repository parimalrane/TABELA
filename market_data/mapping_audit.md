# TABELA Full-Stack Mapping Audit Packet
**Market Date:** `2026-12-03`
**Coverage:** `theme_etf_mapping.csv` (61 themes) | `macro_theme_mapping.csv` (126 mappings) | `industry_theme_mapping.csv` (111 industries) | `stock_theme_mapping.csv` (413 stocks) | `unclassified_overrides.csv` (3 overrides)

---

## Prompt for Any LLM / AI Agent (Copy-Paste This Whole File)

> You are reviewing the thematic mapping sheets for **TABELA**, a US equity swing-trading market scanner.
> Review the current mappings and raw data gaps below using your knowledge of **current Wall Street themes, major recent IPOs (e.g., SpaceX, Anthropic, Stripe, Databricks, etc.), and liquid US thematic ETFs**.
>
> **TABELA Mapping Rules:**
> 1. `data/theme_etf_mapping.csv` — format: `Theme,"[SPDR] ETF1, ETF2",Description`. Keep **1–2 liquid, pure-play ETFs** per theme (avoid redundant overlapping ETFs, leveraged/inverse ETFs, bond/dividend/country ETFs). Flag any major Wall Street theme that is missing entirely.
> 2. `data/macro_theme_mapping.csv` — format: `Narrative_Theme,Benchmark_ETF_Theme`. Maps granular micro-themes to a parent theme in `theme_etf_mapping.csv`.
> 3. `data/industry_theme_mapping.csv` — format: `Industry,Theme,Confidence,Last_Reviewed`. Maps Zacks Industry names to themes.
> 4. `data/stock_theme_mapping.csv` — format: `Ticker,Theme`. Explicit stock-level overrides for major narrative leaders, multi-theme stocks, or **new IPOs** whose Zacks industry is missing or too generic.
>
> **HARD CONSTRAINT (Input Feed Universe):**
> The user's Zacks Stocks and ETF input files are fixed and cannot be changed manually.
> - **ONLY suggest ETFs** that appear in the Current Snapshot or **Section 1B** (verified present in the Zacks ETF feed).
> - **ONLY suggest Stock tickers** that appear in **Sections 3A–3E** (verified present in the Zacks Stock feed).
> - Never propose ETFs or stock tickers outside the user's Zacks feed.
>
> **Please respond with:**
> 1. **Suggested Additions / Updates** grouped by CSV filename, with exact copy-paste CSV rows and a 1-line reason for each (strictly from the verified tickers in this packet).
> 2. **Narrative Drift & Rollup Audit (IMPORTANT):** Review **Section 1D** (`macro_theme_mapping.csv` rollups), **Section 2B–2C** (`industry_theme_mapping.csv`), **Section 3C–3D** (both Bullish & Bearish unpinned stocks), and **Section 3F** (existing `stock_theme_mapping.csv` grouped by theme). Flag any stock, industry, or micro-theme rollup whose **current Wall Street narrative has shifted** (e.g., EV → Robotics/AI, Crypto Miners → AI Data Centers, Utilities → AI Power/Nuclear, Legacy Tech → AI Infrastructure).
> 3. **Suggested Removals** for stale/delisted tickers (Section 3E) or missing ETFs (Section 1A).
> 4. If a major Wall Street theme (e.g., Quantum Computing) has stocks in Layer 3 but no pure-play ETF in Section 1B, map its `Narrative_Theme` to the closest existing `Benchmark_ETF_Theme` in `macro_theme_mapping.csv`.

---

## Current `data/theme_etf_mapping.csv` Snapshot
| Theme | Top_ETFs | Description |
| --- | --- | --- |
| Semiconductors | [XLK] SMH, SOXX | Semiconductor Chips & Equipment |
| Software | [XLK] IGV, XSW | Application & System Software |
| Cybersecurity | [XLK] CIBR, HACK | Cybersecurity Pure-Plays |
| Cloud Computing | [XLK] CLOU, SKYY | Cloud Computing & SaaS |
| Cloud Infrastructure | [XLK] CLOU, WCLD | Cloud Infrastructure Pure-Plays |
| Enterprise Cloud | [XLK] CLOU, SKYY | Enterprise Cloud Pure-Plays |
| Communications Cloud | [XLK] CLOU, FCOM | Cloud Communications |
| Memory | [XLK] DRAM | Memory & Data Storage Pure-Play |
| Artificial Intelligence | [XLK] AIQ, BOTZ | AI & Robotics Thematic Pure-Plays |
| AI Servers | [XLK] SMH, AIQ | AI Hardware & Compute |
| AI Compute | [XLK] SMH, AIQ | AI Compute Pure-Plays |
| Data Infrastructure | [XLK] IGV, CLOU | Data Software Infrastructure |
| Developer Infrastructure | [XLK] IGV, CLOU | Developer & DevOps Software |
| Optical Networking | [XLK] SMH, IYW | Optical Networking & Hardware |
| Digital Assets | [XLK] BITQ, BLOK | Crypto Assets & Blockchain |
| Digital Assets Infrastructure | [XLK] BITQ | Crypto Infrastructure & Miners |
| Internet | [XLC] FDN | Internet Pure-Play |
| E Commerce Infrastructure | [XLC] FDN | E-Commerce Pure-Plays |
| Telecom | [XLC] IYZ, VOX | Telecom Pure-Plays |
| Biotech | [XLV] XBI, IBB | Biotechnology Pure-Plays |
| Biotechnology | [XLV] XBI, IBB | Biotechnology Pure-Plays |
| Medical Devices | [XLV] IHI | Medical Devices Pure-Plays |
| Pharma | [XLV] XPH, IHE | Pharmaceutical Pure-Plays |
| Pharmaceuticals | [XLV] XPH, IHE | Pharmaceutical Pure-Plays |
| Healthcare | [XLV] IHI, XBI | Healthcare Sub-industries |
| Exploration | [XLE] XOP, IEO | Oil & Gas Exploration & Production Pure-Play |
| Refining & Marketing | [XLE] CRAK | Oil Refiners Pure-Play |
| Oil Services | [XLE] OIH, XES | Oilfield Equipment & Services Pure-Play |
| Natural Gas | [XLE] FCG, UNG | Natural Gas Pure-Plays |
| Uranium Mining | [XLU] URNM, URA | Uranium Miners Pure-Play |
| Nuclear Infrastructure | [XLU] NLR, URNM | Nuclear Power & Fuel Pure-Play |
| Solar Infrastructure | [XLU] TAN | Solar Pure-Play |
| Gold Mining | [XLB] GDX, GDXJ | Gold Miners & Junior Miners Pure-Play |
| Silver Mining | [XLB] SIL, SILJ | Silver Miners Pure-Play |
| Copper Mining | [XLB] COPX | Copper Miners Pure-Play |
| Rare Earth/Lithium | [XLB] LIT, REMX | Lithium & Critical Materials |
| Agribusiness | [XLB] MOO | Agribusiness Pure-Plays |
| Banking | [XLF] KRE, KBE | Regional & Commercial Banking Pure-Plays |
| Digital Banking | [XLF] ARKF | Fintech & Digital Banking |
| Digital Payments | [XLF] ARKF | Payment Processors Pure-Play |
| Insurance | [XLF] KIE, IAK | Insurance Pure-Plays |
| Specialty Finance / Debt Collection | [XLF] KRE | Specialty Finance |
| Financial Services | [XLF] KRE, KCE | Capital Markets & Banking |
| Aerospace & Defense | [XLI] ITA, XAR | Aerospace & Defense Pure-Plays |
| Space Infrastructure | [XLI] ARKX, ITA | Space & Satellite Pure-Plays |
| Infrastructure | [XLI] PAVE, IGF | Infrastructure Pure-Plays |
| Building Materials | [XLI] PAVE, ITB | Building Products & Materials |
| Industrial Automation | [XLI] ROBO, BOTZ | Robotics & Factory Automation |
| Transportation/Shipping | [XLI] IYT, XTN | Freight, Dry Bulk & Maritime |
| Transportation Platform | [XLI] IYT | Transportation |
| AI Power Infrastructure | [XLI] GRID, ZAP | Electrical Grid & AI Power Infrastructure |
| Retail | [XLY] XRT | Retail Pure-Play |
| Footwear/Apparel | [XLY] XRT | Apparel & Footwear |
| Homebuilders | [XLY] XHB, ITB | Home Construction Pure-Plays |
| Restaurants | [XLY] PEJ | Restaurants & Dining |
| Consumer Staples | [XLP] IYK | Food & Consumer Products |
| REITs | [XLRE] VNQ, IYR | Real Estate Investment Trusts |
| Industrials | [XLI] XLI | Broad Industrials & Machinery |
| Utilities | [XLU] XLU, VPU | Utilities |
| Quantum Computing | [XLK] QTUM | Quantum Computing Pure-Plays |
| Automotive Technology | [XLY] DRIV | Automotive & EV Technology |


---

## Layer 1: Themes & ETFs

### 1A. Missing / Broken ETFs in `theme_etf_mapping.csv` (Not Found in Latest Zacks ETF Feed)
_None found._


### 1B. Unmapped Institutional ETFs in Zacks Feed (Top 25 Bullish + Bottom 15 Bearish + Top 15 AUM)
| Ticker | ETF Name | 1M % | 3M % | AUM |
| --- | --- | --- | --- | --- |
| BUG | Global X Cybersecurity ETF | +21.1% | +36.1% | $2.8B |
| WCBR | WisdomTree Cybersecurity Fund | +19.2% | +34.4% | $272M |
| IHAK | iShares Cybersecurity and Tech ETF | +20.1% | +32.6% | $1.3B |
| BBH | VanEck Biotech ETF | +4.5% | +9.5% | $572M |
| FSTA | Fidelity MSCI Consumer Staples Index ETF | +3.3% | +9.4% | $1.6B |
| VDC | Vanguard Consumer Staples Index Fund ETF Shares | +3.4% | +9.2% | $8.3B |
| RTH | VanEck Retail ETF | +3.4% | +6.9% | $263M |
| FBT | First Trust NYSE Arca Biotechnology Index Fund | +4.1% | +5.0% | $3.2B |
| ESPO | VanEck Video Gaming and eSports ETF | +4.4% | +4.6% | $258M |
| KXI | iShares Global Consumer Staples ETF | +2.0% | +6.9% | $1.2B |
| RSPS | Invesco S&P 500 Equal Weight Consumer Staples ETF | +3.5% | +4.8% | $266M |
| UTES | Virtus Reaves Utilities ETF | +2.4% | +5.1% | $1.1B |
| IYC | iShares U.S. Consumer Discretionary ETF | +3.2% | +4.2% | $1.5B |
| RSPU | Invesco S&P 500 Equal Weight Utilities ETF | +2.6% | +4.8% | $559M |
| JXI | iShares Global Utilities ETF | +2.8% | +4.5% | $332M |
| IDU | iShares U.S. Utilities ETF | +2.6% | +4.6% | $1.4B |
| FUTY | Fidelity MSCI Utilities Index ETF | +2.6% | +4.2% | $2.1B |
| FTXH | First Trust NASDAQ Pharmaceuticals ETF | +1.4% | +5.4% | $1.1B |
| JETS | U.S. Global Jets ETF | +4.8% | +1.8% | $812M |
| KBWP | Invesco KBW Property & Casualty Insurance ETF | +1.4% | +5.1% | $356M |
| RSPH | Invesco S&P 500 Equal Weight Health Care ETF | +0.3% | +6.0% | $1.3B |
| IXJ | iShares Global Healthcare ETF | +0.2% | +5.8% | $4.7B |
| PPH | VanEck Pharmaceutical ETF | +1.3% | +4.1% | $829M |
| NFRX | Harrison Street Infrastructure Active ETF | +1.9% | +3.4% | $245M |
| REZ | iShares Residential and Multisector Real Estate ETF | +3.2% | +2.0% | $868M |
| VHT | Vanguard Health Care Index Fund ETF Shares | -0.3% | +5.0% | $20.8B |
| SCHH | Schwab U.S. REIT ETF | +0.8% | +0.3% | $12.4B |
| VFH | Vanguard Financials Index Fund ETF Shares | -1.7% | -4.2% | $13.4B |
| VDE | Vanguard Energy Index Fund ETF Shares | -6.2% | -3.7% | $10.7B |
| AMLP | Alerian MLP ETF | -3.1% | -8.0% | $12.2B |
| IGM | iShares Expanded Tech Sector ETF | -2.8% | -9.2% | $10.0B |
| BAI | iShares A.I. Innovation and Tech Active ETF | -1.2% | -13.0% | $11.8B |
| VGT | Vanguard Information Technology Index Fund ETF Shares | -5.4% | -9.7% | $133.3B |
| FTEC | Fidelity MSCI Information Technology Index ETF | -5.4% | -9.7% | $19.3B |
| PHYMF | iShares Physical Metals PLC | -4.1% | -15.9% | $30.0B |
| GLDM | SPDR Gold MiniShares Trust | -4.6% | -16.4% | $28.1B |
| GLD | SPDR Gold Shares | -4.6% | -16.4% | $121.4B |
| IAU | iShares Gold Trust | -4.6% | -16.4% | $54.3B |
| AIS | VistaShares Artificial Intelligence Supercycle ETF | -5.9% | -18.0% | $703M |
| MGNR | American Beacon GLG Natural Resources ETF | -5.4% | -20.0% | $1.1B |
| PICK | iShares MSCI Global Metals & Mining Producers ETF | -5.8% | -21.2% | $2.0B |
| GLTR | abrdn Physical Precious Metals Basket Shares ETF | -5.3% | -22.4% | $2.1B |
| CPER | United States Copper Index Fund | -12.3% | -15.4% | $629M |
| XME | State Street SPDR S&P Metals & Mining ETF | -5.7% | -22.9% | $3.2B |
| PBW | Invesco WilderHill Clean Energy ETF | -8.1% | -22.5% | $258M |
| SLVP | iShares MSCI Global Silver and Metals Miners ETF | -0.6% | -31.2% | $702M |
| ICOP | iShares Copper and Metals Mining ETF | -7.8% | -25.7% | $355M |
| SLVR | Sprott Silver Miners & Physical Silver ETF | -2.5% | -34.5% | $516M |
| SETM | Sprott Critical Materials ETF | -5.0% | -33.5% | $364M |
| SIVR | abrdn Physical Silver Shares ETF | -7.4% | -31.4% | $3.0B |
| SLV | iShares Silver Trust | -7.4% | -31.4% | $22.6B |
| URNJ | Sprott Junior Uranium Miners ETF | -5.8% | -39.4% | $277M |
| PDBC | Invesco Optimum Yield Diversified Commodity Stratgy No | -30.8% | -29.9% | $7.1B |


### 1C. Themes Across Mapping CSVs With No Row in `theme_etf_mapping.csv`
| Theme | Source | Stocks Mapped |
| --- | --- | --- |
| Broad | macro_theme_mapping.csv | 3 |
| Business Services | industry_theme_mapping.csv | 16 |
| Consumer Discretionary | industry_theme_mapping.csv | 30 |
| Broad | stock_theme_mapping.csv | 3 |


### 1D. `macro_theme_mapping.csv` Rollup Audit (Parent ETF Theme → Micro/Narrative Themes)
| Benchmark_ETF_Theme | Count | Narrative Themes Rolling Up Here |
| --- | --- | --- |
| Infrastructure | 18 | Solar Infrastructure, Alternative Energy, Fuel Cell Infrastructure, Energy Infrastructure, Electronics Manufacturing, Industrial Automation, Steel Production, Aluminum Production, Infrastructure, Homebuilders, Building Materials, Electrical Infrastructure, Equipment and services, Steel Manufacturing, Materials/Metals, Chemicals, Batteries, Specialty Materials & Paper |
| Software | 15 | SaaS Platform, Cybersecurity, Data Infrastructure, Developer Infrastructure, Digital Assets Infrastructure, Digital Payments, Software, Digital Health, Professional Services, IT Services, Digital Assets, Business Software, Insurance Technology, Real Estate Technology, Education |
| Artificial Intelligence | 12 | AI Infrastructure, AI Accelerators, AI Compute, AI ASIC, AI Servers, AI Networking, AI Connectivity, AI Sensors, Autonomous Driving AI, AI Platform, Autonomous Mobility, Artificial Intelligence |
| Semiconductors | 11 | Semiconductor Equipment, Semiconductor Analytics, Semiconductor Testing, Memory, Wireless Chips, Foundry, Optical Networking, Data Storage, Semiconductors, Optical Infrastructure, Semiconductor IP |
| Internet | 9 | Mobile Adtech, Digital Advertising, Social Media Platform, E Commerce Infrastructure, Internet, Sports Betting Data & Technology, Leisure and Entertainment, Media Distribution, Connected Consumer Devices |
| Exploration | 7 | Integrated Energy, Oil Services, Exploration, Refining & Marketing, Oilfield Chemicals & Data Analytics, Energy, Energy Logistics & Fuel Distribution |
| Aerospace & Defense | 6 | Defense Software, Defense Systems, Defense Drone Systems, Space Infrastructure, Aerospace & Defense, Specialty Alloys / Aerospace Materials |
| Banking | 5 | Digital Banking, Banking, Specialty Finance / Debt Collection, Asset Management, Financial Services |
| Cloud Computing | 4 | Cloud Infrastructure, Enterprise Cloud, Communications Cloud, Cloud Computing |
| Telecom | 4 | Telecom, Telecom Infrastructure, Communication Infrastructure, Private Wireless Infrastructure |
| Medical Devices | 3 | Medical Devices, Diagnostics, Life Sciences Tools |
| Pharma | 3 | Pharma, Pharmaceuticals, GLP-1 Weight Loss |
| Transportation/Shipping | 3 | Transportation Platform, Delivery Platform, Travel Platform |
| Biotech | 2 | Biotech, Biotechnology |
| Healthcare | 2 | Healthcare Services, Food Safety |
| Natural Gas | 2 | Natural Gas, LNG / Natural Gas Export Infrastructure |
| Retail | 2 | Footwear/Apparel, Discount Retail |
| Uranium Mining | 2 | Nuclear Infrastructure, Uranium Mining |
| AI Power Infrastructure | 1 | AI Power Infrastructure |
| Agribusiness | 1 | Agribusiness |
| Automotive Technology | 1 | Automotive Technology |
| Broad | 1 | Consumer Momentum |
| Consumer Staples | 1 | Consumer Staples |
| Copper Mining | 1 | Copper Mining |
| Digital Assets | 1 | Retail Trading Platform |
| Gold Mining | 1 | Gold Mining |
| Industrials | 1 | Industrials |
| Insurance | 1 | Insurance |
| Quantum Computing | 1 | Quantum Computing |
| REITs | 1 | REITs |
| Rare Earth/Lithium | 1 | Rare Earth/Lithium |
| Restaurants | 1 | Restaurants |
| Silver Mining | 1 | Silver Mining |
| Utilities | 1 | Utilities |


---

## Layer 2: Industries (`data/industry_theme_mapping.csv`)

### 2A. Unmapped Zacks Industries Currently Falling Into `Unclassified`
_None found._


### 2B. `LOW` / `MEDIUM` Confidence Industry Mappings (Due for Re-Review)
| Industry | Current Theme | Confidence | Last_Reviewed |
| --- | --- | --- | --- |
| Electronics - Miscellaneous Products | Semiconductor Equipment | MEDIUM | 2026-07-02 |
| Leisure and Recreation Services | Leisure and Entertainment | MEDIUM | 2026-07-02 |
| Business - Information Services | Business Software | MEDIUM | 2026-07-10 |
| Automotive - Original Equipment | Automotive Technology | MEDIUM | 2026-07-10 |
| Schools | Education | LOW | 2026-07-10 |
| Financial - Investment Management | Financial Services | MEDIUM | 2026-07-18 |
| Gaming | Leisure and Entertainment | MEDIUM | 2026-07-25 |
| Chemical - Specialty | Infrastructure | MEDIUM | 2026-10-25 |
| Chemical - Diversified | Infrastructure | MEDIUM | 2026-10-25 |
| Containers - Paper and Packaging | Infrastructure | MEDIUM | 2026-10-25 |
| Containers - Metal and Glass | Infrastructure | MEDIUM | 2026-10-25 |
| Paper and Related Products | Infrastructure | MEDIUM | 2026-10-25 |
| Metal Products - Procurement and Fabrication | Infrastructure | MEDIUM | 2026-10-25 |
| Security and Safety Services | Infrastructure | MEDIUM | 2026-10-25 |
| Industrial Services | Infrastructure | MEDIUM | 2026-10-25 |
| Pollution Control | Infrastructure | MEDIUM | 2026-10-25 |
| Computer - Peripheral Equipment | Semiconductors | MEDIUM | 2026-10-25 |
| Computer - Integrated Systems | Software | MEDIUM | 2026-10-25 |
| Business - Services | Software | MEDIUM | 2026-10-25 |
| Consulting Services | Software | MEDIUM | 2026-10-25 |
| Hotels and Motels | Leisure and Entertainment | MEDIUM | 2026-10-25 |
| Audio Video Production | Media Distribution | MEDIUM | 2026-10-25 |
| Toys - Games - Hobbies | Retail | MEDIUM | 2026-10-25 |
| Leisure and Recreation Products | Leisure and Entertainment | MEDIUM | 2026-11-26 |
| Consumer Products - Discretionary | Consumer Discretionary | MEDIUM | 2026-11-26 |
| Diversified Operations | Industrial Automation | MEDIUM | 2026-11-26 |
| Staffing Firms | Business Services | MEDIUM | 2026-11-26 |
| Advertising and Marketing | Digital Advertising | MEDIUM | 2026-11-26 |
| Furniture | Consumer Discretionary | MEDIUM | 2026-11-26 |
| Automotive - Replacement Parts | Automotive Technology | MEDIUM | 2026-11-26 |
| Computer - Services | IT Services | MEDIUM | 2026-11-26 |
| Outsourcing | Business Services | MEDIUM | 2026-11-26 |
| Manufacturing - Construction and Mining | Infrastructure | MEDIUM | 2026-11-27 |
| Mining - Non Ferrous | Copper Mining | MEDIUM | 2026-11-27 |
| Steel - Producers | Steel Production | MEDIUM | 2026-11-27 |
| Diversified Communication Services | Telecom Infrastructure | MEDIUM | 2026-11-27 |
| Manufacturing - General Industrial | Industrials | MEDIUM | 2026-11-27 |
| Manufacturing - Tools & Related Products | Industrials | MEDIUM | 2026-11-27 |
| Manufacturing - Electronics | Industrials | MEDIUM | 2026-11-27 |
| Manufacturing - Farm Equipment | Industrials | MEDIUM | 2026-11-27 |


### 2C. Full `industry_theme_mapping.csv` Rollup (All Industries Grouped by Theme)
| Theme | Count | Zacks Industries |
| --- | --- | --- |
| Banking | 13 | Financial Transaction Services; Banks - Northeast; Banks - Southeast; Banks - West; Banks - Midwest; Banks - Southwest; Banks - Foreign; Banks - Major Regional; Financial - SBIC & Commercial Industry; Financial - Savings and Loan; Financial - Consumer Loans; Financial - Mortgage & Related Services; Securities and Exchanges |
| Infrastructure | 11 | Waste Removal Services; Chemical - Specialty; Chemical - Diversified; Containers - Paper and Packaging; Containers - Metal and Glass; Paper and Related Products; Metal Products - Procurement and Fabrication; Security and Safety Services; Industrial Services; Pollution Control; Manufacturing - Construction and Mining |
| Software | 8 | Technology Services; Computers - IT Services; Internet - Software; Internet - Services; Computer - Software; Computer - Integrated Systems; Business - Services; Consulting Services |
| Consumer Staples | 6 | Consumer Products - Staples; Food - Miscellaneous; Food - Meat Products; Tobacco; Cosmetics; Retail - Supermarkets |
| Retail | 6 | Automotive - Retail and Wholesale - Parts; Automotive - Retail and Whole Sales; Retail - Miscellaneous; Retail - Home Furnishings; Toys - Games - Hobbies; Retail - Consumer Electronics |
| Telecom | 5 | Wireless National; Wireless Equipment; Wireless Non-US; Satellite and Communication; Communication - Components |
| Automotive Technology | 4 | Automotive - Original Equipment; Automotive - Domestic; Automotive - Foreign; Automotive - Replacement Parts |
| Healthcare | 4 | Medical Services; Medical - Outpatient and Home Healthcare; Medical - Nursing Homes; Medical - HMOs |
| Industrials | 4 | Manufacturing - General Industrial; Manufacturing - Tools & Related Products; Manufacturing - Electronics; Manufacturing - Farm Equipment |
| Insurance | 4 | Insurance - Property and Casualty; Insurance - Life Insurance; Insurance - Multi line; Insurance - Brokerage |
| Leisure and Entertainment | 4 | Leisure and Recreation Services; Gaming; Hotels and Motels; Leisure and Recreation Products |
| Media Distribution | 4 | Media Conglomerates; Broadcast Radio and Television; Film and Television Production and Distribution; Audio Video Production |
| Energy | 3 | Oil and Gas - Refining and Marketing; Oil and Gas - Integrated - United States; Coal |
| Internet | 3 | Internet - Commerce; Internet - Content; Internet - Delivery Services |
| Medical Devices | 3 | Medical - Products; Medical - Instruments; Medical - Dental Supplies |
| Pharma | 3 | Medical - Generic Drugs; Medical - Drugs; Large Cap Pharmaceuticals |
| Utilities | 3 | Utility - Electric Power; Utility - Water Supply; Utility - Gas Distribution |
| Agribusiness | 2 | Agriculture - Operations; Fertilizers |
| Business Services | 2 | Staffing Firms; Outsourcing |
| Consumer Discretionary | 2 | Consumer Products - Discretionary; Furniture |
| Financial Services | 2 | Financial - Miscellaneous Services; Financial - Investment Management |
| Semiconductor Equipment | 2 | Electronics - Miscellaneous Products; Electronics - Testing Equipment |
| Semiconductors | 2 | Electronics - Miscellaneous Components; Computer - Peripheral Equipment |
| Biotech | 1 | Medical - Biomedical and Genetics |
| Business Software | 1 | Business - Information Services |
| Copper Mining | 1 | Mining - Non Ferrous |
| Cybersecurity | 1 | Security |
| Digital Advertising | 1 | Advertising and Marketing |
| Education | 1 | Schools |
| Exploration | 1 | Oil and Gas - Exploration and Production - United States |
| IT Services | 1 | Computer - Services |
| Industrial Automation | 1 | Diversified Operations |
| Steel Production | 1 | Steel - Producers |
| Telecom Infrastructure | 1 | Diversified Communication Services |


---

## Layer 3: Stocks & New IPOs (`data/stock_theme_mapping.csv`)

### 3A. Potential New IPOs (Missing Beta, Price >= $10, Vol >= 500k, Not in `stock_theme_mapping.csv`)
| Ticker | Company Name | Zacks Industry | Price | Avg Vol | RS | Current Theme |
| --- | --- | --- | --- | --- | --- | --- |
| CAG | Conagra Brands | Food - Miscellaneous | $14.79 | 10.97M | 39 | Consumer Staples |
| MDLN | Medline Inc. | Medical - Products | $38.40 | 10.85M | 57 | Medical Devices |
| BETA | BETA Technologies, Inc. | Aerospace - Defense | $19.15 | 2.35M | 20 | Aerospace & Defense |
| YUMC | Yum China | Retail - Restaurants | $50.71 | 2.16M | 71 | Restaurants |
| Q | Qnity Electronics, Inc. | Electronics - Semiconductors | $121.69 | 2.15M | 81 | Semiconductors |
| CBC | Central Bancompany | Banks - Northeast | $36.15 | 822K | 54 | Banking |
| MICC | The Magnum Ice Cream Company N.V. | Food - Miscellaneous | $19.64 | 788K | 49 | Consumer Staples |
| BLLN | BillionToOne, Inc. | Medical - Products | $106.42 | 685K | 59 | Medical Devices |
| ANDG | Andersen Group Inc. | Financial - Miscellaneous Services | $54.21 | 561K | 15 | Financial Services |


### 3B. High-RS Liquid `Unclassified` Stocks (RS >= 70, Price >= $10, Vol >= 500k)
_None found._


### 3C. Bullish Unpinned Leaders Not in `stock_theme_mapping.csv` (RS >= 90, Vol >= 1M)
| Ticker | Company Name | Zacks Industry | Current Theme | Price | Avg Vol | RS |
| --- | --- | --- | --- | --- | --- | --- |
| SMMT | Summit Therapeutics | Medical - Drugs | Pharma | $28.32 | 12.32M | 99 |
| BRBR | BellRing Brands | Food - Miscellaneous | Consumer Staples | $16.95 | 4.86M | 99 |
| XERS | Xeris Pharmaceuticals | Medical - Drugs | Pharma | $18.48 | 3.12M | 99 |
| INSM | Insmed | Medical - Biomedical and Genetics | Biotech | $170.50 | 10.04M | 99 |
| REPL | Replimune Group | Medical - Biomedical and Genetics | Biotech | $25.69 | 2.46M | 99 |
| PRCT | PROCEPT BIOROBO | Medical - Instruments | Medical Devices | $28.92 | 1.27M | 99 |
| MLTX | MOONLAKE IMMUNO | Medical - Biomedical and Genetics | Biotech | $15.92 | 1.46M | 99 |
| VRDN | Viridian Therapeutics | Medical - Biomedical and Genetics | Biotech | $38.59 | 2.54M | 99 |
| KYMR | Kymera Therapeutics | Medical - Biomedical and Genetics | Biotech | $178.72 | 1.90M | 98 |
| LIND | Lindblad Expeditions | Leisure and Recreation Services | Leisure and Entertainment | $40.41 | 2.00M | 98 |
| ERAS | Erasca | Medical - Biomedical and Genetics | Biotech | $18.71 | 6.26M | 98 |
| AXGN | AxoGen | Medical - Instruments | Medical Devices | $63.07 | 1.46M | 97 |
| LGN | Legence Corp. | Engineering - R and D Services | Infrastructure | $38.68 | 1.61M | 97 |
| PTRN | Pattern Group Inc. | Internet - Commerce | Internet | $23.31 | 1.05M | 97 |
| NAMS | NewAmsterdam Pharma Company N.V. | Medical - Drugs | Pharma | $26.09 | 1.84M | 97 |
| BIIB | Biogen | Medical - Biomedical and Genetics | Biotech | $308.25 | 1.27M | 97 |
| RSKD | Riskified | Internet - Software | Software | $10.20 | 2.63M | 97 |
| HLF | Herbalife Ltd | Retail - Pharmacies and Drug Stores | Pharma | $18.66 | 1.53M | 97 |
| GMAB | Genmab | Medical - Biomedical and Genetics | Biotech | $59.94 | 3.63M | 97 |
| CECO | CECO Environmental | Pollution Control | Infrastructure | $55.26 | 1.27M | 97 |
| SGRY | Surgery Partners | Medical Services | Healthcare | $26.45 | 2.90M | 96 |
| AEVA | Aeva Technologies | Automotive - Original Equipment | Automotive Technology | $12.27 | 1.71M | 96 |
| UPBD | Upbound Group, Inc. | Financial - Leasing Companies | Unknown | $29.62 | 1.36M | 96 |
| SN | SharkNinja, Inc. | Consumer Products - Discretionary | Consumer Discretionary | $257.99 | 2.38M | 96 |
| IMVT | Immunovant | Medical - Biomedical and Genetics | Biotech | $39.04 | 1.24M | 96 |
| PAR | PAR Technology | Financial Transaction Services | Banking | $24.40 | 1.26M | 96 |
| NN | Spartacus Acquisition | Technology Services | Software | $11.08 | 2.85M | 96 |
| SOLS | Solstice Advanced Materials Inc. | Chemical - Specialty | Infrastructure | $71.64 | 1.92M | 96 |
| COGT | Cogent Biosciences | Medical - Biomedical and Genetics | Biotech | $39.08 | 2.76M | 96 |
| GDYN | Grid Dynamics | Computers - IT Services | Software | $14.72 | 1.64M | 96 |


### 3D. Bearish Unpinned Laggards Not in `stock_theme_mapping.csv` (RS <= 15, Vol >= 1M)
| Ticker | Company Name | Zacks Industry | Current Theme | Price | Avg Vol | RS |
| --- | --- | --- | --- | --- | --- | --- |
| ASST | Strive, Inc. | Financial - Investment Management | Financial Services | $11.73 | 7.75M | 1 |
| GDS | GDS Holdings | Technology Services | Software | $13.50 | 4.66M | 2 |
| HIMS | Hims & Hers Health | Medical Info Systems | Medical Devices | $15.39 | 15.70M | 3 |
| BMNR | BitMine Immersion Technologies, Inc | Technology Services | Software | $13.17 | 33.84M | 4 |
| VSXY | Victoria's Secret | Retail - Apparel and Shoes | Footwear/Apparel | $69.26 | 2.04M | 4 |
| MUX | McEwen Inc. | Mining - Miscellaneous | Gold Mining | $10.11 | 1.75M | 4 |
| JANX | Janux Therapeutics | Medical - Biomedical and Genetics | Biotech | $10.79 | 1.03M | 4 |
| AMBA | Ambarella | Electronics - Semiconductors | Semiconductors | $38.18 | 2.50M | 5 |
| GRPN | Groupon | Internet - Commerce | Internet | $10.73 | 1.81M | 5 |
| OMDA | Omada Health, Inc. | Medical Services | Healthcare | $12.79 | 1.56M | 5 |
| IONS | Ionis Pharmaceuticals | Medical - Drugs | Pharma | $30.16 | 5.03M | 6 |
| CAI | Caris Life Sciences,?Inc. | Medical Services | Healthcare | $18.17 | 4.02M | 6 |
| SNEX | StoneX Group | Financial - Miscellaneous Services | Financial Services | $39.05 | 1.46M | 6 |
| UPST | Upstart | Financial - Miscellaneous Services | Financial Services | $16.86 | 4.25M | 7 |
| BLSH | Bullish | Internet - Software | Software | $17.38 | 1.82M | 7 |
| DKNG | DraftKings | Gaming | Leisure and Entertainment | $17.88 | 17.41M | 8 |
| BVN | Buenaventura Mining | Mining - Silver | Silver Mining | $21.96 | 1.69M | 8 |
| ETOR | eToro Group Ltd. | Insurance - Brokerage | Insurance | $18.72 | 1.57M | 8 |
| WSM | WilliamsSonoma | Retail - Home Furnishings | Retail | $192.95 | 1.46M | 8 |
| ERO | Ero Copper | Mining - Non Ferrous | Copper Mining | $22.74 | 1.81M | 9 |
| CVI | CVR Energy | Oil and Gas - Refining and Marketin | Energy | $31.78 | 1.78M | 9 |
| IRTC | IRHYTHM HLDGS | Medical Info Systems | Medical Devices | $96.98 | 1.10M | 9 |
| TCEHY | Tencent | Internet - Services | Software | $43.23 | 3.64M | 10 |
| NTNX | Nutanix | Computers - IT Services | Software | $47.58 | 3.42M | 10 |
| INTU | Intuit | Computer - Software | Software | $272.51 | 3.28M | 10 |
| ACAD | ACADIA Pharmaceuticals | Medical - Biomedical and Genetics | Biotech | $17.90 | 2.46M | 10 |
| YPF | YPF Sociedad Anonima | Oil and Gas - Integrated - Internat | Exploration | $32.48 | 2.14M | 10 |
| EC | Ecopetrol | Oil and Gas - Integrated - Internat | Exploration | $12.94 | 1.68M | 10 |
| HWC | Hancock Whitney | Banks - Southeast | Banking | $58.00 | 1.67M | 10 |
| ACIW | ACI Worldwide | Computer - Software | Software | $46.62 | 1.41M | 10 |


### 3E. Stale / Delisted Tickers in `stock_theme_mapping.csv` or `unclassified_overrides.csv` (Not in Latest Zacks Feed)
_None found._


### 3F. Active Existing Mappings in `stock_theme_mapping.csv` (For Narrative Drift Review)
| Current Theme | Count | Active Tickers |
| --- | --- | --- |
| Semiconductors | 24 | MCHP, ON, NXPI, LSCC, ALGM, SMTC, FORM, POWI, RMBS, ASX, AXTI, HIMX, IFNNY, MTSI, MXL, NVTS, SYNA, VSH, VPG, TXN, AMBQ, STM, SVCO, VICR |
| Semiconductor Equipment | 14 | LRCX, AMAT, KLAC, AEHR, UCTT, AMKR, ICHR, ONTO, ACMR, ASML, ENTG, KLIC, MKSI, ARW |
| Software | 14 | FA, PAYC, BLZE, PRGS, AMPL, MANH, PCTY, U, DT, PD, PATH, NIQ, NAVN, EXLS |
| Cybersecurity | 13 | PANW, CRWD, ZS, FTNT, OKTA, S, TENB, QLYS, BB, RPD, ATEN, NTSK, SAIL |
| Healthcare Services | 13 | ENSG, AGL, THC, IQV, PACS, PGNY, CON, HUM, OSCR, AVAH, BTSG, DVA, AMN |
| AI Infrastructure | 12 | CRDO, AVGO, SMCI, CIFR, HUT, CORZ, INOD, NBIS, WYFI, IREN, WULF, APLD |
| Medical Devices | 12 | ALC, BFLY, BAX, BVS, CNMD, DXCM, HAE, GKOS, ATRC, ESTA, ENOV, TMDX |
| Biotech | 10 | NRIX, TVTX, PTGX, IBRX, HALO, VCEL, TGTX, INCY, KRYS, HRMY |
| AI Power Infrastructure | 8 | MPWR, VRT, ETN, BE, AAON, MOD, SEI, GNRC |
| Diagnostics | 8 | NTRA, CDNA, ADPT, NEO, GH, DGX, ILMN, VCYT |
| Industrial Automation | 8 | PH, ROK, EMR, JCI, SYM, DDD, TITN, FANUY |
| Insurance | 8 | SAFT, GSHD, SKWD, TRV, ALL, THG, RYAN, CNA |
| Refining & Marketing | 8 | PBF, CLMT, DK, VLO, MPC, DINO, PSX, PARR |
| Consumer Staples | 7 | KHC, KMB, STZ, COCO, ELF, CHEF, HNST |
| Digital Assets Infrastructure | 7 | COIN, RIOT, BTDR, MARA, MSTR, CLSK, GLXY |
| Integrated Energy | 7 | XOM, CVX, SHEL, BP, KGS, VIST, EQNR |
| Space Infrastructure | 7 | RKLB, IRDM, ASTS, PL, LUNR, SATL, FLY |
| Aerospace & Defense | 6 | ATI, GE, AIR, DCO, MOG.A, VVX |
| Copper Mining | 6 | FCX, BHP, RIO, GLNCY, TECK, HBM |
| Data Infrastructure | 6 | MDB, ESTC, NTAP, SMWB, TDC, P |
| Optical Networking | 6 | AAOI, LITE, CIEN, COHR, VIAV, LWLG |
| Restaurants | 6 | CAVA, CMG, WING, SBUX, EAT, SG |
| Biotechnology | 5 | PGEN, AGEN, KNSA, XNCR, SEPN |
| Cloud Infrastructure | 5 | SNOW, NET, DOCN, DDOG, FSLY |
| Digital Payments | 5 | PYPL, SEZL, PAYS, PAY, XYZ |
| Electronics Manufacturing | 5 | TTMI, CLS, FLEX, JBL, AVT |
| Exploration | 5 | MUR, OXY, DVN, OVV, SM |
| Footwear/Apparel | 5 | NKE, LULU, ONON, CROX, DECK |
| Leisure and Entertainment | 5 | VIK, RSI, AOUT, CNK, IMAX |
| Memory | 5 | MU, STX, WDC, SNDK, SIMO |
| Nuclear Infrastructure | 5 | SMR, OKLO, CEG, VST, TLN |
| Oil Services | 5 | SLB, HAL, BKR, OII, WHD |
| Solar Infrastructure | 5 | ENPH, SEDG, RUN, ARRY, FSLR |
| AI Platform | 4 | META, GOOG, PLTR, SOUN |
| AI Servers | 4 | DELL, HPE, PENG, LNVGY |
| Banking | 4 | AMTB, CARE, MUFG, CIB |
| Communications Cloud | 4 | TWLO, RNG, FIVN, OOMA |
| Digital Advertising | 4 | TTD, MGNI, ZETA, STGW |
| Electrical Infrastructure | 4 | PWR, GEV, POWL, NVT |
| Homebuilders | 4 | LEN, KBH, DHI, PHM |
| Infrastructure | 4 | FIX, URI, STRL, GEO |
| Life Sciences Tools | 4 | TWST, TXG, AVTR, MRVI |
| Telecom Infrastructure | 4 | CHTR, T, VZ, TMUS |
| AI Compute | 3 | AMD, ARM, INTC |
| AI Networking | 3 | ANET, CSCO, EXTR |
| Autonomous Mobility | 3 | ACHR, JOBY, BWA |
| Consumer Momentum | 3 | CELH, DUOL, SPOT |
| Developer Infrastructure | 3 | GTLB, FROG, TEAM |
| Digital Banking | 3 | SOFI, NU, DAVE |
| Discount Retail | 3 | COST, WMT, TJX |
| E Commerce Infrastructure | 3 | SHOP, MELI, GCT |
| Financial Services | 3 | VIRT, MRX, CODI |
| Foundry | 3 | GFS, TSM, UMC |
| GLP-1 Weight Loss | 3 | LLY, NVO, VKTX |
| IT Services | 3 | EFOR, CDW, NSIT |
| Pharmaceuticals | 3 | LQDA, ETON, CORT |
| Semiconductor Testing | 3 | TER, COHU, KEYS |
| Social Media Platform | 3 | RDDT, PINS, SNAP |
| AI Connectivity | 2 | ALAB, APH |
| Education | 2 | LINC, UTI |
| Enterprise Cloud | 2 | NOW, CRM |
| Materials/Metals | 2 | KRO, AA |
| Mobile Adtech | 2 | APP, APPS |
| Pharma | 2 | URGN, AMRX |
| Professional Services | 2 | MAN, VSTS |
| Quantum Computing | 2 | IONQ, INFQ |
| Specialty Materials & Paper | 2 | NP, MATV |
| Uranium Mining | 2 | CCJ, DNN |
| Wireless Chips | 2 | QCOM, ADI |
| AI ASIC | 1 | MRVL |
| AI Accelerators | 1 | NVDA |
| AI Sensors | 1 | OUST |
| Alternative Energy | 1 | DAR |
| Asset Management | 1 | VCTR |
| Autonomous Driving AI | 1 | TSLA |
| Building Materials | 1 | BLDR |
| Chemicals | 1 | MEOH |
| Communication Infrastructure | 1 | BAND |
| Connected Consumer Devices | 1 | CRCT |
| Defense Drone Systems | 1 | AVAV |
| Defense Systems | 1 | KTOS |
| Delivery Platform | 1 | DASH |
| Digital Assets | 1 | CRCL |
| Digital Health | 1 | HNGE |
| Energy Infrastructure | 1 | SUN |
| Energy Logistics & Fuel Distribution | 1 | WKC |
| Food Safety | 1 | NEOG |
| Fuel Cell Infrastructure | 1 | FCEL |
| Industrials | 1 | CTAS |
| Insurance Technology | 1 | PRCH |
| LNG / Natural Gas Export Infrastructure | 1 | VG |
| Media Distribution | 1 | QUAD |
| Oilfield Chemicals & Data Analytics | 1 | FTK |
| Optical Infrastructure | 1 | GLW |
| Private Wireless Infrastructure | 1 | ATEX |
| Rare Earth/Lithium | 1 | MP |
| Real Estate Technology | 1 | COMP |
| Retail | 1 | ASO |
| Retail Trading Platform | 1 | HOOD |
| SaaS Platform | 1 | HUBS |
| Semiconductor Analytics | 1 | PDFS |
| Semiconductor IP | 1 | CEVA |
| Silver Mining | 1 | CDE |
| Specialty Alloys / Aerospace Materials | 1 | CRS |
| Specialty Finance / Debt Collection | 1 | ECPG |
| Sports Betting Data & Technology | 1 | GENI |
| Steel Manufacturing | 1 | NUE |
| Telecom | 1 | TIGO |
| Transportation Platform | 1 | UBER |
| Travel Platform | 1 | ABNB |

