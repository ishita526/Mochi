# Mochi — Your Little Desktop Companion

<p align="center">
  <strong>A tiny companion. A little more joy. A more productive day.</strong>
</p>

<p align="center">
  <img src="assets/mochi-preview.png" width="220" alt="Mochi Desktop Companion"/>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.x-blue?logo=python"/>
  <img src="https://img.shields.io/badge/GUI-PySide6-green"/>
  <img src="https://img.shields.io/badge/Platform-Windows-lightgrey?logo=windows"/>
  <img src="https://img.shields.io/badge/Status-In%20Development-orange"/>
</p>

## About Mochi

Meet Mochi, your adorable little desktop companion!

Mochi is a lightweight desktop application built with Python and PySide6 that brings a cute animated rabbit to your screen while helping you stay productive.

Instead of another conventional productivity application, Mochi makes everyday productivity a little more interactive and enjoyable.

Whether it's reminding you to drink water, keeping you company while you work, or reacting to your desktop activities, Mochi is designed to make your everyday computer experience feel more personal.

The idea is simple: **productivity doesn't have to feel boring.**

## Features

### Implemented

- **Floating Desktop Companion** — Mochi stays visible on your desktop as an animated companion.
- **Custom Animations** — Expressive PNG-frame animations bring Mochi to life.
- **Interactive Greetings** — Mochi enters the screen, looks around, hops, and greets you.
- **Water Reminders** — Mochi reminds you to stay hydrated with a dedicated drinking-water animation.
- **Animated Exit** — Mochi can leave the screen using a custom exit animation.

### Upcoming

- Daily Task Manager
- Pending Task Reminders
- Pomodoro Timer
- Productivity Tracker
- Coding Session Tracker
- Low Battery and Full Charge Alerts
- Website Blocking During Focus Sessions
- Voice Control with the wake phrase "Hey Mochi!"

*Features are being developed incrementally.*

## Tech Stack

| Technology | Purpose |
|---|---|
| Python | Core application logic |
| PySide6 | Desktop GUI and floating window |
| PNG Image Sequences | Character animations |
| Git & GitHub | Version control |

## Project Structure

```text
Mochi/
│
├── assets/
│   └── animations/
│       ├── idle/
│       ├── greeting/
│       ├── hop/
│       ├── drinking/
│       └── exit/
│
├── main.py
├── requirements.txt
├── README.md
└── .gitignore
```

*The structure above illustrates the main project organization; update it as additional modules are introduced.*

## Getting Started

### Prerequisites

- Python 3.x
- pip
- Git

### 1. Clone the repository

```bash
git clone https://github.com/ishita526/Mochi.git
```

### 2. Navigate to the project directory

```bash
cd Mochi
```

### 3. Create a virtual environment

```bash
python -m venv .venv
```

### 4. Activate the environment

**Windows (PowerShell):**

```powershell
.venv\Scripts\Activate.ps1
```

### 5. Install dependencies

```bash
pip install -r requirements.txt
```

If you haven't created a requirements file yet:

```bash
pip install PySide6
```

### 6. Run Mochi

```bash
python main.py
```

## Development Roadmap

| Stage | Development | Status |
|---|---|---|
| 1 | Floating Mochi and desktop integration | Complete |
| 2 | Character animations and interactions | Complete |
| 3 | Animated greetings and screen transitions | Complete |
| 4 | Water reminder and exit animations | Complete |
| 5 | Daily Task Manager | Upcoming |
| 6 | Productivity and focus tools | Planned |
| 7 | System event reactions | Planned |
| 8 | Voice Control — Hey Mochi! | Planned |

## Vision

Mochi is more than a desktop pet.

The long-term goal is to build an interactive desktop companion that combines:

- Personal productivity
- Desktop automation
- Intelligent reminders
- Voice interaction
- Context-aware assistance
- A playful and expressive character

The vision is to gradually evolve Mochi from a simple animated desktop pet into a personalized AI-powered desktop companion.

## Developer

**Developed by [Ishita Zope](https://github.com/ishita526)**

- GitHub: [@ishita526](https://github.com/ishita526)
- LinkedIn: [Ishita Zope](https://www.linkedin.com/in/ishita-zope/)

---

<p align="center">
  Made with love, Python, and lots of care for Mochi.
</p>
