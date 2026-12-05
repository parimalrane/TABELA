# TABELA Full-Stack Mapping Audit Packet
**Market Date:** `2026-12-04`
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
| Healthcare | [XLV] IHF, XLV | Healthcare Providers & Services |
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
| Theme | Missing ETF | Current Top_ETFs |
| --- | --- | --- |
| Digital Assets | BITQ | [XLK] BITQ, BLOK |
| Digital Assets Infrastructure | BITQ | [XLK] BITQ |


### 1B. Unmapped Institutional ETFs in Zacks Feed (Top 25 Bullish + Bottom 15 Bearish + Top 15 AUM)
| Ticker | ETF Name | 1M % | 3M % | AUM |
| --- | --- | --- | --- | --- |
| BUG | Global X Cybersecurity ETF | +23.3% | +40.0% | $3.3B |
| WCBR | WisdomTree Cybersecurity Fund | +21.7% | +37.6% | $302M |
| IHAK | iShares Cybersecurity and Tech ETF | +20.2% | +35.5% | $1.4B |
| BBH | VanEck Biotech ETF | +3.1% | +11.9% | $576M |
| VDC | Vanguard Consumer Staples Index Fund ETF Shares | +1.0% | +11.1% | $8.5B |
| FSTA | Fidelity MSCI Consumer Staples Index ETF | +0.9% | +11.0% | $1.6B |
| FBT | First Trust NYSE Arca Biotechnology Index Fund | +3.1% | +6.3% | $3.2B |
| FTXH | First Trust NASDAQ Pharmaceuticals ETF | +0.4% | +7.8% | $1.1B |
| KXI | iShares Global Consumer Staples ETF | -0.5% | +8.3% | $1.2B |
| RSPS | Invesco S&P 500 Equal Weight Consumer Staples ETF | +0.7% | +6.9% | $266M |
| RTH | VanEck Retail ETF | -0.3% | +7.7% | $265M |
| PPH | VanEck Pharmaceutical ETF | -0.0% | +7.2% | $845M |
| KBWP | Invesco KBW Property & Casualty Insurance ETF | -0.6% | +7.6% | $353M |
| IXJ | iShares Global Healthcare ETF | -1.6% | +8.4% | $4.7B |
| RSPH | Invesco S&P 500 Equal Weight Health Care ETF | -2.1% | +8.8% | $1.3B |
| RSPU | Invesco S&P 500 Equal Weight Utilities ETF | +2.1% | +4.3% | $561M |
| BNO | United States Brent Oil ETF | -0.6% | +7.0% | $808M |
| IDU | iShares U.S. Utilities ETF | +1.9% | +4.2% | $1.4B |
| FHLC | Fidelity MSCI Health Care Index ETF | -1.8% | +7.5% | $4.0B |
| VHT | Vanguard Health Care Index Fund ETF Shares | -1.9% | +7.5% | $21.0B |
| IYH | iShares U.S. Healthcare ETF | -2.4% | +7.9% | $4.8B |
| REZ | iShares Residential and Multisector Real Estate ETF | +1.2% | +4.3% | $875M |
| UTES | Virtus Reaves Utilities ETF | +3.5% | +2.0% | $1.1B |
| FUTY | Fidelity MSCI Utilities Index ETF | +1.7% | +3.5% | $2.1B |
| JXI | iShares Global Utilities ETF | +1.1% | +4.1% | $332M |
| SCHH | Schwab U.S. REIT ETF | -1.1% | +1.9% | $12.5B |
| VDE | Vanguard Energy Index Fund ETF Shares | -1.2% | -2.9% | $10.4B |
| AMLP | Alerian MLP ETF | -0.2% | -8.3% | $12.0B |
| VFH | Vanguard Financials Index Fund ETF Shares | -5.1% | -3.9% | $13.2B |
| IGM | iShares Expanded Tech Sector ETF | -6.4% | -12.7% | $10.2B |
| PHYMF | iShares Physical Metals PLC | -6.1% | -14.4% | $31.0B |
| BAI | iShares A.I. Innovation and Tech Active ETF | -2.6% | -18.6% | $12.3B |
| GLDM | SPDR Gold MiniShares Trust | -6.9% | -14.7% | $28.8B |
| IAU | iShares Gold Trust | -6.9% | -14.7% | $55.5B |
| GLD | SPDR Gold Shares | -6.9% | -14.7% | $123.9B |
| FTEC | Fidelity MSCI Information Technology Index ETF | -8.9% | -13.0% | $19.6B |
| VGT | Vanguard Information Technology Index Fund ETF Shares | -8.9% | -13.0% | $136.6B |
| SOXQ | Invesco PHLX Semiconductor ETF | -8.8% | -20.1% | $3.0B |
| CPER | United States Copper Index Fund | -13.1% | -16.0% | $631M |
| PICK | iShares MSCI Global Metals & Mining Producers ETF | -8.1% | -21.2% | $2.1B |
| IGPT | Invesco AI and Next Gen Software ETF | -8.2% | -21.2% | $1.1B |
| WTAI | WisdomTree Artificial Intelligence and Innovation Fund | -6.8% | -22.9% | $587M |
| AIS | VistaShares Artificial Intelligence Supercycle ETF | -6.9% | -26.2% | $730M |
| SLVP | iShares MSCI Global Silver and Metals Miners ETF | -8.7% | -28.7% | $715M |
| ICOP | iShares Copper and Metals Mining ETF | -12.0% | -25.6% | $359M |
| PBW | Invesco WilderHill Clean Energy ETF | -12.8% | -26.4% | $258M |
| SLV | iShares Silver Trust | -11.5% | -30.3% | $23.3B |
| SIVR | abrdn Physical Silver Shares ETF | -11.6% | -30.3% | $3.1B |
| SLVR | Sprott Silver Miners & Physical Silver ETF | -11.0% | -32.5% | $529M |
| SETM | Sprott Critical Materials ETF | -10.6% | -34.5% | $368M |
| URNJ | Sprott Junior Uranium Miners ETF | -10.1% | -42.4% | $279M |
| PDBC | Invesco Optimum Yield Diversified Commodity Stratgy No | -28.6% | -30.0% | $5.3B |


