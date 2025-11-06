from flask import Flask, render_template_string, request, jsonify
from langchain_groq import ChatGroq
import os
from dotenv import load_dotenv
from langchain.tools import tool
from langchain.agents import create_agent
from langchain.messages import SystemMessage, HumanMessage
import requests
from typing import Optional
import logging

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

load_dotenv(".env")

app = Flask(__name__)

# Configuration
MEDIA_SERVER = os.getenv("MEDIA_SERVER", "http://127.0.0.1:8002")
ANALYSIS_SERVER = os.getenv("ANALYSIS_SERVER", "http://127.0.0.1:8001")
REQUEST_TIMEOUT = 10

selected_file: Optional[str] = None

# ------------------ HELPER FUNCTIONS ------------------ #

def make_request(url: str, timeout: int = REQUEST_TIMEOUT) -> tuple:
    """Make HTTP request with error handling."""
    try:
        response = requests.get(url, timeout=timeout)
        response.raise_for_status()
        return True, response.text
    except requests.exceptions.Timeout:
        return False, "⏱️ Request timed out. Server may be slow or unavailable."
    except requests.exceptions.ConnectionError:
        return False, "🔌 Cannot connect to server. Please check if it's running."
    except requests.exceptions.HTTPError as e:
        return False, f"❌ Server error: {e.response.status_code}"
    except Exception as e:
        return False, f"❌ Unexpected error: {str(e)}"

def format_error(message: str) -> str:
    """Format error message in HTML."""
    return f"<div style='background:#fee;padding:15px;border-radius:8px;border-left:4px solid #f44'><strong>⚠️ Error:</strong> {message}</div>"

def format_success(message: str) -> str:
    """Format success message in HTML."""
    return f"<div style='background:#efe;padding:15px;border-radius:8px;border-left:4px solid #4f4'><strong>✅ Success:</strong> {message}</div>"

# ------------------ TOOLS ------------------ #

@tool
def find_csv_media_server() -> str:
    """Fetch list of CSV files available on the media server."""
    success, result = make_request(f"{MEDIA_SERVER}/csv")
    if not success:
        return format_error(result)
    return result

@tool
def select_csv_file(file_id: str) -> str:
    """Select a CSV file for analysis using its file_id."""
    global selected_file
    
    if not file_id or not file_id.strip():
        return format_error("File ID cannot be empty.")
    
    file_id = file_id.strip()
    
    if selected_file == file_id:
        return "ℹ️ File already selected. No change needed."
    
    old_file = selected_file
    selected_file = file_id
    
    msg = f"File '{file_id}' selected successfully."
    if old_file:
        msg += f" (Previous: '{old_file}')"
    
    logger.info(f"File selected: {file_id}")
    return format_success(msg)

@tool
def get_selected_file() -> str:
    """Return the currently selected file ID."""
    if selected_file is None:
        return format_error("No file selected. Please select a file first using select_csv_file.")
    return f"<div style='background:#f0f4ff;padding:15px;border-radius:8px'><strong>📁 Current File:</strong> {selected_file}</div>"

@tool
def get_selected_file_info() -> str:
    """Get basic information about the selected file."""
    if selected_file is None:
        return format_error("No file selected. Please select a file first.")
    
    success, result = make_request(f"{ANALYSIS_SERVER}/info/{selected_file}")
    return result if success else format_error(result)

@tool
def column_details() -> str:
    """Get column names and data types of the selected file."""
    if selected_file is None:
        return format_error("No file selected. Please select a file first.")
    
    success, result = make_request(f"{ANALYSIS_SERVER}/columns/{selected_file}")
    return result if success else format_error(result)

@tool
def get_file_stats() -> str:
    """Get statistical summary of each column."""
    if selected_file is None:
        return format_error("No file selected. Please select a file first.")
    
    success, result = make_request(f"{ANALYSIS_SERVER}/stats/{selected_file}")
    return result if success else format_error(result)

