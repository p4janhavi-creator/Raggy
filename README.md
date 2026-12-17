# 🚀 Raggy — Intelligent RAG Architecture Recommendation System

![Python](https://img.shields.io/badge/Python-3.x-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/Backend-FastAPI-009688?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/Frontend-React-61DAFB?logo=react&logoColor=black)
![Vite](https://img.shields.io/badge/Build-Vite-646CFF?logo=vite&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/Database-PostgreSQL-4169E1?logo=postgresql&logoColor=white)
![pgvector](https://img.shields.io/badge/Vector%20Search-pgvector-336791)
![Status](https://img.shields.io/badge/Status-Active%20Development-orange)

> **Choosing the right RAG architecture shouldn't be guesswork.**
>
> Raggy is an intelligent RAG architecture recommendation system that evaluates project requirements, analyzes technical compatibility, and identifies relevant real-world implementations to help developers make informed architectural decisions.

---

# 🎯 Project Highlights

* 🧠 Hybrid Recommendation Engine
* 🔍 Semantic Similarity Matching
* 📊 Multi-Criteria Architecture Scoring
* 📄 Document-Based Requirement Analysis
* ⚙️ Technical Compatibility Validation
* 🏆 Evidence-Aware Recommendations
* 📋 Explainable Recommendation Results
* 🗄️ Supabase + PostgreSQL + pgvector
* 🧪 Dedicated Recommendation Evaluation Framework
* ⚛️ Full-Stack React + FastAPI Architecture

---

# 💡 Why Raggy?

Building a Retrieval-Augmented Generation system involves much more than connecting a language model to a vector database.

Developers must make several architectural decisions:

- Which document types and data sources need to be supported?
- Which embedding model is appropriate?
- Should retrieval be dense, sparse, or hybrid?
- Which vector database should be used?
- Is reranking necessary?
- How should the system handle latency and scalability?
- Which architecture fits the available budget and deployment environment?

A technology that works well for one application may be unsuitable for another.

**Raggy addresses this problem by connecting project requirements with documented RAG implementations and evaluating their suitability through structured and semantic matching.**

Instead of simply listing popular tools, Raggy aims to explain why an architecture fits, what trade-offs it introduces, and which technical constraints deserve attention.

---

# 🧩 Project Overview

```mermaid
mindmap
  root((Raggy))
    Requirement Analysis
      Manual Input
      Document Upload
      Requirement Extraction
      Profile Confirmation
    Recommendation Engine
      Structured Matching
      Semantic Similarity
      Hybrid Scoring
    Compatibility Analysis
      Technical Rules
      Constraint Validation
      Warning Generation
    Recommendation Results
      Ranked Architectures
      Technology Stacks
      Evidence Levels
      Score Breakdown
    Evaluation
      Benchmark Scenarios
      Baseline Comparison
      Blind Relevance Review
      Quality Metrics
```

---

# ✨ Core Features

### 📝 1. Requirement-Based Input

Users can describe their intended RAG application and specify:

- Data type
- Expected application scale
- Latency requirements
- Budget constraints
- Hosting preference
- Project use case

The manual workflow remains independently usable, without requiring document uploads.

### 📄 2. Document-Assisted Requirement Analysis

Users can optionally upload project documents or knowledge-base files for analysis.

Raggy extracts relevant information and prepares a structured requirement profile.

The workflow includes:

- Document processing and text extraction
- Requirement identification
- Structured profile generation
- User review and confirmation
- Applying reviewed requirements to the recommendation form

Users retain control over the final requirements. Manual changes can take precedence over an applied profile.

### 🧠 3. Hybrid Recommendation Engine

Raggy combines structured requirement matching with semantic similarity to evaluate candidate implementations.

The engine considers multiple dimensions rather than relying on a single similarity score.

**Structured matching includes:**

- Data-type compatibility
- Application scale
- Latency requirements
- Budget compatibility

**Semantic matching** evaluates how closely the project description aligns with documented implementations.

The resulting scores are combined to produce ranked recommendations.

### ⚙️ 4. Technical Compatibility Validation

A good similarity score does not necessarily mean an architecture is technically suitable.

Raggy incorporates compatibility checks to identify potential configuration problems and implementation constraints.

Examples include:

- Embedding dimension compatibility
- Vector-store limitations
- Chunk-size and embedding-token constraints
- Other architecture-specific compatibility rules

Warnings help users identify potential problems before adopting a recommendation.

### 📊 5. Explainable Recommendations

Every recommendation is accompanied by information that helps users understand its ranking.

Results include:

- Overall match score
- Individual scoring factors
- Semantic similarity
- Evidence classification
- Recommended technology stack
- Technical compatibility warnings
- Supporting source references

### 🏆 6. Evidence-Aware Ranking

Not all documented implementations provide the same level of evidence.

Raggy distinguishes between evidence categories such as:

| Evidence Level | Meaning |
|---|---|
| Reported Results | Implementation with reported results |
| Reference Implementation | Documented technical implementation |
| Self-Described | Implementation primarily described by its author |

Evidence quality is incorporated into recommendation scoring so that rankings consider more than technical similarity alone.

---

# 🛠️ Technology Stack

```mermaid
flowchart LR

    U["👤 User"]

    U --> FE["⚛️ React 18 + Vite"]

    FE --> API["🚀 FastAPI REST API"]

    subgraph Backend["Python Backend"]
        API --> SC["Requirement Schemas"]
        SC --> REC["Recommendation Service"]
        REC --> MATCH["Structured Matcher"]
        REC --> SIM["Semantic Similarity"]
        REC --> RULES["Compatibility Validator"]
        REC --> EXPL["Explanation Service"]
    end

    MATCH --> DB[("Supabase / PostgreSQL")]
    SIM --> DB
    RULES --> DB

    DB --> VEC["pgvector"]

    REC --> RESULT["Ranked Recommendations"]
    RESULT --> FE
```

| Layer | Technology |
|---|---|
| Frontend | React 18 |
| Frontend Build Tool | Vite |
| Backend | Python, FastAPI |
| Database | Supabase / PostgreSQL |
| Vector Search | pgvector |
| API Architecture | REST |
| Document Processing | pypdf, python-docx |
| Testing | Pytest |
| Evaluation | Benchmarking and blind relevance review |

---

# 🏗️ System Architecture

```mermaid
flowchart TD

    U["👤 User"]

    U --> UI["React Application"]

    subgraph Frontend["Frontend Layer"]
        UI --> FORM["Requirements Form"]
        UI --> UPLOAD["Document Upload"]
        UI --> PROFILE["Requirement Profile Review"]
        UI --> RESULTS["Recommendation Results"]
        UI --> EXPLANATION["Explanation & Score Breakdown"]
    end

    FORM --> API["FastAPI Backend"]
    UPLOAD --> DOC["Document Processing"]

    subgraph Backend["Backend Services"]
        DOC --> EXTRACT["Text Extraction"]
        EXTRACT --> ANALYSIS["Requirement Analysis"]
        ANALYSIS --> PROFILEAPI["Profile Generation"]

        API --> SCHEMA["Request Validation"]
        SCHEMA --> SERVICE["Recommendation Service"]

        PROFILEAPI --> SERVICE

        SERVICE --> MATCHER["Structured Matcher"]
        SERVICE --> SIMILARITY["Semantic Similarity"]
        SERVICE --> VALIDATOR["Compatibility Matcher"]

        MATCHER --> SCORER["Score Calculation"]
        SIMILARITY --> SCORER
        VALIDATOR --> SCORER

        SCORER --> RANK["Recommendation Ranking"]
        RANK --> EXPLAIN["Explanation Generation"]
    end

    subgraph Data["Data Layer"]
        DB[("Supabase / PostgreSQL")]
        VECTOR["pgvector Embeddings"]
        CATALOG["RAG Implementation Catalog"]
    end

    MATCHER <--> CATALOG
    SIMILARITY <--> VECTOR
    CATALOG --> DB
    VECTOR --> DB

    EXPLAIN --> RESULTS
    RESULTS --> U
    PROFILEAPI --> PROFILE
```

---

# 🔄 Recommendation Workflow

```mermaid
sequenceDiagram

    participant User
    participant Frontend
    participant API as FastAPI
    participant Matcher
    participant Database
    participant Engine as Scoring Engine

    User->>Frontend: Enter project requirements

    Frontend->>API: POST /recommend

    API->>API: Validate request

    API->>Matcher: Find eligible implementations

    Matcher->>Database: Retrieve candidate architectures

    Database-->>Matcher: Candidate implementations

    Matcher->>Matcher: Structured requirement matching

    Matcher->>Matcher: Semantic similarity evaluation

    Matcher->>Matcher: Compatibility validation

    Matcher->>Engine: Candidate scores and evidence

    Engine->>Engine: Calculate final scores

    Engine->>Engine: Rank recommendations

    Engine-->>API: Ranked results

    API-->>Frontend: Recommendations and explanations

    Frontend-->>User: Display results
```

---

# 🧠 Recommendation Engine Pipeline

Raggy's recommendation engine follows a multi-stage evaluation process.

```mermaid
flowchart LR

A["Project Requirements"]

--> B["Request Validation"]

--> C["Candidate Retrieval"]

--> D["Structured Matching"]

--> E["Semantic Similarity"]

--> F["Compatibility Checks"]

--> G["Weighted Score Calculation"]

--> H["Evidence Adjustment"]

--> I["Final Ranking"]

--> J["Explainable Results"]
```

## Scoring Methodology

Raggy uses a weighted scoring model that combines structured compatibility with semantic similarity.

### Structured Requirement Matching

The current default weights are:

| Criterion | Weight |
|---|---:|
| Data Type | 30% |
| Scale | 25% |
| Latency | 25% |
| Budget | 20% |

### Hybrid Score

The scoring engine combines the structured score and semantic similarity:

\[
S_{\text{base}} =
0.70S_{\text{structured}}+
0.30S_{\text{semantic}}
\]

### Evidence and Warning Adjustments

The final score also accounts for evidence quality and compatibility warnings:

\[
S_{\text{final}} =
\max(0,S_{\text{base}}-P_{\text{warnings}})
\times W_{\text{evidence}}
\]

Where:

- \(S_{\text{structured}}\): weighted requirement compatibility
- \(S_{\text{semantic}}\): calibrated semantic similarity
- \(P_{\text{warnings}}\): compatibility warning penalty
- \(W_{\text{evidence}}\): evidence-quality multiplier

This makes the recommendation process more transparent and helps distinguish between a technically similar implementation and one that is also compatible with the user's constraints.

---

# 📄 Document-Assisted Workflow

```mermaid
flowchart TD

A["User Uploads Documents"]

--> B["Document Processing"]

--> C["Text Extraction"]

--> D["Requirement Identification"]

--> E["Structured Profile Generation"]

--> F["User Reviews Profile"]

--> G{"Apply Profile?"}

G -->|Yes| H["Apply Reviewed Requirements"]

G -->|No| I["Continue With Manual Requirements"]

H --> J["Recommendation Engine"]

I --> J

J --> K["Ranked Recommendations"]
```

Document analysis is optional. Users can access the primary recommendation workflow directly through manual input.

---

# 🧪 Evaluation Framework

Recommendation quality cannot be established simply by showing that an API returns results.

Raggy includes a dedicated evaluation framework designed to assess recommendation behaviour across different project scenarios.

### Benchmark Scenarios

The evaluation dataset covers five RAG application scenarios:

1. Local technical-document assistant
2. Low-latency customer-support assistant
3. Enterprise knowledge assistant
4. Code-repository assistant
5. Multilingual knowledge assistant

### Recommendation Strategies

The evaluation framework compares:

- Seeded random eligible baseline
- Structured-only matching
- Semantic-only matching
- Hybrid recommendations
- Dataset-assisted hybrid recommendations

### Human Relevance Evaluation

A blind-review workflow is being used to collect independent relevance judgments for recommendation results.

The goal is to assess whether the architectures ranked highly by Raggy are genuinely relevant to the requirements, rather than merely scoring well according to the engine's internal formula.

### Evaluation Goals

- Compare recommendation strategies
- Measure recommendation relevance
- Investigate ranking consistency
- Identify false positives and compatibility issues
- Understand the effect of dataset-assisted requirements
- Document limitations and areas for improvement

**Evaluation is ongoing.** Recommendation quality claims will be based on completed benchmark results and reviewer judgments rather than assumed performance.

---

# 📂 Project Structure

```text
Raggy/
│
├── Raggy-main-merged/
│   └── Raggy-main/
│       │
│       ├── app/
│       │   ├── api/
│       │   │   └── routes/
│       │   │       └── recommend.py
│       │   │
│       │   ├── schemas/
│       │   │   └── recommend.py
│       │   │
│       │   └── services/
│       │       ├── recommender.py
│       │       ├── matcher.py
│       │       └── ...
│       │
│       ├── evaluation/
│       ├── requirements-local.txt
│       └── ...
│
├── raggy-frontend/
│   │
│   ├── src/
│   │   ├── App.jsx
│   │   ├── api.js
│   │   ├── components/
│   │   │   ├── RequirementsForm.jsx
│   │   │   ├── Results.jsx
│   │   │   ├── MatchCard.jsx
│   │   │   ├── Explanation.jsx
│   │   │   └── Pipeline.jsx
│   │   │
│   │   └── styles.css
│   │
│   ├── package.json
│   └── ...
│
└── README.md
```

---

# ⚙️ Installation & Setup

## Prerequisites

- Python 3.x
- Node.js and npm
- Supabase / PostgreSQL database
- Configured environment variables

## 1. Clone the Repository

```bash
git clone https://github.com/p4janhavi-creator/Raggy.git

cd Raggy
```

## 2. Backend Setup

Navigate to the backend directory:

```bash
cd Raggy-main-merged/Raggy-main
```

Create a virtual environment:

```bash
python -m venv .venv
```

Activate it on Windows:

```bash
.venv\Scripts\activate
```

Install dependencies:

```bash
python -m pip install -r requirements-local.txt
```

Configure the required environment variables for your database and other backend services.

Start the backend:

```bash
python -m uvicorn app.main:app --reload
```

Backend:

```text
http://localhost:8000
```

API documentation:

```text
http://localhost:8000/docs
```

## 3. Frontend Setup

Open a separate terminal:

```bash
cd raggy-frontend
```

Install dependencies:

```bash
npm install
```

Start the development server:

```bash
npm run dev
```

Frontend:

```text
http://localhost:5173
```

## 4. Run Raggy

Start both backend and frontend servers.

Open the frontend in your browser, enter your project requirements, and generate architecture recommendations.

---

# 🚀 Future Enhancements

* 🤖 More Robust AI-Powered Requirement Extraction
* 📊 Advanced Recommendation Quality Analytics
* 🧠 Improved Semantic Ranking Strategies
* 📈 Expanded RAG Architecture Knowledge Base
* 🔍 Deeper Technology Compatibility Analysis
* 📋 More Detailed Score Contribution Explanations
* 🌐 Additional Document and Data Source Support
* 🧪 Expanded Independent Evaluation and Benchmarking

---

# 🎓 Learning Outcomes

Raggy brings together several areas of software engineering and AI development:

- Full-Stack Application Development
- REST API Design with FastAPI
- React Application Architecture
- PostgreSQL and Vector Database Integration
- Semantic Similarity and Embedding-Based Retrieval
- Multi-Criteria Decision Making
- Document Processing and Information Extraction
- Recommendation System Design
- Software Testing and Evaluation Methodology
- Explainable AI System Design

---

# 👩‍💻 Author

**Janhavi Patil**

BE — Artificial Intelligence & Data Science

Interested in Artificial Intelligence, Data Science, Backend Engineering, and building practical software systems that solve real-world problems.

---

# ⭐ Support

If you find Raggy interesting, consider giving the repository a ⭐ on GitHub!

Your support helps make the project more visible and motivates further development.

---

<p align="center">

**Raggy — From Project Requirements to Informed RAG Architecture Decisions.**

</p>
