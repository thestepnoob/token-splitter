# LLM Token Splitter

A specialized utility for splitting large documents into token-optimized chunks suitable for Large Language Models (LLMs) like Claude, Gemini, or GPT-4. It features a graphical interface built with Kivy for ease of use.

## 🚀 Features

- **Token-Aware Splitting**: Uses **tiktoken** to accurately measure token counts based on specific LLM encodings.
- **Context Preservation**: Implements a configurable **overhang (overlap)** system to ensure that context is maintained between chunks.
- **Multi-Format Support**:
  - Plain Text (.txt)
  - Markdown (.md)
  - PDF (via PyPDF2)
  - HTML (via BeautifulSoup)
- **Graphical Interface**: Easy-to-use cross-platform UI built with **Kivy**.
- **Asynchronous Processing**: Background threading ensures the UI remains responsive during large file operations.

## 🛠 Tech Stack

- **Framework**: Kivy
- **Tokenization**: OpenAI Tiktoken
- **Parsing**: PyPDF2, BeautifulSoup4

## 📋 Setup & Installation

### 1. Prerequisites

- **Python**: 3.9+

### 2. Installation

1. Clone the repository.
2. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

### 3. Usage

1. Run the application:

   ```bash
   python token_splitter.py
   ```

2. Enter the input file path and the target output directory.
3. Configure the maximum token limit (e.g., 850,000 for Gemini 1.5) and the number of overhang lines for context.
4. Click **"Start Splitting"**.

## 📜 License

MIT License.
