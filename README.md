# 🚀 AI-First CRM for Healthcare Professionals (CRM-AI)

An AI-powered Customer Relationship Management (CRM) assistant built for pharmaceutical sales representatives to streamline Healthcare Professional (HCP) interaction logging.

Instead of manually filling CRM forms, users simply describe their meeting in natural language. The system uses an LLM-powered workflow to extract structured information, recommend relevant materials, generate follow-up actions, and automatically populate CRM records.

---

## ✨ Key Features

- 🧠 Natural language interaction logging
- 👨‍⚕️ Automatic HCP identification
- 📋 AI-powered information extraction
- 📦 Material & sample recommendation engine
- 📅 Intelligent follow-up recommendation generation
- 🔄 Multi-step AI workflow using LangGraph
- 💬 Conversational CRM assistant
- 🗄️ PostgreSQL interaction history
- ⚡ FastAPI REST backend
- ⚛️ React + TypeScript frontend
- 🐳 Dockerized deployment

---

# 🏗️ System Architecture

```
                 User
                   │
                   ▼
        React + TypeScript Frontend
                   │
          REST API (FastAPI)
                   │
                   ▼
           LangGraph AI Workflow
 ┌─────────────────────────────────────┐
 │ Intent Classification               │
 │          │                          │
 │          ▼                          │
 │ Interaction Logging                 │
 │          │                          │
 │          ▼                          │
 │ Material Recommendation             │
 │          │                          │
 │          ▼                          │
 │ Follow-up Recommendation            │
 │          │                          │
 │          ▼                          │
 │ Database Update                     │
 └─────────────────────────────────────┘
                   │
                   ▼
             PostgreSQL Database
```

---

## 🤖 LangGraph Multi-Agent Workflow

The application is orchestrated using **LangGraph**, where each user request is routed through specialized AI tools based on the detected intent.

### 1. Intent Classifier

**Purpose**
- Analyzes the user's natural language request.
- Identifies the appropriate workflow to execute.

**Supported Intents**
- Log Interaction
- Edit Interaction
- HCP Search
- Material Recommendation
- Follow-up Recommendation

**Example**

```text
User:
Met Dr. Ananya Rao today and shared Product X brochure.

↓

Intent:
log
```

---

### 2. Interaction Logger Tool

**Purpose**
- Extracts structured information from natural language.
- Matches the HCP from the CRM database.
- Creates a new interaction record in PostgreSQL.

**Extracted Information**

- HCP Name
- Hospital
- Date
- Time
- Interaction Type
- Attendees
- Topics Discussed
- Materials Shared
- Samples Distributed
- Sentiment
- Outcome
- Follow-up

---

### 3. Material Recommendation Tool

**Purpose**
- Detects brochures, product samples, safety documents, and marketing materials mentioned in the conversation.
- Automatically updates the interaction with recommended materials.

**Example**

```text
User:
Please send Product X brochure and 2 samples.

↓

Materials Shared:
• Product X Brochure

Samples Distributed:
• Product X (2)
```

---

### 4. Follow-up Recommendation Tool

**Purpose**
- Uses the Groq LLM to generate intelligent next-step recommendations based on the interaction.

**Example Output**

- Schedule follow-up meeting
- Send product information
- Provide additional samples
- Invite the HCP to a speaker program

Generated follow-up suggestions are stored in PostgreSQL for future tracking.

---

### 5. Interaction Editor Tool

**Purpose**
- Updates an existing interaction without creating a new record.
- Supports modifying any interaction field.

**Example**

```text
User:
Change the sentiment to Neutral.

↓

Database Updated

Sentiment = Neutral
```

---

## 🔄 Workflow Execution

```text
User Message
      │
      ▼
Intent Classifier
      │
      ├──────────────┐
      │              │
      ▼              ▼
Interaction Logger   Interaction Editor
      │
      ▼
Material Recommendation
      │
      ▼
Follow-up Recommendation
      │
      ▼
PostgreSQL Database
      │
      ▼
Structured Response to Frontend
```

---

## 🧠 AI Capabilities

- Natural Language Understanding
- Intent Classification
- Information Extraction
- Automatic HCP Recognition
- Structured CRM Data Generation
- Material Recommendation
- Follow-up Recommendation
- PostgreSQL Persistence
- LangGraph Multi-Agent Workflow

---

# 🤖 AI Workflow

The application follows a multi-agent workflow orchestrated using **LangGraph**.

### 1. Intent Classification

Determines what the user wants to do.

Examples:

- Log a new interaction
- Edit an existing interaction
- Search an HCP
- Recommend materials
- Generate follow-ups

↓

### 2. Information Extraction

The LLM extracts structured entities including:

- HCP Name
- Hospital
- Interaction Type
- Date & Time
- Attendees
- Topics Discussed
- Sentiment
- Outcome
- Materials Shared
- Samples Distributed
- Follow-up Actions

↓

