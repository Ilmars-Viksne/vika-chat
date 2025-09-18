# Vika Chat UI

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python Version](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![Framework](https://img.shields.io/badge/UI-PyQt6-green.svg)](https://www.riverbankcomputing.com/software/pyqt/)

A robust, extensible, and production-ready three-panel chat application built with PyQt6. This project serves as a powerful foundation for creating custom chat interfaces, featuring a pluggable architecture for conversation engines, advanced search capabilities, and a clean, modern UI.


## Table of Contents

- [Features](#features)
- [Getting Started](#getting-started)
  - [For End-Users: Download the Executable](#for-end-users-download-the-executable)
  - [For Developers: Running from Source](#for-developers-running-from-source)
- [Usage](#usage)
  - [The Three-Panel Layout](#the-three-panel-layout)
  - [Searching Conversations](#searching-conversations)
- [Project Structure](#project-structure)
- [Architecture and Design](#architecture-and-design)
  - [Pluggable Conversation Engine](#pluggable-conversation-engine)
  - [Extensible UI](#extensible-ui)
  - [Data Persistence](#data-persistence)
- [Packaging and Distribution](#packaging-and-distribution)
  - [1. Creating a Pip Package](#1-creating-a-pip-package)
  - [2. Creating a Standalone Executable (PyInstaller)](#2-creating-a-standalone-executable-pyinstaller)
- [Configuration and Theming](#configuration-and-theming)
- [Contributing](#contributing)
- [Disclaimer](#disclaimer)
- [License](#license)

## Features

- **Modern Three-Panel Interface**:
  - **Left Panel**: Quick access to recent conversations, global search, and advanced filtering.
  - **Center Panel**: Main chat display area for the active conversation.
  - **Right Panel**: Full conversation history or dynamic search results.
- **Advanced Search and Filtering**:
  - Full-text search across conversation titles or message content.
  - Fuzzy search with an adjustable similarity threshold.
  - Filter by message role (User/Assistant) and date range.
- **Context-Aware Pluggable Engine**:
  - The UI is decoupled from the chat logic. The engine receives the **entire conversation history**, enabling the creation of powerful, stateful backends that can connect to real AI models (GPT, Llama, Gemini, etc.).
- **Extensible and Object-Oriented Design**:
  - The main `VikaUI` class is designed to be subclassed.
  - Developers can override specific methods (e.g., `_setup_left_panel`) to customize the UI without modifying the core code.
- **Robust Data Management**:
  - Chat history is saved to a user-specific data directory (e.g., `~/.local/share/Vika`), not the application folder.
  - Uses the `appdirs` library for cross-platform compatibility.
- **Production-Ready Packaging**:
  - Includes a `setup.py` and `MANIFEST.in` for standard `pip` packaging.
  - Comes with a pre-configured `VikaChat.spec` file to build a single, distributable `.exe` using PyInstaller.

## Getting Started

### For End-Users: Download the Executable

The easiest way to run Vika Chat is to download the pre-compiled executable for your operating system.

1.  Go to the [**Releases**](https://github.com/your-repo/vika-chat/releases) page of this repository.
2.  Download the `VikaChat.exe` (for Windows) or the equivalent file for your OS.
3.  No installation is needed. Simply run the file to start the application.

### For Developers: Running from Source

If you want to run the latest code, customize the application, or contribute to development, you can run it directly from the source code.

**Prerequisites**:
- Python 3.8 or newer
- Git

**1. Clone the Repository**
```bash
git clone https://github.com/your-repo/vika-chat.git
cd vika-chat
```

**2. Create and Activate a Virtual Environment**
It is highly recommended to use a virtual environment to manage dependencies.
```bash
# For Windows
python -m venv venv
venv\Scripts\activate

# For macOS/Linux
python3 -m venv venv
source venv/bin/activate
```

**3. Install Dependencies**
The project's dependencies are listed in `requirements.txt`.
```bash
pip install -r requirements.txt
```

**4. Run the Application**
The main entry point is the `run_vika.py` script.
```bash
python scripts/run_vika.py
```

## Usage

### The Three-Panel Layout

- **Left Panel**: Start a "New Chat" or use the search bar to find past conversations. The "Advanced" dropdown reveals powerful filters for date and content. Click on a title in the "Recent" list to load a conversation.
- **Center Panel**: This is where you interact. Type your message in the input box at the bottom and press Enter or click "Send". The conversation is displayed above.
- **Right Panel**: By default, this shows your entire chat history. When you perform a search, this panel updates to show the search results, ranked by relevance. Right-click on an item in this list to rename or delete it.

### Searching Conversations

1.  **Basic Search**: Type a keyword into the search bar and press Enter or click "Search".
2.  **Advanced Search**: Click the "Advanced" button to expand the filter panel.
    - **Scope**: Choose to search in "Titles" only or within "Messages".
    - **Roles**: When searching messages, you can limit the search to user messages or assistant responses.
    - **Date**: Enable the "From" and "To" checkboxes to filter by a specific date range.
    - **Fuzzy threshold**: Adjust the slider to find results that are "close" to your search term, even with typos. A lower value is more lenient.
3.  **Clear Search**: Click the "Clear" button to exit search mode and restore the full conversation history.

## Project Structure

The codebase is organized into a standard Python package for maintainability and distribution.

```
vika-chat/
├── vika/
│   ├── __init__.py
│   ├── data.py         # Data models (Message, Conversation) and ChatManager
│   ├── engine.py       # IConversationEngine protocol and DemoConversationEngine
│   ├── ui.py           # The main VikaUI class and all PyQt6 components
│   ├── utils.py        # Helper functions for loading resources (icons, etc.)
│   └── resources/
│       ├── __init__.py   # Makes 'resources' a sub-package
│       └── logo.svg    # Application resources
│
├── scripts/
│   └── run_vika.py     # The main entry point to launch the application
│
├── setup.py            # Packaging script for setuptools/pip
├── MANIFEST.in         # Tells setuptools to include non-Python files
├── requirements.txt    # Project dependencies
├── VikaChat.spec       # PyInstaller build configuration
└── README.md           # This file
```

## Architecture and Design

### Pluggable Conversation Engine

The application's UI (`VikaUI`) is completely decoupled from the logic that generates chat responses. This is achieved through **Dependency Injection** and a `Protocol`.

The `vika/engine.py` file defines `IConversationEngine`, which acts as a contract that any custom engine must follow. The key feature is that the engine's `get_response` method receives the **entire `Conversation` object**, giving it full access to the message history.

**The Protocol:**
```python
# vika/engine.py
from .data import Conversation
from typing import Protocol

class IConversationEngine(Protocol):
    def get_response(self, conversation: Conversation) -> str:
        ...
```

This context-aware design makes it possible to create powerful engines that can maintain coherent, multi-turn conversations.

**Example: Creating a Custom History-Aware Engine**
Here is how you could create a new engine that counts the messages it has received:
```python
# my_new_engine.py
from vika.engine import IConversationEngine
from vika.data import Conversation

class HistoryAwareEngine(IConversationEngine):
    def get_response(self, conversation: Conversation) -> str:
        user_message_count = sum(1 for msg in conversation.messages if msg.role == 'user')
        last_user_message = conversation.messages[-1].content
        return (
            f"I have received {user_message_count} messages from you in this chat. "
            f"Your last message was: '{last_user_message}'"
        )
```

You would then "plug in" this new engine by instantiating it in `scripts/run_vika.py`.

### Extensible UI

The `VikaUI` class is designed to be inherited. Most UI setup methods are "protected" (e.g., `_setup_left_panel`), making it easy for a developer to create a derived class with a modified layout without touching the original code.

**Example: Creating a custom UI with a different header**
```python
# my_custom_app.py
from PyQt6.QtWidgets import QLabel
from vika.ui import VikaUI
from vika.engine import DemoConversationEngine

class CustomVika(VikaUI):
    def _create_left_panel_header(self):
        """Overrides the original header to display a simple label."""
        return QLabel("My Custom Chat App")

if __name__ == "__main__":
    # ... standard app setup ...
    engine = DemoConversationEngine()
    window = CustomVika(conversation_engine=engine) # Instantiate the custom class
    window.show()
    # ...
```

### Data Persistence

The `vika/data.py` module handles all data operations. The `ChatManager` class saves and loads conversations as a JSON file. To ensure a clean user experience, it uses the `appdirs` library to store this file in a standard, user-specific data directory (e.g., `C:\Users\<User>\AppData\Local\VikaLLM\Vika` on Windows).

## Packaging and Distribution

The project is configured for two main distribution methods.

### 1. Creating a Pip Package

This method allows other developers to install your application as a library.

- **`setup.py`**: Defines the package metadata, dependencies, and entry points.
- **`MANIFEST.in`**: Ensures that non-Python files, like `logo.svg`, are included in the package.

To build and install the package locally, run:
```bash
pip install .
```
After installation, the application can be run from anywhere in the terminal using the command `vika-chat`.

### 2. Creating a Standalone Executable (PyInstaller)

For end-users, a single `.exe` file is ideal. This project uses **PyInstaller** for this.

- **`VikaChat.spec`**: This is the PyInstaller build configuration file. It has been pre-configured to:
  - Build a **single executable file**.
  - Run in **windowed mode** (no console).
  - Embed the `logo.ico` as the application icon.
  - Correctly bundle the `vika/resources` data folder.

**To build the executable:**
1.  Install PyInstaller: `pip install pyinstaller`
2.  Make sure you have a valid `logo.ico` file in the project root.
3.  Run the build command:
    ```bash
    pyinstaller VikaChat.spec
    ```
4.  The final `VikaChat.exe` will be located in the `dist/` folder.

**Troubleshooting**: If the `.exe` file disappears after being created, your antivirus software (like Windows Defender) has likely flagged it as a false positive. You must add an exclusion for your project folder in your antivirus settings to prevent this.

## Configuration and Theming

Basic theming can be achieved by modifying the `STYLE_SHEETS` dictionary in `vika/ui.py`. This dictionary contains Qt Style Sheets for different widget types. A custom dictionary can also be passed to the `VikaUI` constructor for more advanced theming.

```python
# vika/ui.py
STYLE_SHEETS = {
    'list_widget': """...""",
    'button': """...""",
    # ...
}
```

## Contributing

Contributions are welcome! Whether it's reporting a bug, suggesting a feature, or submitting a pull request, your help is appreciated.

1.  **Fork** the repository.
2.  Create a new branch (`git checkout -b feature/AmazingFeature`).
3.  Commit your changes (`git commit -m 'Add some AmazingFeature'`).
4.  Push to the branch (`git push origin feature/AmazingFeature`).
5.  Open a **Pull Request**.

## Disclaimer

**Please read the following disclaimer carefully before using the Vika Chat UI application.**

Your use of this software is at your own risk. The application is provided for educational and developmental purposes as a foundational template.

#### **1. Content Accuracy and Liability**

The Vika Chat UI is an interface that displays content generated by a pluggable conversation engine. The developers of this UI are **not responsible** for the accuracy, validity, safety, or appropriateness of the content generated by any conversation engine used with this application (including the default `DemoConversationEngine`).

Generated content may be inaccurate, incomplete, offensive, or reflect biases. **Always critically evaluate important information.** Do not rely solely on the generated responses for medical, legal, financial, or other professional advice.

#### **2. Data Privacy and Security**

All conversation data is stored **locally** on your machine in a JSON file. The location is determined by the `appdirs` library and is typically in a user-specific application data folder (e.g., `C:\Users\<User>\AppData\Local\VikaLLM\Vika` on Windows).

- This application **does not transmit your conversation data over the internet** in its default configuration.
- You are **solely responsible** for the security and privacy of the data stored on your own computer.
- **Do not input sensitive personal, financial, or confidential information** into the chat unless you are fully aware of the risks and have secured your local machine appropriately.

#### **3. No Warranty ("As-Is")**

This software is provided **"AS IS"**, without warranty of any kind, express or implied, including but not to the warranties of merchantability, fitness for a particular purpose, and noninfringement.

In no event shall the authors or copyright holders be liable for any claim, damages, or other liability, whether in an action of contract, tort, or otherwise, arising from, out of, or in connection with the software or the use or other dealings in the software. This includes, but is not limited to, data loss, system instability, or any other damages that may occur.

#### **4. Standalone Executable (PyInstaller Build)**

The provided standalone executable (`.exe`) is created using PyInstaller. This type of file bundles an application and its dependencies into a single package. Some antivirus or security software may flag such files as a "false positive" due to their behavior (extracting files to a temporary directory at runtime). While we have taken care to ensure the build is clean, you should always download the executable from the official [Releases](https://github.com/your-repo/vika-chat/releases) page of this repository to minimize risk.

## License

This project is licensed under the MIT License. See the [LICENSE.md](LICENSE.md) file for details.