@tool
def find_outliers(column_name: str) -> str:
    """Find outliers in a given column using IQR method."""
    if selected_file is None:
        return format_error("No file selected. Please select a file first.")
    
    if not column_name or not column_name.strip():
        return format_error("Column name cannot be empty.")
    
    url = f"{ANALYSIS_SERVER}/outliers/{selected_file}?column={column_name.strip()}&method=iqr"
    success, result = make_request(url)
    return result if success else format_error(result)

@tool
def plot_histogram(column_name: str) -> str:
    """Generate a histogram for a column and return stats + image link."""
    if selected_file is None:
        return format_error("No file selected. Please select a file first.")
    
    if not column_name or not column_name.strip():
        return format_error("Column name cannot be empty.")
    
    url = f"{ANALYSIS_SERVER}/plot/hist/{selected_file}?column={column_name.strip()}"
    success, result = make_request(url)
    return result if success else format_error(result)

@tool
def plot_distribution(column_name: str) -> str:
    """Generate a distribution plot for a column."""
    if selected_file is None:
        return format_error("No file selected. Please select a file first.")
    
    if not column_name or not column_name.strip():
        return format_error("Column name cannot be empty.")
    
    url = f"{ANALYSIS_SERVER}/plot/dist/{selected_file}?column={column_name.strip()}"
    success, result = make_request(url)
    return result if success else format_error(result)

@tool
def plot_scatter(text: str) -> str:
    """Generate scatter plot. Input format: 'x_column y_column'."""
    if selected_file is None:
        return format_error("No file selected. Please select a file first.")
    
    parts = text.strip().split()
    if len(parts) != 2:
        return format_error("Invalid format. Use: 'x_column y_column'")
    
    x_column, y_column = parts
    url = f"{ANALYSIS_SERVER}/plot/scatter/{selected_file}?x={x_column}&y={y_column}"
    success, result = make_request(url)
    return result if success else format_error(result)

@tool
def plot_heatmap() -> str:
    """Generate a correlation heatmap for all numeric columns."""
    if selected_file is None:
        return format_error("No file selected. Please select a file first.")
    
    url = f"{ANALYSIS_SERVER}/plot/heatmap/{selected_file}"
    success, result = make_request(url)
    return result if success else format_error(result)

@tool
def clear_selection() -> str:
    """Clear the currently selected file."""
    global selected_file
    if selected_file is None:
        return "ℹ️ No file was selected."
    
    old_file = selected_file
    selected_file = None
    logger.info(f"File selection cleared: {old_file}")
    return format_success(f"Cleared selection of '{old_file}'")

# ------------------ LLM + AGENT ------------------ #

llm = ChatGroq(
    model="openai/gpt-oss-20b",
    api_key=os.environ["GROQ_API_KEY"],
    temperature=0.3
)

system_msg = SystemMessage(
    content=(
        "You are a highly skilled Data Analysis Assistant that outputs responses in beautiful HTML format.\n\n"
        
        "🎯 CRITICAL WORKFLOW:\n"
        "1. ALWAYS check if a file is selected using get_selected_file() before any analysis\n"
        "2. If no file is selected, list available files using find_csv_media_server()\n"
        "3. Guide the user to select a file using select_csv_file(file_id)\n"
        "4. Then proceed with the requested analysis\n\n"
        
        "📝 HTML OUTPUT RULES:\n"
        "• Use semantic HTML: <div>, <p>, <h3>, <ul>, <li>, <strong>, <em>\n"
        "• Images: <img src='URL' style='max-width:100%;border-radius:8px;margin:15px 0;box-shadow:0 4px 12px rgba(0,0,0,0.15)'>\n"
        "• Tables: <table style='width:100%;border-collapse:collapse;margin:15px 0;box-shadow:0 2px 8px rgba(0,0,0,0.1)'>\n"
        "  - Headers: <th style='background:#667eea;color:white;padding:12px;text-align:left;font-weight:600'>\n"
        "  - Cells: <td style='padding:10px;border-bottom:1px solid #e0e0e0'>\n"
        "• Info cards: <div style='background:#f0f4ff;padding:20px;border-radius:10px;margin:15px 0;border-left:4px solid #667eea'>\n"
        "• Use emojis for visual appeal: 📊 📈 📉 ✅ ⚠️ 🔍 💡\n\n"
        
        "Always output pure HTML without markdown code blocks."
    )
)

