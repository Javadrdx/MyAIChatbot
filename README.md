# 🤖 My AI Chatbot

A modern AI-powered chatbot built using **Python, Streamlit, and OpenRouter**. It provides an interactive conversational experience with AI-generated responses through a cloud-based AI model.

## 🌐 Live Demo

**[Try My AI Chatbot](https://myaichatbot-p0hh.onrender.com)**

## ✨ Features

- 💬 Interactive AI conversations
- ⚡ Streaming AI responses
- 🧠 Conversation context and memory
- 🌙 Modern dark interface
- ☁️ Cloud-based AI inference using OpenRouter
- 🤖 Automatic free-model routing
- 🛡️ API key stored securely using environment variables
- 📱 Web-based interface

## 🛠️ Technologies Used

| Technology | Purpose |
|---|---|
| Python | Backend programming |
| Streamlit | User interface |
| OpenRouter API | AI model integration |
| Requests | API communication |
| Git & GitHub | Version control |
| Render | Cloud deployment |

## 📂 Project Structure

```text
MyAIChatbot/
│
├── app.py
├── chat.py
├── requirements.txt
├── .gitignore
└── README.md
```

## 💻 Run Locally

### 1. Clone the repository

```bash
git clone https://github.com/Javadrdx/MyAIChatbot.git
```

### 2. Open the project folder

```bash
cd MyAIChatbot
```

### 3. Create a virtual environment

```bash
python -m venv .venv
```

### 4. Activate the environment

Windows:

```bash
.venv\Scripts\activate
```

### 5. Install dependencies

```bash
pip install -r requirements.txt
```

### 6. Configure your API key

Set your OpenRouter API key as an environment variable.

PowerShell:

```powershell
$env:OPENROUTER_API_KEY="your_api_key"
```

Get your API key from [OpenRouter](https://openrouter.ai/).

### 7. Run the chatbot

```bash
streamlit run app.py
```

Open `http://localhost:8501` in your browser.

## 🚀 Deployment

This project is deployed using **Render** and connected to GitHub for code updates.

## 👨‍💻 Developer

**Javad Pasha**

- GitHub: [@Javadrdx](https://github.com/Javadrdx)
- Project: [MyAIChatbot](https://github.com/Javadrdx/MyAIChatbot)

---

⭐ If you like this project, consider giving it a star!

**Built with Python and AI.**