### 1C. Themes Across Mapping CSVs With No Row in `theme_etf_mapping.csv`
| Theme | Source | Stocks Mapped |
| --- | --- | --- |
| Broad | macro_theme_mapping.csv | 3 |
| Business Services | industry_theme_mapping.csv | 16 |
| Consumer Discretionary | industry_theme_mapping.csv | 33 |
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


### 1E. Shared / Colliding ETFs Across Multiple Themes in `theme_etf_mapping.csv`
| ETF | Themes Using It | Theme List |
| --- | --- | --- |
| CLOU | 6 | Cloud Computing, Cloud Infrastructure, Enterprise Cloud, Communications Cloud, Data Infrastructure, Developer Infrastructure |
| SMH | 4 | Semiconductors, AI Servers, AI Compute, Optical Networking |
| AIQ | 3 | Artificial Intelligence, AI Servers, AI Compute |
| IGV | 3 | Software, Data Infrastructure, Developer Infrastructure |
| KRE | 3 | Banking, Specialty Finance / Debt Collection, Financial Services |
| ARKF | 2 | Digital Banking, Digital Payments |
| BITQ | 2 | Digital Assets, Digital Assets Infrastructure |
| BOTZ | 2 | Artificial Intelligence, Industrial Automation |
| FDN | 2 | Internet, E Commerce Infrastructure |
| IBB | 2 | Biotech, Biotechnology |
| IHE | 2 | Pharma, Pharmaceuticals |
| ITA | 2 | Aerospace & Defense, Space Infrastructure |
| ITB | 2 | Building Materials, Homebuilders |
| IYT | 2 | Transportation/Shipping, Transportation Platform |
| PAVE | 2 | Infrastructure, Building Materials |
| SKYY | 2 | Cloud Computing, Enterprise Cloud |
| URNM | 2 | Uranium Mining, Nuclear Infrastructure |
| XBI | 2 | Biotech, Biotechnology |
| XPH | 2 | Pharma, Pharmaceuticals |
| XRT | 2 | Retail, Footwear/Apparel |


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
| ANT | Anthropic, PBC | Computers - IT Services | $126.00 | 284.71M | 86 | Software |
| SPCX | Space Exploration Technologies Corp | Wireless National | $132.01 | 90.91M | 65 | Telecom |
| SKHY | SK Hynix, Inc. - Sponsored ADR | Electronics - Semiconductors | $132.32 | 21.06M | 63 | Semiconductors |
| CBRS | Cerebras Systems Inc. | Technology Services | $105.36 | 13.55M | 88 | Software |
| MDLN | Medline Inc. | Medical - Products | $39.17 | 10.85M | 65 | Medical Devices |
| FPS | Forgent Power Solutions, Inc. | Electronics - Miscellaneous Compone | $21.90 | 9.20M | 86 | Semiconductors |
| FRVO | Fervo Energy Company | Alternative Energy - Other | $12.43 | 8.51M | 98 | Exploration |
| MMED | MiniMed Group, Inc. | Medical Services | $18.47 | 5.58M | 44 | Healthcare |
| INIO | INNIO N.V. | Alternative Energy - Other | $14.89 | 4.90M | 74 | Exploration |
| MBGL | Mobility Global Inc. | Automotive - Original Equipment | $24.28 | 4.56M | 94 | Automotive Technology |
| VYLR | Vylor Inc. | Agriculture - Operations | $71.10 | 4.04M | 66 | Agribusiness |
| BSP | Bending Spoons S.p.A. | Technology Services | $41.54 | 3.60M | 33 | Software |
| QNT | Quantinuum Inc. | Internet - Software | $51.52 | 3.32M | 99 | Software |
| WSE | WISE GROUP PLC | Technology Services | $11.81 | 3.16M | 71 | Software |
| BXDC | Blackstone Digital Infrastructure T | REIT and Equity Trust - Other | $15.54 | 3.14M | 38 | REITs |
| EQPT | EquipmentShare.com Inc. | Industrial Services | $17.79 | 3.07M | 95 | Infrastructure |
| JAN | Janus Living, Inc. | REIT and Equity Trust - Residential | $35.20 | 3.07M | 89 | REITs |
| SUNB | Sunbelt Rentals Holdings, Inc. | Electronics - Miscellaneous Service | $82.15 | 2.98M | 84 | Unknown |
| OCTV | Octave Intelligence plc | Internet - Software | $22.60 | 2.97M | 73 | Software |
| HONA | Honeywell Aerospace inc. | Aerospace - Defense Equipment | $164.92 | 2.78M | 82 | Aerospace & Defense |
| JMKE | Jersey Mike?s Subs Inc. | Retail - Restaurants | $19.97 | 2.71M | 60 | Restaurants |
| LFTO | Liftoff Mobile, Inc | Advertising and Marketing | $24.27 | 2.47M | 98 | Digital Advertising |
| BETA | BETA Technologies, Inc. | Aerospace - Defense | $18.27 | 2.35M | 14 | Aerospace & Defense |
| MWH | SOLV Energy Inc. | Electric Construction | $31.55 | 2.27M | 97 | Infrastructure |
| Q | Qnity Electronics, Inc. | Electronics - Semiconductors | $115.47 | 2.15M | 67 | Semiconductors |
| MAIR | Madison Air Solutions Corporation | Electronics - Miscellaneous Product | $24.87 | 2.14M | 87 | Semiconductor Equipment |
| HAWK | HawkEye 360 Inc. | Aerospace - Defense | $19.73 | 1.94M | 99 | Aerospace & Defense |
| CSQR | Csquare, Inc. | Internet - Software | $16.74 | 1.89M | 92 | Software |
| VSNT | Versant Media Group, Inc. | Media Conglomerates | $35.19 | 1.76M | 59 | Media Distribution |
| DPC | DPC Holdings PLC | Aerospace - Defense | $34.85 | 1.64M | 91 | Aerospace & Defense |


