# GUI AI

GUI AI is a personal AI assistant powered by a locally hosted Large Language Model (LLM) through LM Studio.

The project integrates with Discord to provide an interactive AI companion capable of answering questions, remembering users, searching the web, and processing image inputs.

The goal of GUI AI is to create a customizable AI assistant with a modular architecture that supports memory, tools, and future AI capabilities.

---

# Features

## AI Chat Assistant

- Powered by local LLMs through LM Studio
- Discord-based interaction
- Supports natural conversations
- Supports image inputs
- Customizable AI behavior through prompts

---

## Memory System

GUI AI uses a dual-memory architecture consisting of short-term and long-term memory.

## Short-Term Memory

Short-term memory stores recent conversations to maintain context.

Example:

```
User:
I am building a Discord AI.

Assistant:
That sounds interesting!

User:
How can I add memory?
```

GUI AI can understand that the user is referring to the previous conversation.

Short-term memory is used for:

- Maintaining conversation flow
- Understanding follow-up questions
- Remembering recent topics

---

## Long-Term Memory

Long-term memory stores important information about users.

Examples:

- User preferences
- User interests
- Important facts shared by the user
- Personal information the user wants remembered

The AI automatically extracts important information from conversations and saves them.

Example:

```
User:
I am a Computer Science student.

Saved Memory:
User is a Computer Science student.
```

---

# Project Structure

```
GUI-AI/
|
├── bot.py
|   └── Main Discord bot application
|
├── ai.py
|   └── Handles AI communication with LM Studio
|
├── memory/
|   |
|   ├── memory.py
|   |   └── Long-term memory system
|   |
|   ├── short_term.py
|   |   └── Recent conversation memory
|   |
|   └── extractor.py
|       └── Extracts important memories
|
├── tools/
|   |
|   └── search.py
|       └── Web search functionality
|
├── .env
|   └── Environment variables
|
└── README.md
```

---

# Technologies Used

## Programming Language

- Python

## AI

- LM Studio
- Local LLM Models
- Prompt Engineering
- Memory Extraction

## Frameworks and Libraries

- discord.py
- SQLite
- python-dotenv

---

# Installation

## Requirements

Before running GUI AI, install:

- Python 3.10 or higher
- Discord Account
- Discord Bot Application
- LM Studio

---

# Setup

## 1. Clone the Repository

```bash
git clone <repository-url>

cd GUI-AI
```

---

## 2. Install Dependencies

Install the required Python packages:

```bash
pip install -r requirements.txt
```

---

## 3. Configure Environment Variables

Create a file named:

```
.env
```

Add your Discord bot token:

```env
DISCORD_TOKEN=your_discord_bot_token
```

---

# Setting Up LM Studio

1. Download and install LM Studio.

2. Download a compatible LLM model.

3. Open LM Studio.

4. Go to the Local Server tab.

5. Start the server.

The default API endpoint should be:

```
http://localhost:1234/v1
```

GUI AI uses this local server to communicate with the AI model.

---

# Creating a Discord Bot

## 1. Open Discord Developer Portal

Create a new application and add a bot.

## 2. Enable Intents

Enable:

```
Message Content Intent
```

## 3. Invite the Bot

Generate an OAuth2 URL with:

```
bot
applications.commands
```

permissions.

Invite the bot to your Discord server.

---

# Running GUI AI

Start LM Studio first.

Then run:

```bash
python bot.py
```

If successful, the console will show:

```
Logged in as GUI AI
```

The bot is now ready.

---

# Usage

## Chatting With GUI AI

### Direct Message

Open a DM with the bot and send:

```
Hello GUI AI
```

The bot will respond normally.

---

### Server Usage

Mention the bot:

```
@GUI AI Explain Python classes
```

GUI AI will respond.

---

# Commands

## /ping

Checks if the bot is online.

Example:

```
/ping
```

Response:

```
Pong!
```

---

## /summon

Connects GUI AI to your voice channel.

Usage:

1. Join a voice channel.
2. Run:

```
/summon
```

---

## /search (Currently Not Working)

Searches the web and provides AI-generated answers.

Example:

```
/search latest AI news
```

---

# Memory Usage

GUI AI automatically manages memory.

## Short-Term Memory

Stores:

- Recent messages
- Current conversation topics
- Previous instructions

Used to maintain context.

---

## Long-Term Memory

Stores:

- Important user information
- Preferences
- Facts about the user

Used to personalize future conversations.


The assistant can answer because the information was stored in memory.

---

# License

This project is currently developed for personal learning, experimentation, and AI research purposes.