### 3. Interaction Logging

Validated information is stored in PostgreSQL using SQLAlchemy models.

↓

### 4. Material Recommendation

Automatically identifies requested brochures, product literature, and samples.

↓

### 5. Follow-up Recommendation

Uses the LLM to generate personalized next actions based on:

- Discussion topics
- Interaction outcome
- HCP sentiment

↓

### 6. CRM Form Population

The frontend receives structured JSON and auto-fills the CRM interaction form.

---

# 🛠️ Technology Stack

| Layer | Technologies |
|--------|--------------|
| Frontend | React, TypeScript, Redux Toolkit, Vite |
| Backend | FastAPI, Pydantic, SQLAlchemy, Alembic |
| AI Workflow | LangGraph, LangChain |
| LLM | Groq (Llama 3.3 70B) |
| Database | PostgreSQL |
| Containerization | Docker, Docker Compose |

---

# 📂 Project Structure

```
crm-ai
│
├── backend
│   ├── app
│   │   ├── agents
│   │   ├── api
│   │   ├── database
│   │   ├── models
│   │   ├── schemas
│   │   ├── services
│   │   ├── settings.py
│   │   ├── tools
│   │   └── utils
│   │
│   ├── Dockerfile
│   └── requirements.txt
│
├── frontend
│   ├── src
│   ├── public
│   ├── package.json
│   └── vite.config.ts
│
├── screenshots
│
├── docker-compose.yml
│
└── README.md
```

---

# 💬 Example Interaction

### User Input

> Met Dr. Ananya Rao today at City Cancer Center. We discussed hypertension management. I shared the Product X brochure and distributed 2 samples. She showed strong interest in Product X and agreed to evaluate it for suitable patients. Schedule a follow-up visit next week.

---

### AI Extracted Information

| Field | Value |
|--------|-------|
| HCP | Dr. Ananya Rao |
| Hospital | City Cancer Center |
| Interaction Type | Meeting |
| Date | Today |
| Topic | Hypertension Management |
| Materials Shared | Product X Brochure |
| Samples | 2 |
| Sentiment | Positive |
| Outcome | Interested in Product Evaluation |
| Follow-up | Next Week |

---

### AI Generated Follow-ups

- Schedule a follow-up meeting
- Share latest clinical evidence
- Send additional product literature
- Monitor prescribing interest

---

# 📸 Application Screenshots

## Chat Assistant

![Chat Interface](screenshots/Chat_interface.png)

---

## Auto-filled CRM Form

![Interaction Form](screenshots/Auto-filled_interaction.png)

---

## Dashboard

![Dashboard](screenshots/Dashboard.png)

---

# 🚀 Getting Started

## Prerequisites

- Docker
- Docker Compose

(Optional)

- Python 3.13+
- Node.js 22+

---

## Clone Repository

```bash
git clone https://github.com/sivakasiraja/crm-ai.git

cd crm-ai
```

---

## Environment Variables

Create:

```
backend/.env
```

Example:

```env
DATABASE_URL=postgresql+psycopg2://crm_ai:crm_ai@postgres:5432/crm_ai

GROQ_API_KEY=YOUR_GROQ_API_KEY

GROQ_MODEL=llama-3.3-70b-versatile

CORS_ORIGIN=http://localhost:5173
```

---

## Run Using Docker

```bash
docker compose up --build
```

---

## Application URLs

Frontend

```
http://localhost:5173
```

Backend

```
http://localhost:8000
```

Swagger API

```
http://localhost:8000/docs
```

Health Check

```
http://localhost:8000/health
```

---

# 🔄 AI Pipeline

```
User Message
      │
      ▼
Intent Classification
      │
      ▼
Information Extraction
      │
      ▼
Interaction Logging
      │
      ▼
Material Recommendation
      │
      ▼
Follow-up Recommendation
      │
      ▼
PostgreSQL
      │
      ▼
Auto-filled CRM Form
```

---

## 📌 Key Learning Outcomes

This project demonstrates:

- Building AI-powered workflows using LangGraph
- Integrating Groq Llama 3.3 with FastAPI
- Designing multi-agent architectures
- Converting unstructured conversations into structured CRM records
- Implementing PostgreSQL persistence with SQLAlchemy
- Creating a modern React + TypeScript frontend
- Building containerized full-stack applications using Docker Compose

---

# 🎯 Future Enhancements

- 🎤 Voice-to-text interaction logging
- 📄 OCR for business cards and prescriptions
- 📅 Google Calendar & Outlook integration
- 📧 Gmail follow-up automation
- 📚 RAG-powered medical literature retrieval
- 📊 Analytics dashboard
- 📱 Mobile application
- 🔔 Smart reminders
- 📈 Interaction trend analysis
- 🌍 Multi-language support

---

# 👨‍💻 Author

**Siva Kasi Raja M**

---

## ⭐ If you found this project useful, consider giving it a star.