### 3B. High-RS Liquid `Unclassified` Stocks (RS >= 70, Price >= $10, Vol >= 500k)
_None found._


### 3C. Bullish Unpinned Leaders Not in `stock_theme_mapping.csv` (RS >= 90, Vol >= 1M)
| Ticker | Company Name | Zacks Industry | Current Theme | Price | Avg Vol | RS |
| --- | --- | --- | --- | --- | --- | --- |
| SMMT | Summit Therapeutics | Medical - Drugs | Pharma | $29.05 | 12.32M | 99 |
| TLS | Telos | Computers - IT Services | Software | $10.00 | 1.47M | 99 |
| BRBR | BellRing Brands | Food - Miscellaneous | Consumer Staples | $16.78 | 4.86M | 99 |
| XERS | Xeris Pharmaceuticals | Medical - Drugs | Pharma | $18.94 | 3.12M | 99 |
| QNT | Quantinuum Inc. | Internet - Software | Software | $51.52 | 3.32M | 99 |
| AVEX | AEVEX Corp. | Aerospace - Defense | Aerospace & Defense | $16.11 | 1.52M | 99 |
| REPL | Replimune Group | Medical - Biomedical and Genetics | Biotech | $26.62 | 2.46M | 99 |
| INSM | Insmed | Medical - Biomedical and Genetics | Biotech | $170.50 | 10.04M | 99 |
| HAWK | HawkEye 360 Inc. | Aerospace - Defense | Aerospace & Defense | $19.73 | 1.94M | 99 |
| FRVO | Fervo Energy Company | Alternative Energy - Other | Exploration | $12.43 | 8.51M | 98 |
| VRDN | Viridian Therapeutics | Medical - Biomedical and Genetics | Biotech | $38.55 | 2.54M | 98 |
| ERAS | Erasca | Medical - Biomedical and Genetics | Biotech | $19.10 | 6.26M | 98 |
| LIND | Lindblad Expeditions | Leisure and Recreation Services | Leisure and Entertainment | $40.43 | 2.00M | 98 |
| LFTO | Liftoff Mobile, Inc | Advertising and Marketing | Digital Advertising | $24.27 | 2.47M | 98 |
| PRCT | PROCEPT BIOROBO | Medical - Instruments | Medical Devices | $27.64 | 1.27M | 98 |
| MLTX | MOONLAKE IMMUNO | Medical - Biomedical and Genetics | Biotech | $15.30 | 1.46M | 98 |
| KYMR | Kymera Therapeutics | Medical - Biomedical and Genetics | Biotech | $172.34 | 1.90M | 98 |
| MWH | SOLV Energy Inc. | Electric Construction | Infrastructure | $31.55 | 2.27M | 97 |
| RSKD | Riskified | Internet - Software | Software | $10.33 | 2.63M | 97 |
| AXGN | AxoGen | Medical - Instruments | Medical Devices | $63.27 | 1.46M | 97 |
| AKAM | Akamai Technologies | Internet - Services | Software | $108.82 | 7.18M | 97 |
| UPBD | Upbound Group, Inc. | Financial - Leasing Companies | Unknown | $30.31 | 1.36M | 97 |
| SN | SharkNinja, Inc. | Consumer Products - Discretionary | Consumer Discretionary | $262.71 | 2.38M | 97 |
| COGT | Cogent Biosciences | Medical - Biomedical and Genetics | Biotech | $39.99 | 2.76M | 97 |
| TNGX | Tango Therapeutics | Medical - Biomedical and Genetics | Biotech | $27.87 | 2.72M | 97 |
| SGRY | Surgery Partners | Medical Services | Healthcare | $26.46 | 2.90M | 97 |
| ACM | AECOM | Engineering - R and D Services | Infrastructure | $86.14 | 1.71M | 96 |
| PTRN | Pattern Group Inc. | Internet - Commerce | Internet | $22.73 | 1.05M | 96 |
| SOLS | Solstice Advanced Materials Inc. | Chemical - Specialty | Infrastructure | $72.57 | 1.92M | 96 |
| HLF | Herbalife Ltd | Retail - Pharmacies and Drug Stores | Pharma | $18.31 | 1.53M | 96 |


