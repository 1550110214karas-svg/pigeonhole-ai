# Pigeonhole AI 🐦

An AI-powered interactive teaching tool for the **Pigeonhole Principle** (鸽巢问题), designed for 6th-grade math classrooms. Built with Zhipu GLM-4-Flash, this tool helps students explore, practice, and master one of the most abstract concepts in elementary mathematics.

> 🏆 Submitted to the 2026 National Teacher AI Application Case Competition (创AI Track)

## ✨ Features

- 🧮 **Principle Calculator** — Input any numbers, AI walks you through a 4-step reasoning process
- 🔬 **AI Inquiry Lab** — Drag-and-drop experiments with 4 real-life scenarios (apples/baskets, pigeons/nests, students/desks, zodiac signs)
- 📝 **Smart Quizzes** — 3 difficulty levels with AI-powered error diagnosis (calculation, reading, or conceptual mistakes)
- 📊 **Learning Dashboard** — ECharts visualizations of accuracy by difficulty, error type analysis, and AI personalized study advice
- 💬 **AI Chat Panel** — Ask anything about pigeonhole principle, AI tutor responds in real-time

## 🚀 Quick Start

### Prerequisites
- Python 3.6+
- Internet connection (for AI features)

### Installation

```bash
git clone https://github.com/1550110214karas-svg/pigeonhole-ai.git
cd pigeonhole-ai
pip install -r requirements.txt
```

### Configure AI (Optional)

1. Register at [Zhipu Open Platform](https://open.bigmodel.cn/)
2. Create an API Key
3. Create `api_key.txt` in the project folder and paste your key

> Without an API key, all features except AI chat still work perfectly.

### Run

**Windows:** Double-click `start.bat`

**Or manually:**
```bash
python server.py
```

Then open http://localhost:8000 in your browser.

## 🏗️ Architecture

```
pigeonhole-ai/
├── gc.html          # Single-page application (HTML/CSS/JS)
├── server.py        # Local server + Zhipu API proxy
├── start.bat        # One-click launcher (Windows)
├── requirements.txt # Python dependencies
├── api_key.txt      # API key (create your own)
└── learning_data.db   # Auto-generated learning data (SQLite)
```

- **Frontend**: Pure HTML5/CSS3/JavaScript, zero framework dependency
- **Charts**: ECharts 5.4.3 (CDN)
- **Backend**: Python built-in http.server
- **AI**: Zhipu GLM-4-Flash (Chinese LLM, free tier available)

## 📊 Classroom Results

| Difficulty | Accuracy |
|-----------|----------|
| Easy | 100% |
| Medium | 88.9% |
| Hard | 66.7% |
| **Overall** | **83.3%** |

## 🤝 Contributing

This is an open-source educational tool. Feel free to:
- Fork and adapt for other math topics
- Report bugs or suggest features via Issues
- Submit Pull Requests

## 📄 License

MIT License — free to use, modify, and distribute.

## 🙏 Acknowledgments

- AI powered by [Zhipu GLM-4-Flash](https://open.bigmodel.cn/)
- Charts by [Apache ECharts](https://echarts.apache.org/)
- Developed with assistance from [Coze AI Agent](https://www.coze.cn/)
