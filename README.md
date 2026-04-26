# Data-ChatBot 🚀

An intelligent, AI-powered data analytics chatbot that translates natural language queries into real-time business insights. Built with a robust FastAPI backend and a high-performance Next.js frontend, it leverages Groq's high-speed LLMs to bridge the gap between complex SQL databases and conversational interfaces.

![Project Banner](https://img.shields.io/badge/Stack-FastAPI%20%7C%20Next.js%20%7C%20Supabase-blue)
![AI Powered](https://img.shields.io/badge/AI-Groq%20Llama%203.3-green)
![Status](https://img.shields.io/badge/Status-Production%20Ready-orange)

## ✨ Features

- **NL2SQL Engine**: Automatically generates complex PostgreSQL queries from natural language inputs using high-speed Groq AI models.
- **Hybrid Intent Classification**: Distinguishes between casual conversation, analytical data requests, and hybrid queries to provide contextually relevant responses.
- **Humanized Analytics**: Converts raw database rows into readable, conversational insights that speak the user's language (supports English, Hinglish, and Banglish).
- **Real-time Supabase Integration**: Seamlessly connects to a Supabase PostgreSQL backend for live data retrieval.
- **Multi-session Chat**: Persistent chat history with auto-generated session titles based on conversation context.
- **Enterprise-ready Architecture**: Features rate limiting (Slowapi), Pydantic validation, SQL security checks, and structured logging.
- **Premium UI/UX**: Sleek, dark-themed interface built with Next.js, Tailwind CSS 4, and smooth Framer Motion animations.

## 🛠️ Tech Stack

### Backend (Python/FastAPI)
- **Framework**: [FastAPI](https://fastapi.tiangolo.com/) (High performance, modern Python API)
- **AI Engine**: [Groq API](https://groq.com/) (Llama 3.3 70B model for ultra-fast inference)
- **Database**: [Supabase](https://supabase.com/) (PostgreSQL with real-time capabilities)
- **Validation**: [Pydantic v2](https://docs.pydantic.dev/) for strict schema enforcement
- **Security**: SQL validation and Rate limiting via [Slowapi](https://github.com/laurentS/slowapi)

### Frontend (TypeScript/Next.js)
- **Framework**: [Next.js 16](https://nextjs.org/) (App Router)
- **State Management**: [Zustand](https://github.com/pmndrs/zustand) (Lightweight and fast)
- **Styling**: [Tailwind CSS 4](https://tailwindcss.com/)
- **Animations**: [Framer Motion](https://www.framer.com/motion/)
- **Icons**: [Lucide React](https://lucide.dev/)

## 📂 Project Structure

```text
Data-ChatBot/
├── backend/                # FastAPI Application
│   ├── api/                # API Routers and Schemas
│   ├── services/           # AI Logic (Groq) & DB Service (Supabase)
│   ├── middleware/         # Rate limiting & Security
│   ├── tests/              # Unit tests for core logic
│   └── main.py             # Entry point
├── frontend/               # Next.js Application
│   ├── src/app/            # App Router (Pages)
│   ├── src/components/     # UI Components
│   ├── src/lib/            # API client and utilities
│   └── src/store/          # Zustand state management
└── README.md               # Documentation
```

## 🚀 Getting Started

### Prerequisites
- Python 3.9+
- Node.js 18+
- Groq API Key
- Supabase Account

### Backend Setup
1. Navigate to the backend directory:
   ```bash
   cd backend
   ```
2. Create and activate a virtual environment:
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # On Windows: .venv\Scripts\activate
   ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Create a `.env` file based on `.env.example` and add your keys:
   ```env
   AI_API_KEY=your_groq_key
   SUPABASE_URL=your_supabase_url
   SUPABASE_KEY=your_supabase_key
   ```
5. Run the server:
   ```bash
   uvicorn main:app --reload
   ```

### Frontend Setup
1. Navigate to the frontend directory:
   ```bash
   cd frontend
   ```
2. Install dependencies:
   ```bash
   npm install
   ```
3. Create a `.env.local` file:
   ```env
   NEXT_PUBLIC_API_URL=http://localhost:8000
   ```
4. Run the development server:
   ```bash
   npm run dev
   ```

## 🛡️ Security & Reliability

- **SQL Safety**: The AI is strictly limited to generating `SELECT` statements for the `orders` table only.
- **NULL Safety**: Built-in checks for timestamp calculations to prevent division errors or empty results.
- **Deterministic Prompting**: Strict system prompts ensure the AI does not hallucinate data and handles out-of-range queries gracefully.

## 📄 License

Distributed under the MIT License. See `LICENSE` for more information (if applicable).

---
*Built with ❤️ for data-driven decisions.*