### 3D. Bearish Unpinned Laggards Not in `stock_theme_mapping.csv` (RS <= 15, Vol >= 1M)
| Ticker | Company Name | Zacks Industry | Current Theme | Price | Avg Vol | RS |
| --- | --- | --- | --- | --- | --- | --- |
| ASST | Strive, Inc. | Financial - Investment Management | Financial Services | $10.35 | 7.75M | 1 |
| GDS | GDS Holdings | Technology Services | Software | $12.63 | 4.66M | 2 |
| BMNR | BitMine Immersion Technologies, Inc | Technology Services | Software | $12.27 | 33.84M | 3 |
| HIMS | Hims & Hers Health | Medical Info Systems | Medical Devices | $14.87 | 15.70M | 4 |
| AMBA | Ambarella | Electronics - Semiconductors | Semiconductors | $35.47 | 2.50M | 4 |
| JANX | Janux Therapeutics | Medical - Biomedical and Genetics | Biotech | $10.67 | 1.03M | 4 |
| GRPN | Groupon | Internet - Commerce | Internet | $10.63 | 1.81M | 5 |
| MUX | McEwen Inc. | Mining - Miscellaneous | Gold Mining | $10.16 | 1.75M | 5 |
| OMDA | Omada Health, Inc. | Medical Services | Healthcare | $12.66 | 1.56M | 5 |
| SNEX | StoneX Group | Financial - Miscellaneous Services | Financial Services | $37.12 | 1.46M | 5 |
| CAI | Caris Life Sciences,?Inc. | Medical Services | Healthcare | $17.71 | 4.02M | 6 |
| IONS | Ionis Pharmaceuticals | Medical - Drugs | Pharma | $30.35 | 5.03M | 7 |
| WHR | Whirlpool | Household Appliances | Unknown | $24.37 | 2.99M | 7 |
| UPST | Upstart | Financial - Miscellaneous Services | Financial Services | $17.02 | 4.25M | 8 |
| BLSH | Bullish | Internet - Software | Software | $17.50 | 1.82M | 8 |
| ETOR | eToro Group Ltd. | Insurance - Brokerage | Insurance | $18.36 | 1.57M | 8 |
| DKNG | DraftKings | Gaming | Leisure and Entertainment | $17.66 | 17.41M | 9 |
| BIDU | Baidu | Internet - Services | Software | $62.47 | 2.82M | 9 |
| VSXY | Victoria's Secret | Retail - Apparel and Shoes | Footwear/Apparel | $75.92 | 2.04M | 9 |
| ERO | Ero Copper | Mining - Non Ferrous | Copper Mining | $22.49 | 1.81M | 9 |
| WSM | WilliamsSonoma | Retail - Home Furnishings | Retail | $193.32 | 1.46M | 9 |
| ORCL | Oracle | Computer - Software | Software | $97.52 | 27.45M | 10 |
| CVI | CVR Energy | Oil and Gas - Refining and Marketin | Energy | $31.57 | 1.78M | 10 |
| HWC | Hancock Whitney | Banks - Southeast | Banking | $57.23 | 1.67M | 10 |
| HUBG | Hub Group | Transportation - Services | Transportation/Shipping | $21.55 | 1.09M | 10 |
| BABA | Alibaba | Internet - Commerce | Internet | $85.38 | 12.47M | 11 |
| BZ | Kanzhun | Internet - Software | Software | $13.91 | 6.71M | 11 |
| TCEHY | Tencent | Internet - Services | Software | $42.80 | 3.64M | 11 |
| ACAD | ACADIA Pharmaceuticals | Medical - Biomedical and Genetics | Biotech | $17.87 | 2.46M | 11 |
| EC | Ecopetrol | Oil and Gas - Integrated - Internat | Exploration | $12.80 | 1.68M | 11 |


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