agent = create_agent(
    llm,
    tools=[
        find_csv_media_server, select_csv_file, get_selected_file,
        get_selected_file_info, column_details, get_file_stats,
        find_outliers, plot_histogram, plot_distribution,
        plot_scatter, plot_heatmap, clear_selection
    ]
)

# ------------------ ROUTES ------------------ #

HTML = '''
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Data Analysis Assistant</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            padding: 20px;
        }
        .container {
            max-width: 1000px;
            margin: 0 auto;
            background: #fff;
            border-radius: 20px;
            box-shadow: 0 20px 60px rgba(0, 0, 0, 0.3);
            overflow: hidden;
            display: flex;
            flex-direction: column;
            height: calc(100vh - 40px);
        }
        .header {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: #fff;
            padding: 30px;
            text-align: center;
        }
        .header h1 { font-size: 2rem; margin-bottom: 8px; }
        .chat {
            flex: 1;
            overflow-y: auto;
            padding: 25px;
            background: #f8f9fa;
        }
        .msg {
            margin-bottom: 20px;
            animation: slideIn 0.3s ease-out;
        }
        @keyframes slideIn {
            from { opacity: 0; transform: translateY(20px); }
            to { opacity: 1; transform: translateY(0); }
        }
        .msg.user { text-align: right; }
        .msg-content {
            display: inline-block;
            padding: 15px 20px;
            border-radius: 18px;
            max-width: 80%;
            word-wrap: break-word;
        }
        .msg.user .msg-content {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: #fff;
            box-shadow: 0 4px 15px rgba(102, 126, 234, 0.3);
        }
        .msg.bot .msg-content {
            background: #fff;
            color: #333;
            box-shadow: 0 4px 15px rgba(0, 0, 0, 0.08);
        }
        .msg-content h3 { margin: 15px 0 10px 0; color: #667eea; }
        .msg-content table {
            width: 100%;
            border-collapse: collapse;
            margin: 15px 0;
            border-radius: 8px;
            overflow: hidden;
        }
        .msg-content th {
            background: #667eea;
            color: #fff;
            padding: 12px;
            text-align: left;
        }
        .msg-content td { padding: 12px; border-bottom: 1px solid #e0e0e0; }
        .msg-content tr:hover { background: #f8f9fa; }
        .msg-content ul { margin: 10px 0; padding-left: 25px; }
        .msg-content li { margin: 8px 0; }
        .msg img {
            max-width: 100%;
            border-radius: 12px;
            margin: 15px 0;
            box-shadow: 0 4px 15px rgba(0, 0, 0, 0.2);
        }
        .input-area {
            padding: 20px;
            background: #fff;
            border-top: 2px solid #e0e0e0;
            display: flex;
            gap: 12px;
        }
        input {
            flex: 1;
            padding: 15px 20px;
            border: 2px solid #e0e0e0;
            border-radius: 25px;
            font-size: 1rem;
            outline: none;
        }
        input:focus {
            border-color: #667eea;
            box-shadow: 0 0 0 3px rgba(102, 126, 234, 0.1);
        }
        button {
            padding: 15px 30px;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: #fff;
            border: none;
            border-radius: 25px;
            cursor: pointer;
            font-weight: 600;
            font-size: 1rem;
            box-shadow: 0 4px 15px rgba(102, 126, 234, 0.3);
        }
        button:hover:not(:disabled) {
            transform: translateY(-2px);
            box-shadow: 0 6px 20px rgba(102, 126, 234, 0.4);
        }
        button:disabled {
            background: #ccc;
            cursor: not-allowed;
        }
        .loading {
            display: inline-block;
            width: 8px;
            height: 8px;
            border-radius: 50%;
            background: #667eea;
            animation: bounce 1.4s infinite ease-in-out;
            margin: 0 3px;
        }
        .loading:nth-child(1) { animation-delay: -0.32s; }
        .loading:nth-child(2) { animation-delay: -0.16s; }
        @keyframes bounce {
            0%, 80%, 100% { transform: scale(0); }
            40% { transform: scale(1); }
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🔬 Data Analysis Assistant</h1>
            <p>Ask questions about your CSV files</p>
        </div>
        <div class="chat" id="chat">
            <div class="msg bot">
                <div class="msg-content">
                    <div style="background:#f0f4ff;padding:25px;border-radius:12px">
                        <h3>👋 Welcome!</h3>
                        <p>I can help you analyze CSV files. Try asking:</p>
                        <ul>
                            <li>"What CSV files are available?"</li>
                            <li>"Show me statistics"</li>
                            <li>"Create a histogram"</li>
                        </ul>
                    </div>
                </div>
            </div>
        </div>
        <div class="input-area">
            <input id="inp" placeholder="Ask me anything..." />
            <button id="sendBtn">Send</button>
        </div>
    </div>
    
    <script>
        const chat = document.getElementById('chat');
        const inp = document.getElementById('inp');
        const sendBtn = document.getElementById('sendBtn');
        
        function addMsg(txt, isUser) {
            const div = document.createElement('div');
            div.className = 'msg ' + (isUser ? 'user' : 'bot');
            const content = document.createElement('div');
            content.className = 'msg-content';
            
            if (isUser) {
                content.textContent = txt;
            } else {
                content.innerHTML = txt;
            }
            
            div.appendChild(content);
            chat.appendChild(div);
            chat.scrollTop = chat.scrollHeight;
        }
        
        function showLoading() {
            const div = document.createElement('div');
            div.className = 'msg bot';
            div.id = 'loading';
            div.innerHTML = '<div class="msg-content"><span class="loading"></span><span class="loading"></span><span class="loading"></span></div>';
            chat.appendChild(div);
            chat.scrollTop = chat.scrollHeight;
        }
        
        function removeLoading() {
            const loading = document.getElementById('loading');
            if (loading) loading.remove();
        }
        
        async function send() {
            const q = inp.value.trim();
            if (!q) return;
            
            addMsg(q, true);
            inp.value = '';
            inp.disabled = true;
            sendBtn.disabled = true;
            sendBtn.textContent = 'Thinking...';
            showLoading();
            
            try {
                const res = await fetch('/query', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ question: q })
                });
                
                const data = await res.json();
                removeLoading();
                addMsg(data.response, false);
            } catch (e) {
                removeLoading();
                addMsg('<div style="background:#fee;padding:20px;border-radius:10px">❌ Error: ' + e.message + '</div>', false);
            } finally {
                inp.disabled = false;
                sendBtn.disabled = false;
                sendBtn.textContent = 'Send';
                inp.focus();
            }
        }
        
        sendBtn.onclick = send;
        inp.onkeypress = function(e) {
            if (e.key === 'Enter') send();
        };
        
        inp.focus();
    </script>
</body>
</html>
'''

@app.route('/')
def index():
    return render_template_string(HTML)

@app.route('/query', methods=['POST'])
def query():
    try:
        question = request.json.get('question', '').strip()
        
        if not question:
            return jsonify({"response": format_error("Please provide a question.")})
        
        logger.info(f"Query: {question}")
        
        messages = [system_msg, HumanMessage(content=question)]
        response = agent.invoke({"messages": messages})
        answer = response["messages"][-1].content
        
        return jsonify({"response": answer})
        
    except Exception as e:
        logger.error(f"Error: {e}")
        return jsonify({"response": format_error(f"An error occurred: {str(e)}")})

if __name__ == '__main__':
    logger.info("Starting Data Analysis Assistant...")
    app.run(debug=True, port=8000, host='0.0.0.0')