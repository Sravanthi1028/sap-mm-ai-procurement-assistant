# 📦 SAP MM AI Procurement Assistant

### 🚀 Intelligent Procurement | Inventory Management | Supplier Insights

An AI-powered procurement assistant inspired by **SAP S/4HANA Fiori**, combining SAP Materials Management (MM) concepts with Python, Streamlit, Pandas, and Google Gemini AI.

The application provides a centralized interface to explore procurement data, monitor purchase orders, analyse supplier performance, track inventory, and obtain AI-powered procurement insights.

---

## 🌟 Project Overview

The SAP MM AI Procurement Assistant aims to simplify procurement analysis by combining enterprise procurement workflows with Generative AI.

It provides an interactive dashboard and an AI assistant that helps users understand procurement information through natural-language questions.

## ✨ Key Features

### 📊 1. Procurement Dashboard
- Monitor total purchase orders.
- View approved and pending orders.
- Analyse overall procurement value.
- Visualize procurement status.

### 📑 2. Purchase Order Management
- View purchase order records.
- Explore supplier and material details.
- Monitor purchasing status.
- Analyse purchase order information.

### 🤖 3. AI Procurement Assistant
- Gemini-powered natural-language interaction.
- Ask questions about procurement data.
- Identify pending purchase orders.
- Generate procurement insights from available data.

### 🏭 4. Inventory Management
- Explore material and stock information.
- Monitor inventory records.
- Review material requirements.

### 🤝 5. Supplier Performance
- Analyse supplier-related information.
- Explore supplier performance records.

### 🧾 6. Goods Receipt & Invoice Data
- Explore goods receipt records.
- Review invoice information.
- Organize procurement-related datasets.

---

## 🛠️ Technology Stack

| Technology | Purpose |
|---|---|
| Python | Application development |
| Streamlit | Interactive web interface |
| Pandas | Data processing and analysis |
| Google Gemini API | Generative AI integration |
| python-dotenv | Environment variable management |
| CSV | Procurement data storage |

---

## 📁 Project Structure

```text
SAP_MM_AI_Assistant/
│
├── app.py
├── test_app.py
├── requirements.txt
├── README.md
├── .gitignore
├── .env.example
│
├── purchase_orders.csv
├── supplier_performance.csv
│
├── data/
│   ├── invoices.csv
│   ├── material_requirements.csv
│   ├── goods_receipts.csv
│   └── inventory.csv
│
└── venv/
```

---

## ⚙️ Installation & Setup

### 1. Clone the Repository

```bash
git clone https://github.com/your-username/sap-mm-ai-procurement-assistant.git
```

### 2. Navigate to the Project

```bash
cd sap-mm-ai-procurement-assistant
```

### 3. Create a Virtual Environment

```bash
python -m venv venv
```

### 4. Activate the Environment

**Windows PowerShell:**

```powershell
venv\Scripts\activate
```

### 5. Install Dependencies

```bash
pip install -r requirements.txt
```

### 6. Configure Gemini API

Create a `.env` file in the project root directory:

```env
GEMINI_API_KEY=your_gemini_api_key_here
```

Get your API key from [Google AI Studio](https://aistudio.google.com/).

### 7. Run the Application

```bash
streamlit run app.py
```

Open your browser at:

```text
http://localhost:8501
```

---

## 🔐 Environment Variables

For security, the actual `.env` file must not be committed to GitHub.

Use `.env.example` as a configuration template:

```env
GEMINI_API_KEY=your_gemini_api_key_here
```

Add `.env` and `venv/` to `.gitignore`.

---

## 🖥️ Application Preview

The application provides an SAP Fiori-inspired interface with procurement dashboards, purchase order information, and an AI procurement assistant.

---

## 🏗️ Architecture

```text
       User
        |
        v
  Streamlit Interface
        |
        v
  Python Application
        |
   +----+----------+
   |               |
   v               v
Pandas CSV     Gemini API
Processing     Integration
   |               |
   +-------+-------+
           |
           v
   Procurement Insights
```

---

## 🎯 Project Objectives

- Combine SAP MM business process concepts with Generative AI.
- Simplify purchase order and inventory data analysis.
- Provide natural-language access to procurement information.
- Demonstrate practical applications of Python and LLM integration in enterprise workflows.

---


## 🔮 Future Enhancements

- Live SAP S/4HANA API integration.
- Automated procurement recommendations.
- Advanced supplier evaluation.
- Predictive inventory and replenishment insights.
- Role-based access control.
- Advanced procurement analytics.

---
