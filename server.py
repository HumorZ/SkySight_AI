from flask import Flask, request, jsonify, send_from_directory, Response, stream_with_context
import json
import os
import requests
import datetime

# LangChain Imports
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.prebuilt import create_react_agent
from backend.tools import (
    analyze_point_cloud_stats, 
    detect_tree_defects, 
    list_available_files, 
    set_current_file,
    detect_branch_clusters_near_powerlines,
    compare_point_cloud_regions,
    suggest_defect_annotations
)

app = Flask(__name__, static_folder='.', static_url_path='')

# Load config
CONFIG_PATH = os.path.join(os.path.dirname(__file__), 'config/config.json')
try:
    with open(CONFIG_PATH, 'r') as f:
        config = json.load(f)
except Exception as e:
    print(f"Error loading config: {e}")
    config = {}

# Initialize LangChain Model
llm = ChatOpenAI(
    model=config.get('model'),
    openai_api_key=config.get('api_key'),
    openai_api_base=config.get('base_url'),
    temperature=0.7,
    streaming=True
)

tools = [
    analyze_point_cloud_stats, 
    detect_tree_defects, 
    list_available_files,
    detect_branch_clusters_near_powerlines,
    compare_point_cloud_regions,
    suggest_defect_annotations
]
agent_executor = create_react_agent(llm, tools)

@app.route('/')
def index():
    return send_from_directory('.', 'index.html')

# Ensure uploads directory exists
UPLOAD_FOLDER = 'uploads'
if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

# Set default file on startup
DEFAULT_FILE_PATH = os.path.join(os.path.dirname(__file__), 'sample_data/03_danger_tree_obstacle.ply')
if os.path.exists(DEFAULT_FILE_PATH):
    set_current_file(DEFAULT_FILE_PATH)
    print(f"Default analysis context set to: {DEFAULT_FILE_PATH}")

@app.route('/api/upload', methods=['POST'])
def upload_file():
    if 'file' not in request.files:
        return jsonify({'error': 'No file part'}), 400
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No selected file'}), 400
    if file:
        filename = file.filename
        filepath = os.path.join(UPLOAD_FOLDER, filename)
        file.save(filepath)
        # Automatically set as current file
        set_current_file(filepath)
        print(f"Uploaded and set analysis context to: {filepath}")
        return jsonify({'message': 'File uploaded successfully', 'filename': filename})

@app.route('/api/chat', methods=['POST'])
def chat():
    data = request.json
    user_query = data.get('query', '')
    filename = data.get('filename', '') # Frontend can send the current filename
    
    if filename:
        # Try to find the file in sample_data or uploads
        found_path = None
        
        # Check uploads first (user provided)
        upload_path = os.path.join(UPLOAD_FOLDER, filename)
        if os.path.exists(upload_path):
            found_path = upload_path
        else:
            # Check sample_data
            for root, dirs, files in os.walk("sample_data"):
                if filename in files:
                    found_path = os.path.join(root, filename)
                    break
        
        if found_path:
            set_current_file(found_path)
            print(f"Set analysis context to: {found_path}")
        else:
             print(f"Warning: Filename {filename} provided but not found on server.")

    if not user_query:
        return jsonify({'error': 'No query provided'}), 400

    current_date = datetime.datetime.now().strftime("%Y-%m-%d")
    system_prompt = f"""You are an AI Point Cloud Analysis Expert.
    Today's date is {current_date}.
    
    You have access to tools that can analyze the actual PLY file data.
    If no file is uploaded (filename is empty), you are in **DEMO MODE**.
    In Demo Mode, the tools will return simulated statistics corresponding to the visual demo scene (trees, power lines, ground).
    You CAN answer questions about the demo scene even if no file is uploaded.
    
    ALWAYS use the tools when the user asks for statistics, density, defects, or distance.
    Do NOT hallucinate numbers. Use 'analyze_point_cloud_stats' or 'detect_tree_defects'.
    
    If the tool returns data, format it nicely in HTML for the user (using <b>, <br>, <table>).
    For "Defect Analysis", use the 'detect_tree_defects' tool.
    When generating reports, always use the current date ({current_date}).
    """

    def generate():
        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_query)
        ]
        
        # Stream events from the graph
        try:
            for event in agent_executor.stream({"messages": messages}, stream_mode="messages"):
                chunk, metadata = event
                
                # Debug logging
                print(f"Event received - Chunk type: {type(chunk)}, Metadata: {metadata}")
                
                # Check for tool calls
                if hasattr(chunk, 'tool_calls') and chunk.tool_calls:
                     for tool_call in chunk.tool_calls:
                          # Send a structured event for tool usage
                          # tool_call is a dict or object. In LangChain tool_calls are typically dicts like {'name': '...', 'args': {}, 'id': '...'}
                          tool_name = tool_call.get('name', 'Unknown Tool')
                          tool_args = tool_call.get('args', {})
                          tool_id = tool_call.get('id')
                          print(f"Tool Start: {tool_name}, ID: {tool_id}, Args: {tool_args}")
                          yield json.dumps({
                              "type": "tool_start", 
                              "tool": tool_name,
                              "args": tool_args,
                              "id": tool_id
                          }) + "\n"

                # Check for tool output (ToolMessage)
                # metadata might not have langgraph_node if not using langgraph or differently configured
                if metadata.get('langgraph_node') == 'tools':
                     # This is a message from the tools node
                     content_str = str(chunk.content)
                     truncated_content = content_str[:200] + "..." if len(content_str) > 200 else content_str
                     tool_call_id = getattr(chunk, 'tool_call_id', None)
                     print(f"Tool End: ID={tool_call_id}, Output length={len(content_str)}")
                     yield json.dumps({
                         "type": "tool_end",
                         "output": truncated_content,
                         "id": tool_call_id
                     }) + "\n"

                # Stream the final AI message content
                # For some reason, sometimes metadata is not reliable or chunk types vary
                # We specifically look for AIMessage from the 'agent' node that has content and no tool calls
                if metadata.get('langgraph_node') == 'agent':
                     if chunk.content and not chunk.tool_calls:
                        print(f"Agent content: {str(chunk.content)[:100]}...")
                        yield json.dumps({
                            "type": "content", 
                            "text": str(chunk.content)
                        }) + "\n"
                        
        except Exception as e:
            print(f"Error during generation: {e}")
            yield json.dumps({"type": "error", "text": str(e)}) + "\n"

    return Response(stream_with_context(generate()), mimetype='text/plain')

if __name__ == '__main__':
    print(f"Starting server on http://localhost:8080")
    app.run(host='0.0.0.0', port=8080, debug=True)
