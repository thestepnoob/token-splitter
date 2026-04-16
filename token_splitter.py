import os
import threading
from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.clock import mainthread

# Optional dependencies for parsing specific formats
try:
    import PyPDF2
except ImportError:
    PyPDF2 = None

try:
    from bs4 import BeautifulSoup
except ImportError:
    BeautifulSoup = None

# Tokenizer: Using tiktoken for high-performance and exact token counting.
# Fallback to a simple heuristic if tiktoken is not available.
try:
    import tiktoken
    # cl100k_base is close to the token density used by modern LLMs (e.g., Gemini, GPT-4)
    encoder = tiktoken.get_encoding("cl100k_base")
    def count_tokens(text):
        return len(encoder.encode(text))
except ImportError:
    # Fallback heuristic: roughly 1 token per 4 characters
    def count_tokens(text):
        return len(text) // 4


class DocumentSplitter:
    """
    Core logic for splitting documents based on token limits.
    """
    def __init__(self, file_path, max_tokens=850000, overhang_lines=10, status_callback=None):
        self.file_path = file_path
        self.max_tokens = int(max_tokens)
        self.overhang_lines = int(overhang_lines)
        self.status_callback = status_callback or (lambda msg: None)

    def extract_text(self):
        """Extracts text from various file formats (.txt, .md, .pdf, .html)."""
        ext = os.path.splitext(self.file_path)[1].lower()
        if ext == '.txt' or ext == '.md':
            with open(self.file_path, 'r', encoding='utf-8', errors='replace') as f:
                return f.read()
        elif ext == '.pdf':
            if PyPDF2 is None:
                raise ImportError("The 'PyPDF2' module is required for PDF support.")
            text = ""
            with open(self.file_path, 'rb') as f:
                reader = PyPDF2.PdfReader(f)
                for page in reader.pages:
                    text += page.extract_text() + "\n"
            return text
        elif ext in ['.html', '.htm']:
            if BeautifulSoup is None:
                raise ImportError("The 'beautifulsoup4' module is required for HTML support.")
            with open(self.file_path, 'r', encoding='utf-8', errors='replace') as f:
                soup = BeautifulSoup(f.read(), 'html.parser')
                return soup.get_text(separator='\n')
        else:
            raise ValueError(f"Unsupported format: {ext}")

    def split(self, output_dir):
        """Splits the extracted text into chunks based on max_tokens and saves them."""
        self.status_callback(f"Reading file: {os.path.basename(self.file_path)}...")
        full_text = self.extract_text()

        self.status_callback("Analyzing tokens and splitting...")
        lines = full_text.split('\n')

        chunks = []
        current_chunk_lines = []
        current_tokens = 0

        total_lines = len(lines)

        for i, line in enumerate(lines):
            line_with_break = line + '\n'
            line_tokens = count_tokens(line_with_break)

            # Check if adding this line exceeds the token limit
            if current_tokens + line_tokens > self.max_tokens and current_chunk_lines:
                # Save full chunk
                chunks.append(current_chunk_lines.copy())

                # Start new chunk with overlaps
                overhang = current_chunk_lines[-self.overhang_lines:] if self.overhang_lines > 0 else []
                current_chunk_lines = overhang + [line_with_break]

                # Recalculate tokens for new chunk including overhang
                current_tokens = sum(count_tokens(l) for l in overhang) + line_tokens
                self.status_callback(f"Created chunk {len(chunks)}. Processing line {i}/{total_lines}...")
            else:
                current_chunk_lines.append(line_with_break)
                current_tokens += line_tokens

        # Add the final chunk
        if current_chunk_lines:
            chunks.append(current_chunk_lines)

        self.status_callback(f"Splitting complete. Writing {len(chunks)} files...")

        base_name = os.path.splitext(os.path.basename(self.file_path))[0]

        if not os.path.exists(output_dir):
            os.makedirs(output_dir)

        saved_files = []
        for index, chunk_lines in enumerate(chunks):
            chunk_file_path = os.path.join(output_dir, f"{base_name}_part{index+1}.txt")
            with open(chunk_file_path, 'w', encoding='utf-8') as f:
                f.writelines(chunk_lines)
            saved_files.append(chunk_file_path)

        self.status_callback(f"Success! {len(chunks)} files saved to {output_dir}.")
        return saved_files


class TokenSplitterApp(App):
    """Kivy-based GUI for the Token Splitter utility."""
    def build(self):
        self.layout = BoxLayout(orientation='vertical', padding=20, spacing=10)

        self.status_label = Label(text="Application Ready.", size_hint_y=None, height=50)
        self.layout.add_widget(self.status_label)

        # File and Output path inputs
        self.file_input = TextInput(text="", hint_text="Input File Path (e.g., C:/docs/book.pdf)", size_hint_y=0.1)
        self.layout.add_widget(self.file_input)

        self.output_input = TextInput(text="", hint_text="Output Directory (e.g., C:/docs/parts)", size_hint_y=0.1)
        self.layout.add_widget(self.output_input)

        # Settings row
        settings_layout = BoxLayout(orientation='horizontal', size_hint_y=0.1, spacing=10)

        settings_layout.add_widget(Label(text="Max Tokens:", size_hint_x=0.3))
        self.tokens_input = TextInput(text="850000", input_filter='int', size_hint_x=0.7)
        settings_layout.add_widget(self.tokens_input)

        settings_layout.add_widget(Label(text="Overhang Lines:", size_hint_x=0.3))
        self.overhang_input = TextInput(text="10", input_filter='int', size_hint_x=0.7)
        settings_layout.add_widget(self.overhang_input)

        self.layout.add_widget(settings_layout)

        # Action Button
        self.split_btn = Button(text="Start Splitting", size_hint_y=0.2)
        self.split_btn.bind(on_press=self.start_split_thread)
        self.layout.add_widget(self.split_btn)

        return self.layout

    @mainthread
    def update_status(self, msg):
        """UI status update from background thread."""
        self.status_label.text = msg

    def start_split_thread(self, instance):
        file_path = self.file_input.text.strip()
        output_dir = self.output_input.text.strip()

        if not file_path or not output_dir:
            self.update_status("Error: Paths cannot be empty!")
            return

        if not os.path.exists(file_path):
            self.update_status("Error: Input file does not exist!")
            return

        try:
            tokens = int(self.tokens_input.text)
            overhang = int(self.overhang_input.text)
        except ValueError:
            self.update_status("Error: Tokens and Overhang must be numbers.")
            return

        self.split_btn.disabled = True

        # Run splitting in background thread to keep UI responsive
        thread = threading.Thread(target=self.run_splitter, args=(file_path, output_dir, tokens, overhang))
        thread.start()

    def run_splitter(self, file_path, output_dir, tokens, overhang):
        try:
            splitter = DocumentSplitter(
                file_path=file_path, 
                max_tokens=tokens, 
                overhang_lines=overhang,
                status_callback=self.update_status
            )
            splitter.split(output_dir)
        except Exception as e:
            self.update_status(f"Error: {str(e)}")
        finally:
            self.enable_button()

    @mainthread
    def enable_button(self):
        self.split_btn.disabled = False


if __name__ == '__main__':
    TokenSplitterApp().run()
